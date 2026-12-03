"""Graph-assisted retrieval: text search in the index, then walk the graph."""
import sys
import time
from .conn import connect, run


def search(c, term, limit=5):
    return run(c, "g.V().has('text', textContains(q)).limit(n).values('eid').toList()", {"q": term, "n": limit})


def neighbors(c, term, limit=5):
    """Docs matching term, plus other docs that share an entity with them (2 hops)."""
    return run(c, """
      g.V().has('text', textContains(q)).limit(n).out('mentions').in('mentions').hasLabel('doc')
       .dedup().limit(20).values('eid').toList()""", {"q": term, "n": limit})


if __name__ == "__main__":
    term = sys.argv[1] if len(sys.argv) > 1 else "failover"
    c = connect()
    try:
        t = time.perf_counter(); hits = search(c, term); a = (time.perf_counter() - t) * 1000
        t = time.perf_counter(); rel = neighbors(c, term); b = (time.perf_counter() - t) * 1000
        print(f"index search: {len(hits)} hits in {a:.0f} ms | 2-hop expand: {len(rel)} docs in {b:.0f} ms")
    finally:
        c.close()
