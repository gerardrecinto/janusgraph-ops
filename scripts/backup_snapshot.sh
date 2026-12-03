#!/usr/bin/env bash
# Snapshot the janusgraph keyspace on every Cassandra node and list what was written.
# This takes the backup. It does not restore one.
set -euo pipefail
cd "$(dirname "$0")/.."
tag="drill-$(date +%Y%m%d-%H%M%S)"
for n in 1 2 3; do
  docker compose exec -T "cassandra-$n" nodetool snapshot -t "$tag" janusgraph >/dev/null
  tables=$(docker compose exec -T "cassandra-$n" sh -c "ls -d /var/lib/cassandra/data/janusgraph/*/snapshots/$tag | wc -l")
  echo "cassandra-$n snapshot $tag: $tables tables"
done
