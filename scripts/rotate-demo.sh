#!/usr/bin/env bash
# Run against the existing Compose container without rebuilding the image.
set -eu
cd "$(dirname "$0")/.."
umask 077
file=$(mktemp backend/.env.demo.XXXXXXXX)
if ! git check-ignore -q "$file"; then
    echo "Stopped because Git does not ignore $file" >&2
    exit 1
fi
echo "Private replacement credentials will be saved in $file"
docker compose exec -T backend python - < backend/app/rotate_demo.py > "$file"
echo "Rotation and handoff checks passed. Keep $file private."
