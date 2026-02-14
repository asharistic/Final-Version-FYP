"""
Register Voters from Database to Blockchain

This module provides functions to register voters from the database
to the blockchain contract after deployment.
"""

import os
import json
from typing import List, Dict, Any, Optional
from web3 import Web3
from eth_account import Account

from backend.blockchain_service import BlockchainService, BlockchainServiceError
from backend.embedding_utils import embedding_to_bytes
from backend import database


def voter_id_to_address(voter_id: str) -> str:
    """
    Generate a deterministic Ethereum address from voter_id.
    
    Uses keccak256 hash of voter_id and takes first 20 bytes as address.
    This ensures the same voter_id always maps to the same address.
    
    Args:
        voter_id: Voter ID string from database
    
    Returns:
        Ethereum address (checksum format)
    """
    # Convert voter_id to bytes and hash using Web3
    voter_id_bytes = voter_id.encode('utf-8')
    hash_bytes = Web3.keccak(voter_id_bytes)
    
    # Take last 20 bytes (address length) - Ethereum addresses use last 20 bytes
    address_bytes = hash_bytes[-20:]
    
    # Convert to address
    address = '0x' + address_bytes.hex()
    
    # Convert to checksum format
    return Web3.to_checksum_address(address)


def voter_id_to_bytes32(voter_id: str) -> bytes:
    """
    Convert voter_id string to bytes32 for blockchain storage.
    
    Args:
        voter_id: Voter ID string
    
    Returns:
        bytes32 representation (padded or truncated to 32 bytes)
    """
    # Convert to bytes
    voter_id_bytes = voter_id.encode('utf-8')
    
    # Pad or truncate to 32 bytes
    if len(voter_id_bytes) < 32:
        # Pad with zeros
        return voter_id_bytes + b'\x00' * (32 - len(voter_id_bytes))
    else:
        # Truncate to 32 bytes
        return voter_id_bytes[:32]


def string_to_uint256(s: str) -> int:
    """
    Convert a string to uint256 by hashing it.
    
    Args:
        s: String to convert
    
    Returns:
        uint256 value (hash of string)
    """
    # Use keccak256 hash and take first 32 bytes as uint256
    s_bytes = s.encode('utf-8')
    hash_bytes = Web3.keccak(s_bytes)
    # Convert to int (big-endian)
    return int.from_bytes(hash_bytes[:32], byteorder='big')


def prepare_voter_data(voter: Dict[str, Any]) -> Dict[str, Any]:
    """
    Prepare voter data from database for blockchain registration.
    
    Args:
        voter: Voter dictionary from database with keys:
            - voter_id: str
            - name: str
            - face_embedding: JSONB (list of floats or dict)
    
    Returns:
        Dictionary with prepared data:
            - address: Ethereum address
            - userId: uint256
            - voterIdBytes32: bytes32
            - name: str
            - faceEmbeddingBytes: bytes
    """
    voter_id = voter.get('voter_id', '')
    name = voter.get('name', '')
    face_embedding = voter.get('face_embedding')
    
    if not voter_id:
        raise ValueError("Voter ID is required")
    if not name:
        raise ValueError("Voter name is required")
    if not face_embedding:
        raise ValueError("Face embedding is required")
    
    # Generate deterministic address from voter_id
    address = voter_id_to_address(voter_id)
    
    # Convert voter_id to uint256 (using hash)
    user_id = string_to_uint256(voter_id)
    
    # Convert voter_id to bytes32
    voter_id_bytes32 = voter_id_to_bytes32(voter_id)
    
    # Convert face embedding to bytes
    # Handle different formats (list, dict, string)
    if isinstance(face_embedding, dict):
        # If stored as JSON object, extract the array
        embedding_list = face_embedding.get('embedding', list(face_embedding.values())[0] if face_embedding else None)
    elif isinstance(face_embedding, str):
        # If stored as JSON string, parse it
        embedding_list = json.loads(face_embedding)
    else:
        # Assume it's already a list
        embedding_list = face_embedding
    
    if not embedding_list:
        raise ValueError("Face embedding is empty")
    
    # Convert to bytes
    face_embedding_bytes = embedding_to_bytes(embedding_list)
    
    return {
        'address': address,
        'userId': user_id,
        'voterIdBytes32': voter_id_bytes32,
        'name': name,
        'faceEmbeddingBytes': face_embedding_bytes,
        'voter_id': voter_id  # Keep original for reference
    }


def register_voter_from_database(
    service: BlockchainService,
    voter: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Register a single voter from database to blockchain.
    
    Args:
        service: BlockchainService instance
        voter: Voter dictionary from database
    
    Returns:
        Transaction result dictionary
    """
    # Prepare voter data
    voter_data = prepare_voter_data(voter)
    
    # Register on blockchain
    # Note: We need to add this method to BlockchainService
    # For now, we'll use the contract directly
    try:
        nonce = service.w3.eth.get_transaction_count(service.sender_address)
        
        # Estimate gas
        estimated_gas = service.contract.functions.registerVoter(
            voter_data['address'],
            voter_data['userId'],
            voter_data['voterIdBytes32'],
            voter_data['name'],
            voter_data['faceEmbeddingBytes']
        ).estimate_gas({'from': service.sender_address})
        
        gas_limit = int(estimated_gas * 1.2)
        
        # Build transaction
        transaction = service.contract.functions.registerVoter(
            voter_data['address'],
            voter_data['userId'],
            voter_data['voterIdBytes32'],
            voter_data['name'],
            voter_data['faceEmbeddingBytes']
        ).build_transaction({
            'from': service.sender_address,
            'nonce': nonce,
            'gas': gas_limit,
            'gasPrice': service._estimate_gas_price(),
            'chainId': service.w3.eth.chain_id
        })
        
        # Sign and send
        signed_txn = service.w3.eth.account.sign_transaction(transaction, service.private_key)
        # Handle both rawTransaction (older web3) and raw_transaction (newer web3)
        raw_tx = getattr(signed_txn, 'raw_transaction', None) or getattr(signed_txn, 'rawTransaction', None)
        if raw_tx is None:
            raise BlockchainServiceError("Could not get raw transaction from signed transaction")
        tx_hash = service.w3.eth.send_raw_transaction(raw_tx)
        
        # Wait for receipt
        receipt = service.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=300)
        
        if receipt.status != 1:
            raise BlockchainServiceError(f"Transaction failed with status: {receipt.status}")
        
        return {
            'transaction_hash': tx_hash.hex(),
            'block_number': receipt.blockNumber,
            'gas_used': receipt.gasUsed,
            'voter_id': voter_data['voter_id'],
            'address': voter_data['address']
        }
    
    except Exception as e:
        raise BlockchainServiceError(f"Failed to register voter {voter.get('voter_id')}: {str(e)}")


def register_all_voters_from_database(
    contract_address: Optional[str] = None,
    rpc_url: Optional[str] = None,
    private_key: Optional[str] = None,
    batch_size: int = 10
) -> Dict[str, Any]:
    """
    Register all voters from database to blockchain.
    
    Args:
        contract_address: Contract address (uses env var if not provided)
        rpc_url: RPC URL (uses env var if not provided)
        private_key: Private key (uses env var if not provided)
        batch_size: Number of voters to register per batch
    
    Returns:
        Dictionary with registration results
    """
    # Set environment variables if provided
    if contract_address:
        os.environ["CONTRACT_ADDRESS"] = contract_address
    if rpc_url:
        os.environ["RPC_URL"] = rpc_url
    if private_key:
        os.environ["PRIVATE_KEY"] = private_key
    
    # Set default ABI path if not set
    if not os.getenv("CONTRACT_ABI_PATH"):
        from pathlib import Path
        abi_path = Path(__file__).parent.parent / "contracts" / "VotingWithFace.abi.json"
        os.environ["CONTRACT_ABI_PATH"] = str(abi_path)
    
    # Initialize service
    service = BlockchainService()
    
    # Fetch voters from database
    print("[*] Fetching voters from database...")
    voters = database.list_voters_with_faces()
    
    if not voters:
        print("[!] No voters with face embeddings found in database")
        return {
            'total_voters': 0,
            'registered': 0,
            'failed': 0,
            'results': []
        }
    
    print(f"[✓] Found {len(voters)} voters with face embeddings")
    
    # Register voters
    registered = 0
    failed = 0
    results = []
    
    for i, voter in enumerate(voters):
        try:
            print(f"\n[{i+1}/{len(voters)}] Registering voter: {voter.get('voter_id')} - {voter.get('name')}")
            result = register_voter_from_database(service, voter)
            registered += 1
            results.append({
                'voter_id': voter.get('voter_id'),
                'status': 'success',
                **result
            })
            print(f"[✓] Registered successfully: {result['address']}")
        
        except Exception as e:
            failed += 1
            results.append({
                'voter_id': voter.get('voter_id'),
                'status': 'failed',
                'error': str(e)
            })
            print(f"[✗] Failed: {str(e)}")
    
    return {
        'total_voters': len(voters),
        'registered': registered,
        'failed': failed,
        'results': results
    }

