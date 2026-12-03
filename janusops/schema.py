"""Knowledge graph schema: entities, documents, tools, agents.

Composite index on `eid` for exact lookup, mixed index on `text` and `name`
(Elasticsearch) for retrieval. Safe to run twice.
"""
import time
from .conn import connect, run

SCHEMA = r"""
mgmt = graph.openManagement()
if (mgmt.getPropertyKey('eid') == null) {
  eid  = mgmt.makePropertyKey('eid').dataType(String.class).make()
  name = mgmt.makePropertyKey('name').dataType(String.class).make()
  text = mgmt.makePropertyKey('text').dataType(String.class).make()
  kind = mgmt.makePropertyKey('kind').dataType(String.class).make()
  w    = mgmt.makePropertyKey('weight').dataType(Double.class).make()
  ['agent','tool','doc','entity'].each { mgmt.makeVertexLabel(it).make() }
  ['uses','mentions','related'].each { mgmt.makeEdgeLabel(it).multiplicity(MULTI).make() }
  mgmt.buildIndex('byEid', Vertex.class).addKey(eid).unique().buildCompositeIndex()
  mgmt.buildIndex('byKind', Vertex.class).addKey(kind).buildCompositeIndex()
  mgmt.buildIndex('search', Vertex.class).addKey(text, Mapping.TEXT.asParameter()).addKey(name, Mapping.STRING.asParameter()).buildMixedIndex('search')
  mgmt.commit()
  'created'
} else { mgmt.rollback(); 'exists' }
"""


def apply():
    c = connect()
    try:
        out = run(c, SCHEMA)
        for _ in range(30):
            st = run(c, "m=graph.openManagement(); r=[m.getGraphIndex('byEid').getIndexStatus(m.getPropertyKey('eid')).name(), m.getGraphIndex('search').getIndexStatus(m.getPropertyKey('text')).name()]; m.rollback(); r")
            if set(st) == {"ENABLED"}:
                break
            time.sleep(2)
        return out[0]
    finally:
        c.close()


if __name__ == "__main__":
    print("schema:", apply())
