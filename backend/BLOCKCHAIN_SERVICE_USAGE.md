# BlockchainService Usage Guide

## Overview

The `BlockchainService` class provides a clean, single-module interface for interacting with the VotingWithFace smart contract. It handles all configuration, connection, and contract interactions.

## Setup

### 1. Set Environment Variables

Before using the service, set these environment variables:

```powershell
# Required
$env:CONTRACT_ADDRESS = "0xYourDeployedContractAddress"
$env:CONTRACT_ABI_PATH = "contracts/VotingWithFace.abi.json"

# Optional (defaults provided)
$env:RPC_URL = "https://eth-mainnet.g.alchemy.com/v2/NhRUp1GHwvckeUzedD6I3"
$env:PRIVATE_KEY = "0xYourPrivateKey"  # Required for voting, optional for read-only
```

### 2. Initialize in FastAPI

In your `main.py`, initialize the service at startup:

```python
from backend.blockchain_service import initialize_service, BlockchainServiceError

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    try:
        initialize_service()
        print("✓ BlockchainService initialized successfully")
    except BlockchainServiceError as e:
        print(f"⚠ BlockchainService not available: {str(e)}")
        print("  Some endpoints will be unavailable.")
```

### 3. Use in Routes

In your route files, import and use the service:

```python
from backend.blockchain_service import get_service, BlockchainServiceError
from fastapi import HTTPException, status

@router.post("/api/vote")
async def cast_vote(vote_data: VoteRequest):
    try:
        service = get_service()
        
        # Convert face embedding string to bytes
        face_embedding_bytes = bytes.fromhex(vote_data.face_embedding.replace('0x', ''))
        
        # Cast vote
        result = service.vote(
            candidate_id=vote_data.candidate_id,
            user_id=vote_data.user_id,
            face_embedding=face_embedding_bytes
        )
        
        return {
            "success": True,
            "transaction_hash": result["transaction_hash"],
            "block_number": result["block_number"]
        }
    
    except BlockchainServiceError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
```

## API Methods

### `vote(candidate_id: int, user_id: int, face_embedding: bytes)`

Casts a vote on the blockchain.

**Parameters:**
- `candidate_id`: ID of the candidate (non-negative integer)
- `user_id`: Unique user identifier (positive integer)
- `face_embedding`: Face embedding as bytes

**Returns:**
```python
{
    "transaction_hash": "0x...",
    "block_number": 12345,
    "gas_used": 150000,
    "status": "success",
    "contract_address": "0x..."
}
```

**Raises:**
- `BlockchainServiceError`: If voting fails, already voted, or private key not configured

---

### `get_voter(address: str)`

Gets voter information from the contract.

**Parameters:**
- `address`: Ethereum address (with or without 0x prefix)

**Returns:**
```python
{
    "user_id": 12345,
    "candidate_id": 0,
    "face_embedding": "0xabcd...",  # Hex string
    "has_voted": True,
    "voter_address": "0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb"
}
```

**Raises:**
- `BlockchainServiceError`: If address is invalid or retrieval fails

---

### `get_candidate(candidate_id: int)`

Gets candidate information from the contract.

**Parameters:**
- `candidate_id`: ID of the candidate (non-negative integer)

**Returns:**
```python
{
    "candidate_id": 0,
    "name": "Alice Johnson",
    "vote_count": 42
}
```

**Raises:**
- `BlockchainServiceError`: If candidate doesn't exist or retrieval fails

---

### `get_contract_info()`

Gets general contract information and connection status.

**Returns:**
```python
{
    "contract_address": "0x...",
    "chain_id": 1,
    "latest_block_number": 12345,
    "network_connected": True,
    "has_private_key": True
}
```

## Example: Complete Route Implementation

```python
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from backend.blockchain_service import get_service, BlockchainServiceError

router = APIRouter(prefix="/api/blockchain", tags=["blockchain"])

class VoteRequest(BaseModel):
    candidate_id: int
    user_id: int
    face_embedding: str  # Hex string

@router.post("/vote")
async def vote_on_blockchain(request: VoteRequest):
    """Cast a vote on the blockchain"""
    try:
        service = get_service()
        
        # Convert hex string to bytes
        face_bytes = bytes.fromhex(request.face_embedding.replace('0x', ''))
        
        result = service.vote(
            candidate_id=request.candidate_id,
            user_id=request.user_id,
            face_embedding=face_bytes
        )
        
        return {
            "success": True,
            "message": "Vote cast successfully",
            **result
        }
    
    except BlockchainServiceError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@router.get("/voter/{address}")
async def get_voter_info(address: str):
    """Get voter information from blockchain"""
    try:
        service = get_service()
        voter_info = service.get_voter(address)
        return voter_info
    
    except BlockchainServiceError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@router.get("/candidate/{candidate_id}")
async def get_candidate_info(candidate_id: int):
    """Get candidate information from blockchain"""
    try:
        service = get_service()
        candidate_info = service.get_candidate(candidate_id)
        return candidate_info
    
    except BlockchainServiceError as e:
        if "does not exist" in str(e).lower():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(e)
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
```

## Error Handling

The service raises `BlockchainServiceError` for all errors. Common scenarios:

1. **Missing Configuration:**
   ```python
   BlockchainServiceError("CONTRACT_ADDRESS environment variable is required...")
   ```

2. **Already Voted:**
   ```python
   BlockchainServiceError("You have already voted. Each address can only vote once.")
   ```

3. **Invalid Candidate:**
   ```python
   BlockchainServiceError("Candidate with ID 999 does not exist")
   ```

4. **Private Key Missing:**
   ```python
   BlockchainServiceError("Private key is required for voting...")
   ```

## Notes

- The service creates a singleton instance on first use via `get_service()`
- All configuration is read from environment variables
- The service handles connection, gas estimation, and transaction signing automatically
- Read-only operations (get_voter, get_candidate) work without a private key
- Write operations (vote) require a private key

