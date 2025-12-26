# core/block.py
import time
import hashlib
import json
from core.transaction import Transaction

class Block:
    def __init__(
        self,
        index: int,
        prev_hash: str,
        transactions: list[Transaction],
        timestamp=None,
        nonce: int = 0
    ):
        self.index = index
        self.prev_hash = prev_hash
        self.transactions = transactions
        self.timestamp = timestamp or time.time()
        self.nonce = nonce
        self.hash = self.calculate_hash()

    def calculate_hash(self) -> str:
        """
        블록 헤더 + 트랜잭션 목록을 기반으로 해시 생성
        """
        block_data = {
            "index": self.index,
            "prev_hash": self.prev_hash,
            "transactions": [tx.to_dict() for tx in self.transactions],
            "timestamp": self.timestamp,
            "nonce": self.nonce
        }
        encoded = json.dumps(block_data, sort_keys=True).encode()
        return hashlib.sha256(encoded).hexdigest()

    def to_dict(self) -> dict:
        """
        체인 전체를 JSON으로 반환할 때 사용
        """
        return {
            "index": self.index,
            "prev_hash": self.prev_hash,
            "hash": self.hash,
            "timestamp": self.timestamp,
            "nonce": self.nonce,
            "transactions": [tx.to_dict() for tx in self.transactions]
        }
