# core/blockchain.py
import json
from typing import List, Optional

from core.block import Block
from core.transaction import Transaction
from core.consensus import proof_of_work


class Blockchain:
    """
    - blocks: 확정된 블록들의 리스트
    - difficulty: PoW 난이도 (2~4 정도로 시작 추천)
    """

    def __init__(self, difficulty: int = 3):
        self.difficulty = difficulty
        self.blocks: List[Block] = []
        self._create_genesis_block()

    # ---------- Genesis ----------
    def _create_genesis_block(self) -> None:
        """
        제네시스 블록(첫 블록)은 모든 노드에서 동일해야 하므로
        '고정된 값'으로 만드는 게 중요합니다.
        """
        genesis_tx = Transaction(
            sender="GENESIS",
            payload="Genesis Block",
            signature="GENESIS",
            timestamp=0.0
        )

        genesis_block = Block(
            index=0,
            prev_hash="0" * 64,
            transactions=[genesis_tx],
            timestamp=0.0,
            nonce=0
        )
        # hash는 생성자에서 계산됨
        self.blocks.append(genesis_block)

    # ---------- Basic getters ----------
    def latest_block(self) -> Block:
        return self.blocks[-1]

    def height(self) -> int:
        """
        블록 높이 = 마지막 블록 index
        """
        return self.latest_block().index

    # ---------- Validation ----------
    def is_valid_new_block(self, new_block: Block, prev_block: Block) -> bool:
        """
        새 블록이 체인에 붙을 수 있는지 검증합니다.
        (PoW 검증은 다음 단계에서 추가할 수 있습니다.)
        """
        # 1) 인덱스는 1 증가해야 함
        if new_block.index != prev_block.index + 1:
            return False

        # 2) prev_hash가 실제 이전 블록 해시와 같아야 함
        if new_block.prev_hash != prev_block.hash:
            return False

        # 3) 블록 해시 재계산 값과 저장된 해시가 같아야 함
        if new_block.calculate_hash() != new_block.hash:
            return False

        # 4) PoW 난이도 조건 만족 여부
        if not new_block.hash.startswith("0" * self.difficulty):
            return False

        return True

    def is_valid_chain(self, blocks: List[Block]) -> bool:
        """
        전달받은 체인(블록 리스트)이 전체적으로 유효한지 확인합니다.
        (네트워크 동기화에서 중요)
        """
        if not blocks:
            return False

        # 제네시스 블록 비교(간단 버전): index/prev_hash/timestamp 등이 동일한지
        # *실제 운영이라면 제네시스의 hash까지 고정 비교하는게 좋습니다.
        local_genesis = self.blocks[0]
        remote_genesis = blocks[0]
        if remote_genesis.index != local_genesis.index:
            return False
        if remote_genesis.prev_hash != local_genesis.prev_hash:
            return False
        if remote_genesis.timestamp != local_genesis.timestamp:
            return False
        if remote_genesis.hash != local_genesis.hash:
            return False

        # 나머지 블록 검증
        for i in range(1, len(blocks)):
            if not self.is_valid_new_block(blocks[i], blocks[i - 1]):
                return False

        return True

    # ---------- Add block ----------
    def add_block(self, new_block: Block) -> bool:
        """
        체인에 새 블록을 추가합니다.
        """
        prev = self.latest_block()
        if not self.is_valid_new_block(new_block, prev):
            return False

        self.blocks.append(new_block)
        return True

    # ---------- Helpers ----------
    def make_block(self, transactions: List[Transaction]) -> Block:
        """
        트랜잭션 목록으로 새 블록을 만들고 PoW를 수행합니다.
        """
        valid_txs = [tx for tx in transactions if tx.is_valid()]
        if len(valid_txs) == 0:
            raise ValueError("유효한 트랜잭션이 없습니다. 블록을 생성할 수 없습니다.")

        prev = self.latest_block()
        new_block = Block(
            index=prev.index + 1,
            prev_hash=prev.hash,
            transactions=valid_txs
        )

        # PoW 수행
        mined_block = proof_of_work(new_block, self.difficulty)
        return mined_block

    # ---------- Serialization ----------
    def to_dict(self) -> dict:
        return {
            "difficulty": self.difficulty,
            "length": len(self.blocks),
            "blocks": [b.to_dict() for b in self.blocks]
        }

    def save_to_file(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)

    @staticmethod
    def from_file(path: str, difficulty: int = 3) -> "Blockchain":
        """
        파일에서 체인을 복원합니다.
        - 주의: Transaction/Block 복원 로직이 필요합니다.
        - 지금 단계에서는 '동작 확인'을 위해 최소 형태로 제공합니다.
        """
        bc = Blockchain(difficulty=difficulty)
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        # 제네시스는 이미 있으니, 1번부터 복원
        blocks_data = data.get("blocks", [])
        bc.blocks = [bc.blocks[0]]  # genesis 유지

        for bd in blocks_data[1:]:
            txs = []
            for td in bd.get("transactions", []):
                txs.append(Transaction(
                    sender=td["sender"],
                    payload=td["payload"],
                    signature=td["signature"],
                    timestamp=td["timestamp"]
                ))
            block = Block(
                index=bd["index"],
                prev_hash=bd["prev_hash"],
                transactions=txs,
                timestamp=bd["timestamp"],
                nonce=bd["nonce"]
            )
            # 저장된 해시로 덮어쓰기(검증은 is_valid_chain에서)
            block.hash = bd["hash"]
            bc.blocks.append(block)

        # 복원된 체인이 유효하지 않으면 예외로 막아도 되는데,
        # 지금은 False 반환 대신 그냥 로딩된 상태로 둡니다.
        return bc
