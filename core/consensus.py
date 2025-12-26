# core/consensus.py
from core.block import Block


def proof_of_work(block: Block, difficulty: int) -> Block:
    """
    PoW 마이닝:
    - block.hash가 'difficulty' 개수만큼 0으로 시작할 때까지
      nonce를 증가시키며 해시를 재계산
    """
    assert difficulty >= 1, "difficulty must be >= 1"

    prefix = "0" * difficulty

    while True:
        block.hash = block.calculate_hash()
        if block.hash.startswith(prefix):
            return block
        block.nonce += 1
