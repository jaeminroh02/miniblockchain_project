## MiniBlockchain 프로젝트

간단한 텍스트 자산을 다루는 **미니 블록체인 + 웹 UI + FastAPI 노드** 프로젝트입니다.  
여러 노드가 서로 피어로 연결되고, 텍스트를 트랜잭션으로 만들어 체인에 기록할 수 있습니다.

### 주요 구성

- **core/**
  - **block.py, blockchain.py, transaction.py, consensus.py**: 블록/트랜잭션 정의와 PoW(Proof of Work) 로직
- **crypto/**
  - **wallet.py, signature.py, make_signature.py**: 지갑 및 서명/검증 관련 유틸
- **node/**
  - **api.py**: FastAPI 기반 노드 HTTP API (`/tx/new`, `/mine`, `/chain`, `/peers` 등)
  - **mempool.py, peers.py**: 메모리 풀, 피어 목록 관리
- **web/**
  - **index.html**: ethers.js를 사용한 간단한 웹 UI (지갑 생성, 트랜잭션 생성/전송, 마이닝, 피어 관리)
- **data/**
  - **chain.json**: 체인 스냅샷 파일 (옵션)

---

## 실행 방법

### 1. 가상환경 활성화

```bash
cd /Users/rohjaemin/project/miniblockchain_project
source venv/bin/activate
```

### 2. 노드 API 서버 실행 (FastAPI + uvicorn)

```bash
uvicorn node.api:app --reload --host 0.0.0.0 --port 8000
```

- 기본 접속: `http://127.0.0.1:8000`
- 웹 UI: 브라우저에서 `http://127.0.0.1:8000/web/` 접속

다른 포트(예: 8001, 8002)로 여러 노드를 띄우면 `/peers` API를 통해 서로 피어로 연결할 수 있습니다.

---

## Web UI 사용법 (간단)

- **노드 API Base URL**: 현재 접속하려는 노드 주소를 입력합니다. (예: `http://127.0.0.1:8000`)
- **랜덤 개인키 생성** 버튼으로 새 지갑(개인키/주소)을 만들 수 있습니다.
- **payload**에 서명할 텍스트(메모, 아이디어 등)를 입력한 뒤,  
  **"서명 후 /tx/new 전송"** 버튼으로 트랜잭션을 생성하여 노드로 전송합니다.
- **/mine 실행** 버튼으로 현재 mempool에 있는 트랜잭션들로 새 블록을 마이닝합니다.
- **/chain 조회** 버튼으로 전체 체인을 JSON 형태로 확인할 수 있습니다.
- **/peers/add**, **/peers 조회** 버튼으로 피어 정보를 관리할 수 있습니다.

---

## 앞으로의 확장 아이디어

- 블록/트랜잭션에 **추가 메타데이터**(태그, 카테고리, 파일 해시 등) 붙이기
- 간단한 **블록 탐색기 UI** (블록별 상세 조회 페이지)
- AI를 활용한
  - 체인 데이터 요약(예: “최근 10개 블록 요약”)
  - 특정 주소/키워드 기반 인사이트 제공 등

이 README와 AI 적용 스타일을 기반으로, 이후 변경/추가가 필요하면 README를 계속 업데이트하면서 관리해 주세요.

*** End of File

