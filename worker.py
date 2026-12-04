"""The demo's worker: counts its beats in valkey every few seconds."""

import time

from common import valkey

if __name__ == "__main__":
    while True:
        try:
            valkey("INCR", "worker:beats")
        except Exception:
            pass
        time.sleep(5)
