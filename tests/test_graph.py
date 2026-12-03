"""Integration tests. They need the stack running: ./scripts/up.sh, then load the data."""
import uuid
import pytest
from gremlin_python.driver.protocol import GremlinServerError
from janusops.conn import connect, run
from janusops import retrieve


@pytest.fixture(scope="module")
def c():
    c = connect()
    yield c
    c.close()


def test_indexes_enabled(c):
    st = run(c, "m=graph.openManagement(); r=[m.getGraphIndex('byEid').getIndexStatus(m.getPropertyKey('eid')).name(), m.getGraphIndex('search').getIndexStatus(m.getPropertyKey('text')).name()]; m.rollback(); r")
    assert set(st) == {"ENABLED"}


def test_eid_is_unique(c):
    eid = f"t-{uuid.uuid4().hex[:8]}"
    q = "g.addV('doc').property('eid',e).property('kind','doc').iterate(); graph.tx().commit()"
    run(c, q, {"e": eid})
    with pytest.raises(GremlinServerError, match="uniqueness"):
        run(c, q, {"e": eid})
    run(c, "graph.tx().rollback(); g.V().has('eid',e).drop().iterate(); graph.tx().commit()", {"e": eid})


def test_text_search_uses_index(c):
    assert retrieve.search(c, "failover", 3)


def test_two_hop_expand_returns_docs(c):
    out = retrieve.neighbors(c, "failover")
    assert out and all(x.startswith("doc-") for x in out)


def test_mcp_tools_registered():
    from janusops import mcp_server
    names = {t.name for t in mcp_server.mcp._tool_manager.list_tools()}
    assert names == {"search_docs", "related_docs", "graph_stats"}
