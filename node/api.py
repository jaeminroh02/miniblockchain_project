# node/api.py
import os
import requests
from node.peers import Peers
from core.block import Block
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from typing import List

from core.blockchain import Blockchain
from core.transaction import Transaction
from node.mempool import Mempool

# -------------------------
# 노드 전역 상태
# -------------------------
app = FastAPI(title="MiniChain Node API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 프론트엔드 정적 파일 서빙 (`web/` 디렉터리)
app.mount("/web", StaticFiles(directory="web", html=True), name="web")


@app.get("/", include_in_schema=False)
def root():
    """
    브라우저에서 루트('/')로 접속하면 /web/ 로 리다이렉트
    """
    return RedirectResponse(url="/web/")

blockchain = Blockchain(difficulty=3)
mempool = Mempool()

peers = Peers()
NODE_URL = os.getenv("NODE_URL", "http://127.0.0.1:8000").rstrip("/")

TX_PER_BLOCK = 2  # 한 블록에 포함할 트랜잭션 수


# -------------------------
# 체인 동기화(가장 긴 유효 체인 선택)
# -------------------------

def _reconstruct_blocks_from_chain_dict(data: dict) -> list[Block]:
    """
    /chain 응답(JSON dict)으로부터 Block 리스트를 복원합니다.
    """
    blocks_data = data.get("blocks", [])
    blocks: list[Block] = []

    for bd in blocks_data:
        txs: list[Transaction] = []
        for td in bd.get("transactions", []):
            txs.append(
                Transaction(
                    sender=td["sender"],
                    payload=td["payload"],
                    signature=td["signature"],
                    timestamp=td["timestamp"],
                )
            )
        block = Block(
            index=bd["index"],
            prev_hash=bd["prev_hash"],
            transactions=txs,
            timestamp=bd["timestamp"],
            nonce=bd["nonce"],
        )
        # 저장된 해시 사용 (PoW 검증은 is_valid_chain에서)
        block.hash = bd["hash"]
        blocks.append(block)

    return blocks


def sync_with_peers() -> bool:
    """
    peers의 /chain 을 조회해서
    - 유효하고
    - 현재보다 더 긴 체인이 있으면
    해당 체인으로 교체합니다.
    """
    best_blocks = None
    best_length = len(blockchain.blocks)

    for peer in peers.list():
        try:
            res = requests.get(f"{peer}/chain", timeout=2)
            if not res.ok:
                continue
            data = res.json()
            candidate_blocks = _reconstruct_blocks_from_chain_dict(data)
            if not candidate_blocks:
                continue

            # 체인 전체 검증
            if not blockchain.is_valid_chain(candidate_blocks):
                continue

            cand_len = len(candidate_blocks)
            # 더 긴 체인을 우선 선택,
            # 길이가 같다면 마지막 블록 해시 기준으로 결정(간단한 tie-breaker)
            if cand_len > best_length:
                best_blocks = candidate_blocks
                best_length = cand_len
            elif cand_len == best_length and cand_len > 0:
                current_tip_hash = blockchain.blocks[-1].hash
                cand_tip_hash = candidate_blocks[-1].hash
                if cand_tip_hash < current_tip_hash:
                    best_blocks = candidate_blocks
                    best_length = cand_len
        except Exception:
            # 개별 peer 실패는 무시
            continue

    if best_blocks is not None:
        blockchain.blocks = best_blocks
        return True

    return False


# -------------------------
# Request Models
# -------------------------
class TransactionRequest(BaseModel):
    sender: str
    payload: str
    signature: str

class PeerAddRequest(BaseModel):
    url: str

class BlockRequest(BaseModel):
    index: int
    prev_hash: str
    hash: str
    timestamp: float
    nonce: int
    transactions: list[dict]


# -------------------------
# API Endpoints
# -------------------------

@app.post("/tx/new")
def new_transaction(tx_req: TransactionRequest, propagate: bool = True):
    """
    새 트랜잭션 제출
    """
    tx = Transaction(
        sender=tx_req.sender,
        payload=tx_req.payload,
        signature=tx_req.signature,
    )

    if not mempool.add_transaction(tx):
        raise HTTPException(
            status_code=400, detail="Invalid or duplicate transaction"
        )

    # 다른 피어들에게 트랜잭션 전파 (propagate=True 로 들어온 최초 요청일 때만)
    if propagate:
        payload = tx_req.model_dump()
        for peer in peers.list():
            try:
                # 다시 되돌아와서 무한 루프가 생기지 않도록 propagate=false 로 전달
                requests.post(
                    f"{peer}/tx/new",
                    params={"propagate": "false"},
                    json=payload,
                    timeout=1.5,
                )
            except Exception:
                # 피어 한두 개 실패해도 전체 처리에는 영향 없도록 무시
                pass

    return {
        "message": "Transaction accepted",
        "tx_hash": tx.tx_hash,
        "mempool_size": mempool.size(),
    }


@app.post("/mine")
def mine_block():
    """
    mempool에 쌓인 트랜잭션으로 블록 생성 (PoW)
    """
    if mempool.size() == 0:
        raise HTTPException(status_code=400, detail="No transactions to mine")

    txs = mempool.get_transactions(TX_PER_BLOCK)

    try:
        block = blockchain.make_block(txs)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    added = blockchain.add_block(block)
    if not added:
        raise HTTPException(status_code=500, detail="Failed to add block")

    # mempool에서 제거
    mempool.remove_transactions(txs)

    # peers에게 새 블록 전파
    block_payload = block.to_dict()
    for peer in peers.list():
        try:
            requests.post(f"{peer}/block/new", json=block_payload, timeout=1.5)
        except Exception:
            pass

    return {
        "message": "Block mined successfully",
        "block_index": block.index,
        "block_hash": block.hash,
        "nonce": block.nonce,
        "remaining_mempool": mempool.size()
    }


@app.get("/chain")
def get_chain():
    """
    블록체인 전체 조회
    """
    return blockchain.to_dict()



@app.post("/peers/add")
def add_peer(req: PeerAddRequest):
    peers.add(req.url)
    return {"message": "peer added", "peers": peers.list()}


@app.get("/peers")
def list_peers():
    return {"node": NODE_URL, "peers": peers.list()}


@app.post("/block/new")
def receive_block(b: BlockRequest):
    # dict -> Transaction 복원
    txs = []
    for td in b.transactions:
        txs.append(Transaction(
            sender=td["sender"],
            payload=td["payload"],
            signature=td["signature"],
            timestamp=td["timestamp"]
        ))

    new_block = Block(
        index=b.index,
        prev_hash=b.prev_hash,
        transactions=txs,
        timestamp=b.timestamp,
        nonce=b.nonce
    )
    new_block.hash = b.hash  # 수신한 hash 사용

    # 체인에 추가 시도
    ok = blockchain.add_block(new_block)
    if not ok:
        # 현재 체인이 상대와 달라서 붙지 않는 경우가 있을 수 있으므로
        # peers의 /chain을 조회해서 동기화 시도 후 한 번 더 시도
        synced = sync_with_peers()
        if synced:
            ok_after_sync = blockchain.add_block(new_block)
            if ok_after_sync:
                mempool.remove_transactions(txs)
                return {
                    "message": "block accepted after sync",
                    "height": blockchain.height(),
                }

        # 여전히 붙일 수 없으면 거절
        raise HTTPException(status_code=400, detail="Invalid block")

    # mempool에서 이미 포함된 tx 제거(있을 수 있으니)
    mempool.remove_transactions(txs)

    return {"message": "block accepted", "height": blockchain.height()}