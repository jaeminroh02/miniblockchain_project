# node/peers.py
from typing import Set

class Peers:
    def __init__(self):
        self._peers: Set[str] = set()

    def add(self, url: str) -> None:
        url = url.strip().rstrip("/")
        if url:
            self._peers.add(url)

    def list(self):
        return sorted(self._peers)
