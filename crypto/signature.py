# crypto/signature.py
from eth_account import Account
from eth_account.messages import encode_defunct


def sign_payload(private_key: str, payload: str) -> str:
    """
    payload(문자열)을 개인키로 서명하고 signature(hex)를 반환합니다.
    - private_key: '0x'가 있든 없든 처리 가능
    """
    msg = encode_defunct(text=payload)
    signed = Account.sign_message(msg, private_key=private_key)
    return signed.signature.hex()


def verify_payload_signature(sender_address: str, payload: str, signature_hex: str) -> bool:
    """
    sender_address가 payload를 signature로 서명한 것이 맞는지 검증합니다.
    """
    try:
        msg = encode_defunct(text=payload)
        recovered = Account.recover_message(msg, signature=signature_hex)
        return recovered.lower() == sender_address.lower()
    except Exception:
        return False
