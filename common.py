"""What the demo's api, worker and migration share: the database and the key-value store."""

import os
import socket

import pg8000.native


def database():
    return pg8000.native.Connection(
        host=os.environ["DATABASE_HOST"],
        user=os.environ["DATABASE_USER"],
        password=os.environ["DATABASE_PASSWORD"],
        database=os.environ["DATABASE_NAME"],
        timeout=5,
    )


def valkey(*args):
    """Send one command to valkey over its plain protocol and answer its reply."""
    with socket.create_connection((os.environ["VALKEY_HOST"], 6379), timeout=5) as conn:
        parts = [b"*%d\r\n" % len(args)]
        for arg in args:
            data = arg if isinstance(arg, bytes) else str(arg).encode()
            parts.append(b"$%d\r\n%s\r\n" % (len(data), data))
        conn.sendall(b"".join(parts))
        return _reply(conn.makefile("rb"))


def _reply(f):
    line = f.readline().rstrip(b"\r\n")
    kind, rest = line[:1], line[1:]
    if kind == b"+":
        return rest.decode()
    if kind == b"-":
        raise RuntimeError(rest.decode())
    if kind == b":":
        return int(rest)
    if kind == b"$":
        n = int(rest)
        if n < 0:
            return None
        data = f.read(n + 2)[:n]
        return data.decode()
    raise RuntimeError("unexpected reply from valkey")
