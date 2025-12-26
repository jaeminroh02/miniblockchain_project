# node/mempool.py
from typing import List
from core.transaction import Transaction


class Mempool:
    """
    간단한 미확정 트랜잭션 풀
    """

    def __init__(self):
        self.transactions: List[Transaction] = []

    def add_transaction(self, tx: Transaction) -> bool:
        """
        트랜잭션을 mempool에 추가
        - 유효성 검증 통과해야 함
        - 중복 tx_hash는 거부
        """
        if not tx.is_valid():
            return False

        if self._is_duplicate(tx):
            return False

        self.transactions.append(tx)
        return True

    def _is_duplicate(self, tx: Transaction) -> bool:
        return any(existing.tx_hash == tx.tx_hash for existing in self.transactions)

    def get_transactions(self, limit: int) -> List[Transaction]:
        """
        블록 생성을 위해 앞에서 limit개 꺼내기
        """
        return self.transactions[:limit]

    def remove_transactions(self, txs: List[Transaction]) -> None:
        """
        블록에 포함된 트랜잭션 제거
        """
        tx_hashes = {tx.tx_hash for tx in txs}
        self.transactions = [
            tx for tx in self.transactions if tx.tx_hash not in tx_hashes
        ]

    def size(self) -> int:
        return len(self.transactions)

    def clear(self) -> None:
        self.transactions.clear()
