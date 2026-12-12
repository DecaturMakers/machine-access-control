#!/usr/bin/env bash
# Smoke-test a built MAC Docker image: start it with the test fixture configs
# and no Slack token, then require GET /metrics to return 200. Fails (exit 1)
# if the container exits or never serves, printing its logs.
#
# Usage: util/smoke-test-image.sh IMAGE [TIMEOUT_SECONDS]
set -euo pipefail

IMAGE="${1:?usage: $0 IMAGE [TIMEOUT_SECONDS]}"
TIMEOUT="${2:-60}"
PORT=18080
NAME="mac-smoke-$$"
FIXTURES="$(cd "$(dirname "$0")/../tests/fixtures" && pwd)"

cleanup() { docker rm -f "$NAME" >/dev/null 2>&1 || true; }
trap cleanup EXIT

docker run -d --name "$NAME" \
  -p "127.0.0.1:${PORT}:80" \
  -v "${FIXTURES}/users.json:/users.json:ro" \
  -v "${FIXTURES}/machines.json:/machines.json:ro" \
  -e SLACK_APP_TOKEN= \
  "$IMAGE" >/dev/null

for _ in $(seq "$TIMEOUT"); do
  if [ "$(docker inspect -f '{{.State.Running}}' "$NAME")" != "true" ]; then
    echo "FAIL: container exited during startup" >&2
    docker logs "$NAME" >&2
    exit 1
  fi
  if curl -fsS -o /dev/null "http://127.0.0.1:${PORT}/metrics"; then
    echo "OK: ${IMAGE} served /metrics"
    exit 0
  fi
  sleep 1
done

echo "FAIL: /metrics did not return 200 within ${TIMEOUT}s" >&2
docker logs "$NAME" >&2
exit 1
