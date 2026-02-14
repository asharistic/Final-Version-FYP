# Smart Contract Setup Guide

This guide explains how to configure and use the VotingWithFace smart contract integration with the FastAPI backend.

## Prerequisites

1. **Deployed Smart Contract**: The VotingWithFace.sol contract must be deployed to Ethereum (mainnet or testnet)
2. **Contract Address**: The address where the contract was deployed
3. **Contract ABI**: The Application Binary Interface (ABI) of the deployed contract
4. **Private Key** (optional): Required only for write operations (voting). Keep this secure!

## Configuration Methods

### Method 1: Environment Variables (Recommended)

Set the following environment variables before starting the FastAPI server:

```bash
# Required
export CONTRACT_ADDRESS="0xYourContractAddressHere"
export CONTRACT_ABI_PATH="contracts/VotingWithFace.abi.json"

# Optional (defaults provided)
export RPC_URL="https://eth-mainnet.g.alchemy.com/v2/NhRUp1GHwvckeUzedD6I3"
export PRIVATE_KEY="0xYourPrivateKeyHere"  # Only needed for voting endpoints
```

### Method 2: ABI File Location

After deploying the contract, the ABI is automatically saved to:
```
contracts/VotingWithFace.abi.json
```

If you have the ABI from another source, save it to this location or update `CONTRACT_ABI_PATH`.

## Deployment and ABI Extraction

### Option A: Use the Deployment Script

The deployment script automatically saves the ABI:

```bash
python backend/deploy_contract.py
```

The ABI will be saved to `contracts/VotingWithFace.abi.json`.

### Option B: Extract ABI from Deployment Result

If you deployed manually, extract the ABI from the deployment result:

```python
from backend.deploy_contract import deploy_voting_contract
import json

result = deploy_voting_contract(
    candidate_names=["Alice", "Bob", "Carol"],
    private_key="0xYourPrivateKey",
    rpc_url="https://eth-mainnet.g.alchemy.com/v2/NhRUp1GHwvckeUzedD6I3"
)

# Save ABI to file
with open("contracts/VotingWithFace.abi.json", "w") as f:
    json.dump(result["abi"], f, indent=2)
```

## API Endpoints

Once configured, the following endpoints are available:

### 1. POST /api/contract/vote

Cast a vote on the blockchain.

**Request Body:**
```json
{
  "candidate_id": 0,
  "user_id": 12345,
  "face_embedding": "0x1234abcd...",
  "encoding": "hex"
}
```

**Response:**
```json
{
  "success": true,
  "transaction_hash": "0x...",
  "block_number": 12345,
  "gas_used": 150000,
  "message": "Vote cast successfully on blockchain",
  "contract_address": "0x..."
}
```

### 2. GET /api/contract/voter/{address}

Get voter information from the contract.

**Example:** `GET /api/contract/voter/0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb`

**Response:**
```json
{
  "user_id": 12345,
  "candidate_id": 0,
  "face_embedding": "0x1234abcd...",
  "has_voted": true,
  "voter_address": "0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb"
}
```

### 3. GET /api/contract/candidate/{candidate_id}

Get candidate information from the contract.

**Example:** `GET /api/contract/candidate/0`

**Response:**
```json
{
  "candidate_id": 0,
  "name": "Alice Johnson",
  "vote_count": 42
}
```

### 4. GET /api/contract/info

Get contract configuration and connection status.

**Response:**
```json
{
  "contract_address": "0x...",
  "chain_id": 1,
  "latest_block_number": 12345,
  "network_connected": true
}
```

## Face Embedding Format

The face embedding can be provided in two formats:

1. **Hex String** (default):
   - Format: `"0x1234abcd..."` or `"1234abcd..."`
   - Set `"encoding": "hex"` in the request

2. **Base64 String**:
   - Format: Standard base64 encoded string
   - Set `"encoding": "base64"` in the request

## Security Notes

1. **Private Key Security**:
   - Never commit private keys to version control
   - Use environment variables or secure secret management
   - Consider using a dedicated account with limited funds for operations

2. **Network Selection**:
   - For testing, use a testnet (Sepolia, Goerli, etc.)
   - Mainnet transactions cost real ETH and are permanent
   - Update RPC_URL accordingly

3. **Gas Costs**:
   - Voting transactions require ETH for gas fees
   - Monitor gas prices and account balance
   - The script estimates gas automatically

## Troubleshooting

### Contract Not Initialized

If you see "Smart contract not configured" errors:

1. Check that `CONTRACT_ADDRESS` is set correctly
2. Verify `CONTRACT_ABI_PATH` points to a valid ABI file
3. Check the startup logs for configuration status

### Transaction Failures

Common issues:

1. **Insufficient Balance**: Ensure the account has enough ETH for gas
2. **Already Voted**: Each address can only vote once
3. **Invalid Candidate ID**: Ensure the candidate ID exists
4. **Network Issues**: Verify RPC_URL is correct and accessible

### Connection Issues

1. Verify RPC URL is accessible
2. Check network connectivity
3. Verify contract address is correct for the network (mainnet vs testnet)

## Example Usage in Python

```python
from backend.contract import initialize_contract, get_contract_instance, string_to_bytes
import json

# Initialize contract
with open("contracts/VotingWithFace.abi.json", "r") as f:
    abi = json.load(f)

initialize_contract(
    contract_address="0xYourContractAddress",
    contract_abi=abi,
    rpc_url="https://eth-mainnet.g.alchemy.com/v2/...",
    private_key="0xYourPrivateKey"
)

# Use contract
contract = get_contract_instance()

# Cast a vote
face_embedding_bytes = string_to_bytes("0x1234abcd...", encoding="hex")
result = contract.vote(
    user_id=12345,
    candidate_id=0,
    face_embedding_bytes=face_embedding_bytes
)
print(f"Transaction: {result['transaction_hash']}")

# Get voter info
voter_info = contract.get_voter("0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb")
print(f"Has voted: {voter_info['has_voted']}")

# Get candidate info
candidate_info = contract.get_candidate(0)
print(f"Vote count: {candidate_info['vote_count']}")
```

