#!/bin/sh
# Community Edition runtime installer.
#
#   curl -fsSL https://raw.githubusercontent.com/scientixai/community-edition/main/install.sh | sh
#
# Checks Docker, fetches a pinned release, brings the stack up, and
# waits for the broker. No cloud account, no other dependencies.
#
# Environment overrides:
#   ANTARES_CE_VERSION        release to install (default: the version this script shipped with)
#   ANTARES_CE_REPO           GitHub repo slug (default: scientixai/community-edition)
#   ANTARES_CE_DIR            install directory (default: ./antares-community-edition)
#   ANTARES_CE_SOURCE         "release" (default) downloads a tagged tarball;
#                      "local" installs from the directory containing this script
#   ANTARES_CE_BROKER_PORT  host port for broker health check (default: 1026)
#   BROKER_HEALTH_URL  full URL override for broker health check
set -eu

ANTARES_CE_VERSION="${ANTARES_CE_VERSION:-0.2.0}"
ANTARES_CE_REPO="${ANTARES_CE_REPO:-scientixai/community-edition}"
ANTARES_CE_DIR="${ANTARES_CE_DIR:-./antares-community-edition}"
ANTARES_CE_SOURCE="${ANTARES_CE_SOURCE:-release}"
ANTARES_CE_BROKER_PORT="${ANTARES_CE_BROKER_PORT:-1026}"
export ANTARES_CE_BROKER_PORT
BROKER_HEALTH_URL="${BROKER_HEALTH_URL:-http://127.0.0.1:${ANTARES_CE_BROKER_PORT}/health}"

say()  { printf '\033[1m[community-edition]\033[0m %s\n' "$*"; }
fail() { printf '\033[1;31m[community-edition]\033[0m %s\n' "$*" >&2; exit 1; }

# 1. Prerequisites -----------------------------------------------------------
command -v docker >/dev/null 2>&1 \
  || fail "Docker is required. Install it from https://docs.docker.com/get-docker/ and re-run."
docker info >/dev/null 2>&1 \
  || fail "Docker is installed but the daemon is not reachable. Start Docker and re-run."
docker compose version >/dev/null 2>&1 \
  || fail "Docker Compose v2 is required (the 'docker compose' subcommand). Update Docker and re-run."

# 2. Fetch -------------------------------------------------------------------
if [ "$ANTARES_CE_SOURCE" = "local" ]; then
  ANTARES_CE_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
  say "Installing from local checkout: $ANTARES_CE_DIR"
else
  [ -e "$ANTARES_CE_DIR/docker-compose.yaml" ] && fail "$ANTARES_CE_DIR already contains an install. Run 'docker compose up -d' there, or remove it first."
  command -v curl >/dev/null 2>&1 || fail "curl is required to download the release."
  url="https://github.com/$ANTARES_CE_REPO/archive/refs/tags/v$ANTARES_CE_VERSION.tar.gz"
  say "Downloading $url"
  mkdir -p "$ANTARES_CE_DIR"
  curl -fsSL "$url" | tar -xz -C "$ANTARES_CE_DIR" --strip-components=1 \
    || fail "Download failed. Check the version tag (v$ANTARES_CE_VERSION) exists on github.com/$ANTARES_CE_REPO."
fi

cd "$ANTARES_CE_DIR"

# 3. Bring the stack up ------------------------------------------------------
say "Pulling prebuilt images where available..."
docker compose pull --ignore-buildable 2>/dev/null || docker compose pull 2>/dev/null || true

say "Starting the stack (compose builds any image that could not be pulled)..."
docker compose up -d

# 4. Wait for the broker -----------------------------------------------------
say "Waiting for the pinned Antares Core broker..."
EXPECTED_CORE_COMMIT=$(sed -n 's/^ARG ANTARES_CORE_COMMIT=\([0-9a-f]*\)$/\1/p' broker/Dockerfile)
[ "${#EXPECTED_CORE_COMMIT}" -eq 40 ] || fail "Unable to identify the pinned Antares Core source commit."
EXPECTED_CORE_VERSION=0.1.0
# Parse the host endpoint's JSON with the Python already present in the web
# service; no Python installation is required on the host. Do not treat a
# different service's generic UP response as proof of the expected broker.
broker_matches() {
  health=$(curl -fsS --max-time 3 "$BROKER_HEALTH_URL" 2>/dev/null) || return 1
  printf '%s' "$health" | docker compose exec -T web python3 -c '
import json, sys
try:
    record = json.load(sys.stdin)
except (ValueError, TypeError):
    sys.exit(1)
expected = {"status": "UP", "broker": "antares-core", "version": sys.argv[1],
            "commit": sys.argv[2], "durability": "sqlite-fsync"}
sys.exit(0 if isinstance(record, dict) and all(record.get(k) == v for k, v in expected.items()) else 1)
' "$EXPECTED_CORE_VERSION" "$EXPECTED_CORE_COMMIT" >/dev/null 2>&1
}
tries=0
until broker_matches; do
  tries=$((tries + 1))
  [ "$tries" -gt 60 ] && fail "Pinned Antares Core health identity not verified. Inspect: docker compose logs broker web"
  sleep 5
done

say "Antares Core is up: persistent local storage, no message bus, no cloud."
say ""
say "Open the walkthrough:   http://localhost:8080"
say "Or run the terminal demo: cd $ANTARES_CE_DIR && ./infra/scripts/demo.sh"
say "First-run setup wizard:  http://localhost:8080/setup.html"
say "Manage the stack:        cd $ANTARES_CE_DIR && ./scripts/ce.sh status"
