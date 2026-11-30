# Manifest reference (`servers/<host>.yml`)

The full schema is `schema/manifest.schema.json` in the plugin; `hostwright validate <host>` checks a file against it.

```yaml
host: gpu-01                 # = file name = inventory host name
description: Model-only vLLM server
os: ubuntu-26.04             # ubuntu-24.04 or ubuntu-26.04; preflight checks the server matches
throwaway: false             # true only for test machines (Claude may apply without asking). The user sets this.
runtime: docker              # docker (Compose) | podman (Quadlet, host networking)
egress: setup-only           # open | setup-only (verify warns while the host can still reach the internet)
adr: [docs/adr/0025-interim-model-only-deployment.md]

base:                        # roles, applied in this order; a name or {name: {vars}}
  - base-packages            # {packages: [...], timezone: UTC}
  - ufw:
      allow:
        - { port: 22,   from: [10.10.3.0/24] }          # must include the address you SSH from
        - { port: 8000, from: [10.10.0.0/16, 10.200.0.0/24] }
  - audit                    # auditd: logs who ran what and changes to managed files
  - nvidia-driver: { branch: 580-server-open }
  - docker                   # {daemon: {extra daemon.json keys}}
  - nvidia-container-toolkit

artifacts:                   # downloaded once, checksummed, pinned to a commit in the lock
  qwen-27b-fp8:
    source: hf://Qwen/Qwen3.8-27B-FP8
    revision: main           # branch, tag or commit; the lock holds the exact commit
    path: /srv/models/qwen3.8-27b-fp8
    # token: vault:hf_token  # gated models only

services:
  vllm:
    image: vllm/vllm-openai:v0.0.0   # a tag; the lock pins the digest. Never 'latest'.
    gpus: all
    ports: ["8000:8000"]             # host:container. Podman: same number both sides.
    ipc: host
    mounts:
      - { artifact: qwen-27b-fp8, to: /models/qwen, ro: true }
      # - { path: /srv/data, to: /data }
    env: { HF_HUB_OFFLINE: "1" }
    secrets: { VLLM_API_KEY: vault:vllm_api_key }   # written to a 0600 env file on the host
    command: [--model, /models/qwen, --served-model-name, qwen-coder]
    healthcheck: { test: [CMD, curl, -fsS, http://localhost:8000/health], interval: 30s, start_period: 600s }
    verify_timeout: 900              # seconds verify waits for readiness (big models load slowly)
    verify:
      - http: { path: /health }
      - http: { path: /v1/models, auth: vault:vllm_api_key, expect_model: qwen-coder }
  # bring your own Compose file (docker only; every image pinned by digest):
  # stack: { compose_file: compose/stack.yaml }

verify:                      # extra host-level checks
  - command: { run: "test -d /srv/models" }
  - port_listening: 8000
```

## Roles in the plugin

| Role | What it does | Risk tags |
|---|---|---|
| `base-packages` | packages, time zone, chrony, unattended security updates without reboot that skip pinned packages | - |
| `ufw` | default deny incoming; allow rules per port and source; Docker-published ports obey ufw (DOCKER-USER); safety net restores the old rules if SSH breaks | lockout |
| `audit` | auditd rules: commands by logged-in users, writes to managed files, sudo/ssh/identity files; rotation | - |
| `docker` | Docker Engine + Compose from Docker's repo, held; daemon.json (log rotation, live-restore, nvidia runtime) | restart |
| `podman` | Podman (Quadlet), held | - |
| `nvidia-driver` | `ubuntu-drivers install --gpgpu nvidia:<branch>` (signed modules), utils, nouveau blacklist, held; reboots only if the module can't load; pauses for a human if Secure Boot rejects it | lockout, reboot |
| `nvidia-container-toolkit` | NVIDIA's repo, toolkit held; CDI spec for Podman | restart |
| `hf-model` (artifacts) | `hf download` at the locked commit, sha256 check of every LFS file, skip if present | - |
| `compose-service` / `quadlet-service` (services) | one project/unit per service under `/opt/hostwright/<name>`; secrets env file 0600 | restart |
| `hostwright-state` | removes services hostwright deployed that left the manifest; writes `/etc/hostwright/state.json` | remove |

Local roles in the infra folder's `roles/` win over plugin roles of the same name.

## Inventory (`inventory.yml`)

Standard Ansible YAML inventory. hostwright connects with your SSH key and needs passwordless sudo.

```yaml
all:
  hosts:
    gpu-01:
      ansible_host: 10.10.5.20
      ansible_user: admin
```
