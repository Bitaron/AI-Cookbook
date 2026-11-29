"""Resolve manifest references to exact versions: image tags to digests, Hugging Face revisions to commits."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request

from .util import HostwrightError, now_iso

ACCEPT = ", ".join([
    "application/vnd.oci.image.index.v1+json",
    "application/vnd.docker.distribution.manifest.list.v2+json",
    "application/vnd.oci.image.manifest.v1+json",
    "application/vnd.docker.distribution.manifest.v2+json",
])
UA = "hostwright"


def parse_image(ref: str) -> tuple[str, str, str]:
    """'vllm/vllm-openai:v0.12' -> ('registry-1.docker.io', 'vllm/vllm-openai', 'v0.12')."""
    if "@" in ref:
        raise HostwrightError(f"image '{ref}' already has a digest; write the tag in the manifest and let the lock hold the digest")
    name, tag = ref, "latest"
    last = ref.rsplit("/", 1)[-1]
    if ":" in last:
        name, tag = ref.rsplit(":", 1)
    if tag == "latest":
        raise HostwrightError(f"image '{ref}' uses 'latest' or no tag; name an explicit version tag")
    first = name.split("/", 1)[0]
    if "/" in name and ("." in first or ":" in first or first == "localhost"):
        registry, repo = name.split("/", 1)
    else:
        registry, repo = "registry-1.docker.io", name if "/" in name else f"library/{name}"
    if registry == "docker.io":
        registry = "registry-1.docker.io"
    return registry, repo, tag


def _request(url: str, method: str = "GET", headers: dict | None = None):
    req = urllib.request.Request(url, method=method, headers={"User-Agent": UA, **(headers or {})})
    return urllib.request.urlopen(req, timeout=30)


def _token(www_auth: str, repo: str) -> str:
    params = dict(re.findall(r'(\w+)="([^"]*)"', www_auth))
    realm = params.pop("realm", None)
    if not realm:
        raise HostwrightError(f"registry asked for auth without a realm: {www_auth}")
    params.setdefault("scope", f"repository:{repo}:pull")
    with _request(realm + "?" + urllib.parse.urlencode(params)) as r:
        body = json.load(r)
    return body.get("token") or body.get("access_token") or ""


def image_digest(ref: str) -> str:
    """Digest of the multi-arch index (or single manifest) a tag points to, via the registry API."""
    registry, repo, tag = parse_image(ref)
    url = f"https://{registry}/v2/{repo}/manifests/{tag}"
    headers = {"Accept": ACCEPT}
    try:
        try:
            with _request(url, "HEAD", headers) as r:
                digest = r.headers.get("Docker-Content-Digest")
        except urllib.error.HTTPError as e:
            if e.code != 401:
                raise
            tok = _token(e.headers.get("WWW-Authenticate", ""), repo)
            with _request(url, "HEAD", {**headers, "Authorization": f"Bearer {tok}"}) as r:
                digest = r.headers.get("Docker-Content-Digest")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise HostwrightError(f"image tag not found: {ref}") from e
        digest = None
    except urllib.error.URLError:
        digest = None
    if digest:
        return digest
    if shutil.which("skopeo"):  # fallback for registries with unusual auth
        r = subprocess.run(["skopeo", "inspect", "--raw", f"docker://{ref}"], capture_output=True)
        if r.returncode == 0:
            import hashlib
            return "sha256:" + hashlib.sha256(r.stdout).hexdigest()
    raise HostwrightError(f"could not resolve a digest for {ref}")


def pinned(ref: str, digest: str) -> str:
    registry, repo, _ = parse_image(ref)
    name = ref.rsplit(":", 1)[0]
    return f"{name}@{digest}"


HF_API = os.environ.get("HF_ENDPOINT", "https://huggingface.co")


def _hf_get(path: str):
    headers = {}
    if os.environ.get("HF_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['HF_TOKEN']}"
    try:
        with _request(HF_API + path, headers=headers) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            raise HostwrightError(f"Hugging Face refused {path} ({e.code}); the model may be gated: set HF_TOKEN") from e
        if e.code == 404:
            raise HostwrightError(f"Hugging Face: not found: {path}") from e
        raise


def hf_resolve(source: str, revision: str) -> dict:
    """hf://org/name at a branch/tag/commit -> commit sha and the file list with LFS sha256s."""
    if not source.startswith("hf://"):
        raise HostwrightError(f"unsupported artifact source '{source}' (only hf:// in v1)")
    repo = source[len("hf://"):].strip("/")
    info = _hf_get(f"/api/models/{repo}/revision/{urllib.parse.quote(revision, safe='')}")
    commit = info["sha"]
    tree = _hf_get(f"/api/models/{repo}/tree/{commit}?recursive=true")
    files = []
    for entry in tree:
        if entry.get("type") != "file":
            continue
        item = {"path": entry["path"], "size": entry.get("size", 0)}
        lfs = entry.get("lfs") or {}
        if lfs.get("oid"):
            item["sha256"] = lfs["oid"]
        files.append(item)
    files.sort(key=lambda f: f["path"])
    return {"source": source, "revision": revision, "commit": commit,
            "total_bytes": sum(f["size"] for f in files), "files": files}


def resolve(manifest: dict, old: dict | None, *, refresh: bool, host: str, version: str) -> tuple[dict, list[str]]:
    """Build the lock. Keep old entries whose manifest reference is unchanged unless refresh is set."""
    old = old or {}
    notes: list[str] = []
    lock = {"host": host, "plugin_version": version, "resolved_at": now_iso(), "images": {}, "artifacts": {}}
    for name, svc in (manifest.get("services") or {}).items():
        ref = svc.get("image")
        if not ref:
            continue
        prev = (old.get("images") or {}).get(name)
        if prev and prev.get("ref") == ref and not refresh:
            lock["images"][name] = prev
            continue
        digest = image_digest(ref)
        lock["images"][name] = {"ref": ref, "digest": digest, "pinned": pinned(ref, digest)}
        if not prev:
            notes.append(f"image {name}: {ref} -> {digest}")
        elif prev.get("digest") != digest:
            notes.append(f"image {name}: {prev.get('ref')}@{prev.get('digest')} -> {ref}@{digest}")
    for name, art in (manifest.get("artifacts") or {}).items():
        rev = art.get("revision", "main")
        prev = (old.get("artifacts") or {}).get(name)
        if prev and prev.get("source") == art["source"] and prev.get("revision") == rev and not refresh:
            lock["artifacts"][name] = prev
            continue
        res = hf_resolve(art["source"], rev)
        lock["artifacts"][name] = res
        if not prev or prev.get("commit") != res["commit"]:
            notes.append(f"artifact {name}: {art['source']}@{rev} -> commit {res['commit'][:12]} "
                         f"({len(res['files'])} files, {res['total_bytes'] / 1e9:.1f} GB)")
    if not notes and old:
        lock["resolved_at"] = old.get("resolved_at", lock["resolved_at"])
    return lock, notes
