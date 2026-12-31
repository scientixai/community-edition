#!/usr/bin/env bash
# Mocked installer acceptance oracle. No network, Docker daemon, or containers.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
mkdir "$scratch/bin"
cat >"$scratch/bin/docker" <<'SH'
#!/bin/sh
if [ "$1" = compose ] && [ "$2" = exec ]; then
  shift 4
  exec "$@"
fi
exit 0
SH
cat >"$scratch/bin/curl" <<'SH'
#!/bin/sh
[ "${MOCK_HTTP_FAIL:-0}" = 0 ] || exit 22
printf '%s' "$MOCK_HEALTH"
SH
cat >"$scratch/bin/sleep" <<'SH'
#!/bin/sh
exit 0
SH
chmod 700 "$scratch/bin/"*
core_commit=$(sed -n 's/^ARG ANTARES_CORE_COMMIT=\([0-9a-f]*\)$/\1/p' "$repo/broker/Dockerfile")
good=$(printf '{"status":"UP","broker":"antares-core","version":"0.1.0","commit":"%s","durability":"sqlite-fsync"}' "$core_commit")
case_run() {
  local name=$1 expected=$2 payload=$3 http_fail=${4:-0} rc=0
  MOCK_HEALTH="$payload" MOCK_HTTP_FAIL="$http_fail" ANTARES_CE_SOURCE=local PATH="$scratch/bin:$PATH" /bin/sh "$repo/install.sh" > "$scratch/$name.log" 2>&1 || rc=$?
  if [[ "$expected" == pass ]]; then
    if [[ "$rc" != 0 ]] || ! grep -q 'Antares Core is up' "$scratch/$name.log"; then
      printf 'FAIL: %s expected success, exit %s\n' "$name" "$rc" >&2; exit 1
    fi
  else
    if [[ "$rc" == 0 ]] || grep -q 'Antares Core is up' "$scratch/$name.log"; then
      printf 'FAIL: %s expected refusal, exit %s\n' "$name" "$rc" >&2; exit 1
    fi
  fi
  printf 'PASS: %s (%s)\n' "$name" "$expected"
}
case_run pinned pass "$good"
case_run unrelated-broker fail "${good/antares-core/unrelated-synthetic}"
case_run status-only fail '{"status":"UP"}'
case_run wrong-commit fail "${good/$core_commit/0000000000000000000000000000000000000000}"
case_run wrong-version fail "${good/0.1.0/9.9.9}"
case_run memory-only fail "${good/sqlite-fsync/memory}"
case_run nested-only fail "{\"health\":$good}"
case_run malformed fail "${good%?}"
case_run bad-http fail "$good" 1
