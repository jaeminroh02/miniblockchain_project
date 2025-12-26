# make_signature.py
from eth_account import Account
from signature import sign_payload

acct = Account.create()
address = acct.address
private_key = acct.key.hex()

payload = "Postman 테스트 트랜잭션"

signature = sign_payload(private_key, payload)

print("address:", address)
print("payload:", payload)
print("signature:", signature)
