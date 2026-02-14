# Dynamic Voting System with Facial Recognition - Complete Workflow Guide

This document describes the complete workflow for the dynamic blockchain voting system that uses facial recognition and stores face embeddings on-chain.

## Overview

The system has been enhanced to support:
1. **Dynamic candidate loading** from database or blockchain
2. **Facial recognition voting** using TensorFlow/DeepFace (FaceNet)
3. **On-chain storage** of face embeddings as bytes
4. **Double-vote prevention** via blockchain and face verification

## Architecture

```
User → Capture Face → Generate Embedding → Convert to Bytes → Vote on Blockchain → Verify Vote
```

## Key Components

### 1. Smart Contract (`VotingWithFace.sol`)

**New Features:**
- `addCandidate(string memory _name)` - Add a single candidate (owner only)
- `addCandidates(string[] memory _names)` - Add multiple candidates at once (owner only)
- Candidates can now be added dynamically after deployment

**Existing Features:**
- `vote(uint256 _userId, uint256 _candidateId, bytes calldata _faceEmbedding)` - Cast vote with face embedding
- `getVoter(address _voter)` - Get voter information including face embedding
- `getCandidateVoteCount(uint256 _candidateId)` - Get vote count for a candidate
- `getAllCandidateIds()` - Get all candidate IDs

### 2. Embedding Utilities (`backend/embedding_utils.py`)

**Functions:**
- `embedding_to_bytes(embedding)` - Convert numpy array/list to bytes
- `bytes_to_embedding(embedding_bytes)` - Convert bytes back to numpy array
- `embedding_to_hex(embedding)` - Convert to hex string (for debugging)
- `hex_to_embedding(hex_string)` - Convert hex string back to embedding

### 3. Workflow Script (`backend/voting_workflow_example.py`)

Complete example showing the full voting workflow with facial recognition.

### 4. Deployment Script (`backend/deploy_contract.py`)

**New Function:**
- `deploy_with_database_candidates()` - Deploy contract with candidates from database

## Setup Instructions

### 1. Environment Variables

Set the following environment variables:

```powershell
# Required
$env:CONTRACT_ADDRESS = "0xYourDeployedContractAddress"
$env:CONTRACT_ABI_PATH = "contracts/VotingWithFace.abi.json"
$env:PRIVATE_KEY = "0xYourPrivateKey"
$env:RPC_URL = "https://eth-sepolia.g.alchemy.com/v2/YourApiKey"

# Optional (for database integration)
$env:DATABASE_URL = "postgresql://user:password@localhost:5432/voting_system"
```

### 2. Deploy Contract with Dynamic Candidates

#### Option A: Deploy with Database Candidates

```python
from backend.deploy_contract import deploy_with_database_candidates

result = deploy_with_database_candidates(
    private_key="0xYourPrivateKey",
    rpc_url="https://eth-sepolia.g.alchemy.com/v2/YourApiKey"
)

print(f"Contract deployed at: {result['contract_address']}")
```

#### Option B: Deploy with Hardcoded Candidates

```python
from backend.deploy_contract import deploy_voting_contract

result = deploy_voting_contract(
    candidate_names=["Alice Johnson", "Bob Smith", "Carol Williams"],
    private_key="0xYourPrivateKey",
    rpc_url="https://eth-sepolia.g.alchemy.com/v2/YourApiKey"
)
```

#### Option C: Add Candidates After Deployment

```python
from backend.blockchain_service import BlockchainService

service = BlockchainService()

# Add a single candidate
result = service.add_candidate("New Candidate Name")

# Or add multiple at once
result = service.add_candidates_batch([
    "Candidate 1",
    "Candidate 2",
    "Candidate 3"
])
```

## Complete Voting Workflow

### Step 1: Fetch Candidates Dynamically

```python
from backend.blockchain_service import BlockchainService
from backend import database

# Option A: From database
candidates = database.list_candidates()
for candidate in candidates:
    print(f"{candidate['candidate_id']}: {candidate['name']}")

# Option B: From blockchain
service = BlockchainService()
candidates = service.get_all_candidates()
for candidate in candidates:
    print(f"{candidate['candidate_id']}: {candidate['name']} - {candidate['vote_count']} votes")
```

### Step 2: Capture Face and Generate Embedding

```python
from backend.face_utils import generate_face_embedding, base64_to_image
from backend.embedding_utils import embedding_to_bytes
import numpy as np
from PIL import Image

# Load image (from file or base64)
image = Image.open("user_face.jpg")
if image.mode != 'RGB':
    image = image.convert('RGB')
image_array = np.array(image)

# Generate embedding using DeepFace (FaceNet)
embedding = generate_face_embedding(image_array)
print(f"Generated embedding: {len(embedding)} dimensions")

# Convert to bytes for blockchain storage
embedding_bytes = embedding_to_bytes(embedding)
print(f"Embedding bytes: {len(embedding_bytes)} bytes")
```

### Step 3: Cast Vote on Blockchain

```python
from backend.blockchain_service import BlockchainService

service = BlockchainService()

# Cast vote
result = service.vote(
    user_id=12345,  # Must be > 0
    candidate_id=0,  # Candidate ID (0-indexed)
    face_embedding=embedding_bytes
)

print(f"Transaction Hash: {result['transaction_hash']}")
print(f"Block Number: {result['block_number']}")
print(f"Gas Used: {result['gas_used']}")
```

### Step 4: Verify Vote

```python
# Get voter information
voter_address = "0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb"
voter_info = service.get_voter(voter_address)

print(f"User ID: {voter_info['user_id']}")
print(f"Candidate ID: {voter_info['candidate_id']}")
print(f"Has Voted: {voter_info['has_voted']}")
print(f"Face Embedding: {len(voter_info['face_embedding']) // 2} bytes (hex)")

# Get candidate vote count
candidate_info = service.get_candidate(0)
print(f"Candidate: {candidate_info['name']}")
print(f"Vote Count: {candidate_info['vote_count']}")
```

## Complete Example Script

See `backend/voting_workflow_example.py` for a complete working example:

```bash
# Using command line
python backend/voting_workflow_example.py \
    --user-id 12345 \
    --candidate-id 0 \
    --face-image path/to/face.jpg \
    --contract-address 0xYourContractAddress \
    --rpc-url https://eth-sepolia.g.alchemy.com/v2/YourApiKey \
    --private-key 0xYourPrivateKey

# Or use environment variables
export CONTRACT_ADDRESS=0xYourContractAddress
export RPC_URL=https://eth-sepolia.g.alchemy.com/v2/YourApiKey
export PRIVATE_KEY=0xYourPrivateKey

python backend/voting_workflow_example.py \
    --user-id 12345 \
    --candidate-id 0 \
    --face-image path/to/face.jpg
```

## Using the Workflow Class

```python
from backend.voting_workflow_example import VotingWorkflow

# Initialize workflow
workflow = VotingWorkflow(
    contract_address="0xYourContractAddress",
    rpc_url="https://eth-sepolia.g.alchemy.com/v2/YourApiKey",
    private_key="0xYourPrivateKey"
)

# Run complete workflow
result = workflow.run_complete_workflow(
    user_id=12345,
    candidate_id=0,
    face_image_source="path/to/face.jpg",  # or base64 string
    voter_address="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb"  # optional
)
```

## Data Flow

### Face Embedding Storage

1. **Generation**: FaceNet generates 128-dimensional float32 embedding
2. **Conversion**: Convert to bytes (128 * 4 = 512 bytes)
3. **Blockchain**: Store as `bytes` in smart contract
4. **Retrieval**: Get from blockchain, convert back to numpy array

```python
# Generation
embedding = generate_face_embedding(image)  # List[float] of 128 floats

# To bytes
embedding_bytes = embedding_to_bytes(embedding)  # 512 bytes

# On blockchain
contract.vote(user_id, candidate_id, embedding_bytes)

# From blockchain
voter_info = contract.getVoter(address)
embedding_hex = voter_info['face_embedding']  # Hex string
embedding_bytes = bytes.fromhex(embedding_hex[2:])  # Remove '0x' prefix
embedding = bytes_to_embedding(embedding_bytes)  # Back to numpy array
```

## Security Features

1. **Double Vote Prevention**:
   - Blockchain: Each address can only vote once (`hasVoted` flag)
   - Face Verification: Face embeddings can be compared to prevent duplicate registrations

2. **On-Chain Data Storage**:
   - Face embeddings stored as immutable bytes on blockchain
   - Vote records are permanent and verifiable
   - User ID, candidate ID, and embedding linked together

3. **Owner Controls**:
   - Only contract owner can add candidates dynamically
   - Prevents unauthorized candidate additions

## Gas Optimization

- Face embeddings stored as `bytes` (packed format)
- Using `calldata` for function parameters (cheaper than `memory`)
- Efficient storage structure with packed booleans

## Troubleshooting

### "No face detected"
- Ensure good lighting
- Face should be clearly visible and facing camera
- Try different detector backends (opencv, mtcnn, retinaface)

### "Already voted"
- Each Ethereum address can only vote once
- Use a different address/account for testing

### "Invalid candidate ID"
- Candidate ID must be less than `candidateCount`
- Fetch candidates first to see available IDs

### "Only owner can add candidates"
- Adding candidates requires the contract owner's private key
- Ensure you're using the deployer's private key

## API Reference

### BlockchainService Methods

- `vote(user_id, candidate_id, face_embedding_bytes)` - Cast vote
- `get_voter(address)` - Get voter information
- `get_candidate(candidate_id)` - Get candidate information
- `get_all_candidates()` - Get all candidates
- `get_candidate_vote_count(candidate_id)` - Get vote count
- `add_candidate(candidate_name)` - Add new candidate (owner only)
- `add_candidates_batch(candidate_names)` - Add multiple candidates (owner only)

### Embedding Utilities

- `embedding_to_bytes(embedding)` - Convert to bytes
- `bytes_to_embedding(embedding_bytes)` - Convert from bytes
- `embedding_to_hex(embedding)` - Convert to hex string
- `hex_to_embedding(hex_string)` - Convert from hex string

## Next Steps

1. Deploy contract to Sepolia testnet
2. Add candidates (either during deployment or dynamically)
3. Test voting workflow with real face images
4. Integrate with FastAPI backend endpoints
5. Build frontend interface for voting


