"""Load a small synthetic knowledge graph. Synthetic data only."""
import random
import sys
from .conn import connect, run

TOPICS = ["kubernetes upgrade", "argo cd rollout", "cassandra repair", "opensearch shard", "terraform module",
          "mcp server", "vector index", "incident review", "failover drill", "secrets rotation"]


def build(n_docs=400, seed=7):
    rnd = random.Random(seed)
    c = connect()
    try:
        run(c, "g.V().drop().iterate(); graph.tx().commit(); 1")
        for i in range(5):
            run(c, "g.addV('agent').property('eid',e).property('name',n).property('kind','agent').iterate(); graph.tx().commit()",
                {"e": f"agent-{i}", "n": f"agent {i}"})
        for i, t in enumerate(["search_docs", "run_query", "open_ticket", "read_metrics"]):
            run(c, "g.addV('tool').property('eid',e).property('name',n).property('kind','tool').iterate(); graph.tx().commit()",
                {"e": f"tool-{i}", "n": t})
        for i, t in enumerate(TOPICS):
            run(c, "g.addV('entity').property('eid',e).property('name',n).property('kind','entity').iterate(); graph.tx().commit()",
                {"e": f"ent-{i}", "n": t})
        for d in range(n_docs):
            t1, t2 = rnd.sample(range(len(TOPICS)), 2)
            text = f"runbook {d}: {TOPICS[t1]} and {TOPICS[t2]} notes for the platform team"
            run(c, """
              v = g.addV('doc').property('eid',e).property('name',n).property('text',t).property('kind','doc').next()
              [a,b].each { x -> g.V().has('eid',x).as('en').V(v).addE('mentions').to('en').iterate() }
              graph.tx().commit()""",
                {"e": f"doc-{d}", "n": f"doc {d}", "t": text, "a": f"ent-{t1}", "b": f"ent-{t2}"})
        for a in range(5):
            for t in rnd.sample(range(4), 2):
                run(c, "g.V().has('eid',a).as('x').V().has('eid',t).addE('uses').from('x').iterate(); graph.tx().commit()",
                    {"a": f"agent-{a}", "t": f"tool-{t}"})
        for i in range(len(TOPICS)):
            j = (i + 1) % len(TOPICS)
            run(c, "g.V().has('eid',a).as('x').V().has('eid',b).addE('related').from('x').iterate(); graph.tx().commit()",
                {"a": f"ent-{i}", "b": f"ent-{j}"})
        return run(c, "[g.V().count().next(), g.E().count().next()]")[0]
    finally:
        c.close()


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 400
    print("loaded:", build(n))
