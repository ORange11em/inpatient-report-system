#!/usr/bin/env bash
# Setup runs from this checkout. Do not source it into a login shell.
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd -P)
state="$(dirname "$root")/.inpatient-rea"
legacy="$(dirname "$root")/inpatient"
skill="$root/.agents/skills/reverse-engineer-anything"
rea_rev=4acbc17e9058441e635265adefe10b968f2d8fe8
php_rev=40ef242ae0a0e993b8de71bd4ff70ccb92099add
fail() { printf 'Setup stopped: %s\n' "$*" >&2; exit 1; }

for tool in node npm git python3; do command -v "$tool" >/dev/null || fail "Missing $tool"; done
node -e 'const [a,b,c]=process.versions.node.split(".").map(Number)
const ok=(x,y,z)=>a===x&&(b>y||(b===y&&c>=z))
process.exit(ok(22,23,4)||ok(24,22,1)||ok(26,12,1)||a>26?0:1)' ||
  fail 'Select Node 24.22.1 or later in the 24.x series for REA CLI 7.1.0.'
python3 -c 'import sys; assert sys.version_info >= (3,11)' || fail 'Python 3.11+ required'
mkdir -p "$state"
export npm_config_cache="$state/npm-cache" UV_CACHE_DIR="$state/uv-cache" PIP_CACHE_DIR="$state/pip-cache"
export GIT_TERMINAL_PROMPT=0

# Shallow, blob-filtered checkout of an exact revision. Reuse it offline.
checkout_sources() {
  local dir=$1 url=$2 rev=$3 pattern=$4
  if [[ ! -e "$dir" ]]; then
    git init -q "$dir"
    git -C "$dir" remote add origin "$url"
  fi
  [[ -d "$dir/.git" && "$(git -C "$dir" remote get-url origin)" == "$url" ]] || fail "Unexpected directory $dir"
  if ! git -C "$dir" rev-parse --verify HEAD >/dev/null 2>&1; then
    git -C "$dir" sparse-checkout set --no-cone "$pattern" '/LICENSE'
    git -C "$dir" fetch --depth=1 --filter=blob:none origin "$rev"
    git -C "$dir" checkout -q --detach "$rev"
  fi
  [[ "$(git -C "$dir" rev-parse HEAD)" == "$rev" ]] || fail "Unexpected revision in $dir"
  [[ -z "$(git -C "$dir" status --porcelain)" ]] || fail "Local edits in $dir"
}
checkout_sources "$state/php" https://github.com/thelosechanathip/php_5.6.26.git "$php_rev" '/php/inpatient/'
checkout_sources "$state/rea" https://github.com/morluto/rea.git "$rea_rev" '/.agents/skills/reverse-engineer-anything/'
php="$state/php/php/inpatient"
src="$state/rea/.agents/skills/reverse-engineer-anything"
[[ -f "$php/insert_data.php" && -f "$src/SKILL.md" ]] || fail 'Incomplete sparse checkout'
if [[ ! -e "$legacy" && ! -L "$legacy" ]]; then ln -s "$php" "$legacy"; fi
[[ "$legacy" -ef "$php" ]] || fail "Existing $legacy is not the pinned checkout. Use a separate workspace."
if [[ ! -e "$skill" ]]; then
  mkdir -p "$(dirname "$skill")"
  cp -R "$src" "$skill"
  cp "$state/rea/LICENSE" "$skill/LICENSE"
fi
diff -qr --exclude=LICENSE "$src" "$skill" && cmp "$state/rea/LICENSE" "$skill/LICENSE" ||
  fail 'The installed REA skill differs from the pinned source'

if [[ ! -x "$state/cli/node_modules/.bin/rea" ]]; then
  mkdir -p "$state/cli"
  npm install --prefix "$state/cli" --no-audit --no-fund --ignore-scripts --save-exact rea-agents@7.1.0
fi
[[ "$("$state/cli/node_modules/.bin/rea" --version)" == '7.1.0' ]] || fail 'Unexpected REA version'
"$state/cli/node_modules/.bin/rea" analyze-javascript-application --help >/dev/null

venv="$state/venv"
req="$root/backend/requirements.txt"
if [[ ! -x "$venv/bin/python" ]] || ! cmp -s "$req" "$state/requirements.installed"; then
  if command -v uv >/dev/null; then
    [[ -x "$venv/bin/python" ]] || uv venv --python "$(command -v python3)" "$venv"
    uv pip install --python "$venv/bin/python" -r "$req"
  else
    [[ -x "$venv/bin/python" ]] || python3 -m venv "$venv"
    "$venv/bin/python" -m pip install -r "$req"
  fi
  cp "$req" "$state/requirements.installed"
fi
(cd "$root/backend" && "$venv/bin/python" -c 'from app.reports import productivity_report')
printf 'Inpatient REA ready\nSkill: %s\nPHP: %s\nCLI: %s\nPython: %s\n' "$skill/SKILL.md" "$legacy" "$state/cli/node_modules/.bin/rea" "$venv/bin/python"
