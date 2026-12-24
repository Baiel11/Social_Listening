#!/bin/sh
# Run the full offline suite without mounting credentials or starting PostgreSQL.
set -eu
cd "$(dirname "$0")/.."
if [ "${1:-}" = --local ]; then
    exec "${PYTHON:-python3}" -m unittest discover -s tests -v
fi
image=begemberdiev-social-tests
docker build --build-arg http_proxy --build-arg https_proxy --build-arg no_proxy -t "$image" .
exec docker run --rm --network none -v "$PWD/tests:/app/tests:ro" \
    --entrypoint python "$image" -m unittest discover -s tests -v
