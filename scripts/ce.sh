#!/bin/sh
# Manage the Community Edition stack from a checkout or an installed release.
# Usage: ./scripts/ce.sh [up|down|demo|status|logs]
set -eu
cd "$(dirname "$0")/.."

command_name="${1:-status}"
if [ "$#" -gt 0 ]; then shift; fi

case "$command_name" in
  up)
    docker compose up -d --build
    ;;
  down)
    docker compose down
    ;;
  demo)
    exec ./infra/scripts/demo.sh
    ;;
  status)
    docker compose ps
    ;;
  logs)
    docker compose logs "$@"
    ;;
  *)
    echo "Usage: ./scripts/ce.sh [up|down|demo|status|logs]" >&2
    exit 2
    ;;
esac
