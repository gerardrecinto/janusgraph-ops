# janusgraph-ops

**Live site:** https://gerardrecinto.github.io/janusgraph-ops/

JanusGraph on a 3-node Cassandra cluster with Elasticsearch, run for real in Docker: a small knowledge graph, text search plus graph walk for retrieval, an MCP server on top, and a node-failure drill with measured results.

Synthetic data only. Everything below was run on a laptop (4 CPUs, 8 GB for Docker). The timings are single runs, not benchmarks.

## Run it

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
./scripts/up.sh                      # Cassandra x3, Elasticsearch, JanusGraph. About 3 minutes first time.
python -m janusops.schema            # property keys, labels, composite and mixed indexes
python -m janusops.load 400          # 419 vertices: agents, tools, entities, docs
python -m janusops.retrieve failover # index search, then 2-hop expansion
python -m pytest tests -q            # 5 integration tests
python scripts/mcp_smoke.py          # start the MCP server over stdio, call each tool
python -m janusops.drill_failover    # stop one Cassandra node under load
./scripts/backup_snapshot.sh         # nodetool snapshot on every node
```

## What the drill showed

Same graph, one Cassandra node stopped, then started again. Reads and writes are Gremlin requests with a 30 s server timeout.

| Setup | Read, 1 node down | Write, 1 node down | After restart |
|---|---|---|---|
| 2 nodes, RF=2, QUORUM | failed after 9.8 s | timed out at 30 s | ok, repair completed |
| 2 nodes, RF=2, ONE | ok, 50 ms | timed out at 30 s | ok |
| 3 nodes, RF=3, QUORUM | ok, 145 ms | ok, 74 ms | ok, repair completed |

RF=2 with QUORUM has no fault tolerance, because the quorum of 2 is 2. Dropping to ONE saved reads but not writes, and I did not isolate why (a write with no unique key also timed out, so it is not the uniqueness lock). RF=3 with QUORUM is the configuration that works, and it is the default in `docker-compose.yml`.

## Problems hit while building it

- **CQL driver local DC.** The server would not start: `No node was available`. The driver defaults to `datacenter1`, the cluster is `dc1`. Fixed with `storage.cql.local-datacenter`.
- **OpenSearch refused.** JanusGraph 1.1 rejected both OpenSearch 2.17 and 1.3 with `Unsupported Elasticsearch server major version`. The index backend here is Elasticsearch 7.17.
- **First boot race.** On an empty volume the server can start before Cassandra schema agreement finishes (`table graphindex does not exist`, then `system_properties_lock_`, one table per boot) and leave a live JVM with no server. `scripts/up.sh` restarts JanusGraph until Gremlin answers.
- **"Instance id already open".** After a failed boot every restart failed with `A JanusGraph graph with the same instance id is already open`. Fixed with `graph.replace-instance-if-exists`.
- **Not yet verified:** a full clean-volume start with both fixes. A partial-state start worked after one restart; the clean run was cut off when Docker Desktop crashed on my laptop. The CI workflow runs the clean start.
- **Index wait helper hung.** `ManagementSystem.awaitGraphIndexStatus` timed out at the 30 s evaluation limit while the indexes were already ENABLED. The code polls status names instead.
- **Map results arrive one entry at a time** through the Python driver, so `[0]` returned only the first label count.
- **`mcp` 2.x renamed `FastMCP`.** `requirements.txt` pins `mcp<2`. The sync Gremlin client also cannot run on the MCP event loop, so tools hand the query to a worker thread.

## Layout

```
docker-compose.yml        3x Cassandra 4.1, Elasticsearch 7.17, JanusGraph 1.1
janusops/schema.py        schema and indexes, safe to run twice
janusops/load.py          synthetic graph
janusops/retrieve.py      text search, then 2-hop walk through shared entities
janusops/mcp_server.py    search_docs, related_docs, graph_stats (read-only)
janusops/drill_failover.py
scripts/                  up.sh, backup_snapshot.sh, mcp_smoke.py
tests/                    integration tests against the running stack
```

## What this repo covers and what it does not

Covered here: JanusGraph with Cassandra and Elasticsearch, knowledge graph schema and retrieval, an MCP server, a failure drill with RF and consistency trade-offs, Cassandra snapshots, Docker, Python and Bash.

Not covered here: JanusGraph on Kubernetes, Argo CD, multi-cloud, Prometheus or Grafana for JanusGraph, cross-region failover, a snapshot restore drill, and any scale test. Related repos cover parts of that: [cassandra-ops](https://github.com/gerardrecinto/cassandra-ops), [postgres-ops](https://github.com/gerardrecinto/postgres-ops), [rag-platform](https://github.com/gerardrecinto/rag-platform), [devops-mcp](https://github.com/gerardrecinto/devops-mcp), [argocd-gitops](https://github.com/gerardrecinto/argocd-gitops), [gke-platform](https://github.com/gerardrecinto/gke-platform), [otel-observability](https://github.com/gerardrecinto/otel-observability), [temporal-rollouts](https://github.com/gerardrecinto/temporal-rollouts), [terraform-infra-blueprints](https://github.com/gerardrecinto/terraform-infra-blueprints).

MIT license.
