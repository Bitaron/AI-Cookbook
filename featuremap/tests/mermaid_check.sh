#!/usr/bin/env bash
# Render every ```mermaid block under the given paths with mermaid-cli, to prove
# the generated diagrams parse. Needs Node (npx downloads mermaid-cli and a
# headless Chromium on first use). Usage: tests/mermaid_check.sh [PATH ...]
set -euo pipefail
MMDC_VERSION="${MMDC_VERSION:-11.4.2}"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
python3 - "$work" "${@:-docs/feature-map}" <<'PY'
import pathlib, re, sys
out = pathlib.Path(sys.argv[1]); n = 0
for root in map(pathlib.Path, sys.argv[2:]):
    for f in sorted(root.rglob("*.md")) if root.is_dir() else [root]:
        for m in re.finditer(r"^```mermaid\n(.*?)\n```", f.read_text(), re.S | re.M):
            n += 1
            (out / f"{n:03d}.mmd").write_text(m.group(1))
            (out / f"{n:03d}.src").write_text(str(f))
print(f"{n} mermaid block(s)")
PY
fail=0
for mmd in "$work"/*.mmd; do
  [ -e "$mmd" ] || exit 0
  if ! npx -y "@mermaid-js/mermaid-cli@${MMDC_VERSION}" -q -i "$mmd" -o "${mmd%.mmd}.svg" >"${mmd%.mmd}.log" 2>&1; then
    echo "FAIL $(cat "${mmd%.mmd}.src")"; sed 's/^/  /' "${mmd%.mmd}.log"; fail=1
  fi
done
[ "$fail" = 0 ] && echo "all blocks render"
exit "$fail"
