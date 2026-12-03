"""Stop one of two Cassandra nodes under a live graph and record what still works.

Run from the repo root:  python -m janusops.drill_failover
"""
import subprocess
import sys
import time
from .conn import connect, run


def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout.strip()


def attempt(label, script, binds=None):
    c = connect()
    t = time.perf_counter()
    try:
        run(c, script, binds, timeout=40)
        return f"{label}: ok in {(time.perf_counter() - t) * 1000:.0f} ms"
    except Exception as e:  # report the real error class and first line
        msg = str(e).replace("\n", " ")[:140]
        return f"{label}: FAILED after {(time.perf_counter() - t) * 1000:.0f} ms ({type(e).__name__}: {msg})"
    finally:
        try:
            c.close()
        except Exception:
            pass


def count():
    c = connect()
    try:
        return run(c, "g.V().count().next()", timeout=40)[0]
    finally:
        c.close()


def main():
    run_id = int(time.time())
    before = count()
    print(f"vertices before: {before}")
    print(attempt("baseline read ", "g.V().has('eid','doc-1').values('name').toList()"))
    print(attempt("baseline write", f"g.addV('doc').property('eid','drill-{run_id}-0').property('kind','doc').iterate(); graph.tx().commit()"))
    print("stopping cassandra-2 ...")
    sh("docker compose stop cassandra-2")
    time.sleep(20)
    print(attempt("read, 1 node down ", "g.V().has('eid','doc-2').values('name').toList()"))
    print(attempt("write, 1 node down", f"g.addV('doc').property('eid','drill-{run_id}-1').property('kind','doc').iterate(); graph.tx().commit()"))
    print(attempt("write w/o unique key, 1 node down", "g.addV('doc').property('kind','drill').iterate(); graph.tx().commit()"))
    print("starting cassandra-2 ...")
    sh("docker compose start cassandra-2")
    for _ in range(40):
        if sh("docker compose exec -T cassandra-1 nodetool status | grep -c '^UN'") == "2":
            break
        time.sleep(5)
    time.sleep(15)
    print(attempt("read, recovered ", "g.V().has('eid','doc-3').values('name').toList()"))
    print(attempt("write, recovered", f"g.addV('doc').property('eid','drill-{run_id}-2').property('kind','doc').iterate(); graph.tx().commit()"))
    print(f"vertices after: {count()}")
    print(sh("docker compose exec -T cassandra-1 nodetool repair janusgraph 2>&1 | tail -1"))


if __name__ == "__main__":
    sys.exit(main())
