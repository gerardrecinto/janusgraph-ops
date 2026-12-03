import os
from gremlin_python.driver import client, serializer

URL = os.environ.get("JG_URL", "ws://localhost:8182/gremlin")


def connect():
    return client.Client(URL, "g", message_serializer=serializer.GraphSONSerializersV3d0(), pool_size=2)


def run(c, script, bindings=None, timeout=60):
    return c.submit(script, bindings or {}).all().result(timeout=timeout)
