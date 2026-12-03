#!/usr/bin/env bash
# Start the stack and wait until Gremlin answers. On a clean volume JanusGraph's first boot can
# race Cassandra schema agreement and leave a dead server in a live JVM; each restart gets further.
set -euo pipefail
cd "$(dirname "$0")/.."
docker compose up -d

ready() { python3 - <<'PY' >/dev/null 2>&1
import os
from gremlin_python.driver import client, serializer
c = client.Client(os.environ.get("JG_URL", "ws://localhost:8182/gremlin"), "g",
                  message_serializer=serializer.GraphSONSerializersV3d0())
assert c.submit("1+1").all().result(timeout=10) == [2]
PY
}

wait_for() { for _ in $(seq 1 "$1"); do ready && return 0; sleep 5; done; return 1; }

if ! wait_for 24; then
  for attempt in 1 2 3 4 5 6 7 8; do
    echo "Gremlin not answering, restarting janusgraph (first-boot schema race, try $attempt of 8)"
    docker compose restart janusgraph
    wait_for 12 && break
  done
fi
ready || { echo "still not up, see: docker compose logs janusgraph"; exit 1; }
echo "janusgraph ready on ws://localhost:8182/gremlin"
