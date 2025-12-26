# core/transaction.py
import time
import hashlib
import json
from crypto.signature import verify_payload_signature

class Transaction:
    def __init__(self, sender: str, payload: str, signature: str, timestamp=None):
        """
        sender: 서명자의 주소 (public address)
        payload: 저장할 텍스트 데이터
        signature: payload에 대한 서명값
        timestamp: 트랜잭션 생성 시간
        """
        self.sender = sender
        self.payload = payload
        self.signature = signature
        self.timestamp = timestamp or time.time()
        self.tx_hash = self.calculate_hash()

    def calculate_hash(self) -> str:
        """
        트랜잭션 자체를 식별하기 위한 해시
        """
        tx_data = {
            "sender": self.sender,
            "payload": self.payload,
            "signature": self.signature,
            "timestamp": self.timestamp
        }
        encoded = json.dumps(tx_data, sort_keys=True).encode()
        return hashlib.sha256(encoded).hexdigest()

    def to_dict(self) -> dict:
        """
        블록에 포함되거나 JSON으로 전송하기 위한 형태
        """
        return {
            "sender": self.sender,
            "payload": self.payload,
            "signature": self.signature,
            "timestamp": self.timestamp,
            "tx_hash": self.tx_hash
        }

    def is_valid(self) -> bool:
        """
        트랜잭션이 유효한지 검증:
        - sender 형식 최소 검증
        - payload 비어있지 않은지
        - signature가 sender의 개인키로 payload를 서명한 것이 맞는지
        """
        if not isinstance(self.sender, str) or not self.sender.startswith("0x") or len(self.sender) < 10:
            return False

        if not isinstance(self.payload, str) or len(self.payload.strip()) == 0:
            return False

        if not isinstance(self.signature, str) or len(self.signature.strip()) == 0:
            return False

        return verify_payload_signature(self.sender, self.payload, self.signature)
