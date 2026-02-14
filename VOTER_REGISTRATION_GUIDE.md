# Voter Registration on Blockchain - Complete Guide

## Overview

The voting system now supports storing voter data from the database (`voters` table) directly onto the blockchain during deployment. This includes:
- **voter_id**: Unique voter identifier from database
- **name**: Voter's name
- **face_embedding**: Face embedding as bytes (512 bytes for FaceNet)

## How It Works

### 1. Smart Contract Updates

The `VotingWithFace.sol` contract has been enhanced with:

**New Voter Structure:**
```solidity
struct Voter {
    uint256 userId;           // User ID (hash of voter_id)
    bytes32 voterIdString;    // Voter ID from database (as bytes32)
    string name;              // Voter name
    uint256 candidateId;      // Candidate voted for
    bytes faceEmbedding;      // Face embedding
    bool hasVoted;            // Voting status
}
```

**New Functions:**
- `registerVoter()` - Register a single voter (owner only)
- `registerVotersBatch()` - Register multiple voters at once (owner only)
- `getVoterAddressByVoterId()` - Look up voter address by voter_id

**New Mapping:**
- `mapping(bytes32 => address) public voterIdToAddress` - Maps voter_id to Ethereum address

### 2. Address Generation

Voters from the database don't have Ethereum addresses, so the system generates **deterministic addresses** from their `voter_id`:

```python
# Uses keccak256 hash of voter_id
address = keccak256(voter_id.encode('utf-8'))[-20:]  # Last 20 bytes
```

This ensures:
- Same `voter_id` always maps to the same address
- No need to store addresses in database
- Addresses are predictable and verifiable

### 3. Deployment Process

When you run `python backend/deploy_contract.py`, it will:

1. **Deploy contract** with candidates from database
2. **Automatically register voters** from database (if voters exist)
3. **Store all voter data** on blockchain:
   - voter_id (as bytes32)
   - name (as string)
   - face_embedding (as bytes)
   - userId (hash of voter_id as uint256)

## Usage

### Automatic Registration During Deployment

```bash
# Set environment variables
export CONTRACT_ADDRESS=0xYourContractAddress  # Will be set after deployment
export RPC_URL=https://eth-sepolia.g.alchemy.com/v2/YourApiKey
export PRIVATE_KEY=0xYourPrivateKey

# Deploy (automatically registers voters)
python backend/deploy_contract.py
```

The deployment script will:
1. Fetch candidates from `candidates` table
2. Deploy contract with those candidates
3. Fetch voters from `voters` table (with face embeddings)
4. Register all voters to blockchain
5. Show summary of registered voters

### Manual Registration After Deployment

If you want to register voters separately:

```python
from backend import register_voters

# Register all voters from database
results = register_voters.register_all_voters_from_database(
    contract_address="0xYourContractAddress",
    rpc_url="https://eth-sepolia.g.alchemy.com/v2/YourApiKey",
    private_key="0xYourPrivateKey"
)

print(f"Registered: {results['registered']}")
print(f"Failed: {results['failed']}")
```

### Register Single Voter

```python
from backend import register_voters, database
from backend.blockchain_service import BlockchainService

# Get voter from database
voter = database.get_voter_by_voter_id("VOTER123")

# Initialize service
service = BlockchainService()

# Register voter
result = register_voters.register_voter_from_database(service, voter)
print(f"Registered at address: {result['address']}")
```

## Data Conversion

### Voter ID to Address

```python
from backend.register_voters import voter_id_to_address

address = voter_id_to_address("VOTER123")
# Returns: 0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb (example)
```

### Voter ID to bytes32

```python
from backend.register_voters import voter_id_to_bytes32

voter_id_bytes = voter_id_to_bytes32("VOTER123")
# Returns: 32-byte representation
```

### Face Embedding to Bytes

```python
from backend.embedding_utils import embedding_to_bytes

# Face embedding from database (list of floats)
embedding = [0.1, 0.2, 0.3, ...]  # 128 floats

# Convert to bytes
embedding_bytes = embedding_to_bytes(embedding)
# Returns: 512 bytes (128 * 4 bytes per float32)
```

## Retrieving Voter Data from Blockchain

### Get Voter by Address

```python
from backend.blockchain_service import BlockchainService

service = BlockchainService()

# Get voter address from voter_id
from backend.register_voters import voter_id_to_address
address = voter_id_to_address("VOTER123")

# Get voter info
voter_info = service.get_voter(address)

print(f"Voter ID: {voter_info['voter_id_string']}")
print(f"Name: {voter_info['name']}")
print(f"User ID: {voter_info['user_id']}")
print(f"Has Voted: {voter_info['has_voted']}")
print(f"Face Embedding: {len(voter_info['face_embedding']) // 2} bytes")
```

### Get Voter Address by Voter ID

```python
from backend.blockchain_service import BlockchainService
from backend.register_voters import voter_id_to_bytes32

service = BlockchainService()

# Convert voter_id to bytes32
voter_id_bytes = voter_id_to_bytes32("VOTER123")

# Get address from contract
address = service.contract.functions.getVoterAddressByVoterId(voter_id_bytes).call()

# Then get full voter info
voter_info = service.get_voter(address)
```

## Database Requirements

### Voters Table Structure

```sql
CREATE TABLE voters (
    id SERIAL PRIMARY KEY,
    voter_id VARCHAR(255) UNIQUE NOT NULL,  -- Required
    name VARCHAR(255) NOT NULL,             -- Required
    face_embedding JSONB,                   -- Required (list of floats)
    has_voted BOOLEAN DEFAULT FALSE,
    registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Required Fields for Registration

- `voter_id`: Unique identifier (string)
- `name`: Voter's name (string)
- `face_embedding`: Face embedding as JSON array (list of 128 floats for FaceNet)

### Example Voter Data

```json
{
    "voter_id": "VOTER001",
    "name": "John Doe",
    "face_embedding": [0.123, -0.456, 0.789, ...]  // 128 floats
}
```

## Gas Costs

- **Single voter registration**: ~150,000 - 200,000 gas
- **Batch registration (10 voters)**: ~1,500,000 - 2,000,000 gas
- **Face embedding storage**: ~512 bytes per voter (stored as bytes)

## Security Notes

1. **Owner Only**: Only contract owner can register voters
2. **Deterministic Addresses**: Same voter_id always generates same address
3. **No Duplicates**: Voter ID can only be registered once
4. **Immutable Data**: Once registered, voter data is stored permanently on blockchain

## Troubleshooting

### "Voter ID already registered"
- The voter_id has already been registered
- Check if voter was registered in a previous deployment

### "Face embedding required"
- Voter in database doesn't have a face_embedding
- Only voters with face embeddings are registered
- Use `list_voters_with_faces()` to see eligible voters

### "Invalid address"
- Address generation failed
- Check that voter_id is not empty

### "Transaction failed"
- Check gas price and account balance
- Ensure contract owner private key is correct
- Verify RPC connection

## Example Workflow

```python
# 1. Deploy contract with candidates
from backend.deploy_contract import deploy_with_database_candidates

result = deploy_with_database_candidates(
    private_key="0xYourPrivateKey",
    rpc_url="https://eth-sepolia.g.alchemy.com/v2/YourApiKey"
)

# 2. Register voters (automatic in deployment script, or manual)
from backend import register_voters

voter_results = register_voters.register_all_voters_from_database(
    contract_address=result['contract_address'],
    rpc_url="https://eth-sepolia.g.alchemy.com/v2/YourApiKey",
    private_key="0xYourPrivateKey"
)

# 3. Verify registration
from backend.blockchain_service import BlockchainService
from backend.register_voters import voter_id_to_address

service = BlockchainService()
address = voter_id_to_address("VOTER001")
voter_info = service.get_voter(address)

print(f"Registered: {voter_info['name']}")
print(f"Address: {address}")
```

## Next Steps

1. **Deploy contract**: Run `python backend/deploy_contract.py`
2. **Verify voters**: Check that all voters are registered
3. **Test voting**: Voters can now vote using their generated addresses
4. **Monitor**: Track voter registrations and votes on blockchain

