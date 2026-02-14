"""
Smart Contract Interaction Module

This module provides functions to interact with the deployed VotingWithFace
smart contract on Ethereum using Web3.py.

The module is designed to be reusable and can be imported in other scripts
or used within the FastAPI backend.
"""

import os
import json
from typing import Dict, Any, Optional, Tuple, List
from web3 import Web3
from web3.exceptions import ContractLogicError, TransactionNotFound
from eth_account import Account


class ContractInteractionError(Exception):
    """Custom exception for contract interaction errors"""
    pass


class VotingContract:
    """
    Wrapper class for interacting with the VotingWithFace smart contract.
    """
    
    def __init__(
        self,
        contract_address: str,
        contract_abi: list,
        rpc_url: str,
        private_key: Optional[str] = None
    ):
        """
        Initialize the contract interaction handler.
        
        Args:
            contract_address: Deployed contract address (with 0x prefix)
            contract_abi: Contract ABI (list of dictionaries)
            rpc_url: Ethereum RPC endpoint URL
            private_key: Private key for signing transactions (optional, for read-only operations)
        
        Raises:
            ContractInteractionError: If connection fails or contract address is invalid
        """
        if not contract_address or not contract_address.startswith('0x'):
            raise ContractInteractionError("Invalid contract address format")
        
        if not contract_abi:
            raise ContractInteractionError("Contract ABI is required")
        
        try:
            self.w3 = Web3(Web3.HTTPProvider(rpc_url))
            if not self.w3.is_connected():
                raise ContractInteractionError("Failed to connect to Ethereum network")
        except Exception as e:
            raise ContractInteractionError(f"Network connection failed: {str(e)}")
        
        try:
            # Convert address to checksum format
            self.contract_address = Web3.to_checksum_address(contract_address)
            self.contract_abi = contract_abi
            self.contract = self.w3.eth.contract(address=self.contract_address, abi=contract_abi)
            self.private_key = private_key
            
            if private_key:
                self.account = Account.from_key(private_key)
                self.sender_address = self.account.address
                print(f"[Contract] Initialized with sender address: {self.sender_address}")
            else:
                self.account = None
                self.sender_address = None
                print("[Contract] Initialized in read-only mode (no private key provided)")
        
        except Exception as e:
            raise ContractInteractionError(f"Contract initialization failed: {str(e)}")
    
    def _estimate_gas_price(self) -> int:
        """
        Estimate reasonable gas price for transactions.
        
        Returns:
            Gas price in Wei
        """
        try:
            current_gas_price = self.w3.eth.gas_price
            # Add 10% buffer for faster confirmation
            return int(current_gas_price * 1.1)
        except Exception as e:
            print(f"[Contract] Warning: Could not fetch gas price: {str(e)}")
            # Default to 20 Gwei if estimation fails
            return Web3.to_wei(20, 'gwei')
    
    def vote(
        self,
        user_id: int,
        candidate_id: int,
        face_embedding_bytes: bytes,
        gas_limit: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Cast a vote by calling the contract's vote() function.
        
        Args:
            user_id: Unique user identifier (uint256)
            candidate_id: ID of the candidate to vote for (uint256)
            face_embedding_bytes: Face embedding as bytes
            gas_limit: Optional gas limit (will estimate if not provided)
        
        Returns:
            Dictionary containing:
                - transaction_hash: Transaction hash
                - block_number: Block number
                - gas_used: Gas consumed
                - status: Transaction status
        
        Raises:
            ContractInteractionError: If voting fails
        """
        if not self.private_key:
            raise ContractInteractionError("Private key required for vote transaction")
        
        if not face_embedding_bytes or len(face_embedding_bytes) == 0:
            raise ContractInteractionError("Face embedding cannot be empty")
        
        if user_id <= 0:
            raise ContractInteractionError("User ID must be greater than 0")
        
        if candidate_id < 0:
            raise ContractInteractionError("Candidate ID must be non-negative")
        
        try:
            print(f"[Contract] Preparing vote transaction: user_id={user_id}, candidate_id={candidate_id}")
            
            # Get nonce
            nonce = self.w3.eth.get_transaction_count(self.sender_address)
            
            # Build transaction
            try:
                # Estimate gas
                if gas_limit is None:
                    estimate_gas = self.contract.functions.vote(
                        user_id,
                        candidate_id,
                        face_embedding_bytes
                    ).estimate_gas({'from': self.sender_address})
                    gas_limit = int(estimate_gas * 1.2)  # Add 20% buffer
                    print(f"[Contract] Estimated gas: {estimate_gas:,} (using {gas_limit:,} with buffer)")
                
                # Build transaction
                transaction = self.contract.functions.vote(
                    user_id,
                    candidate_id,
                    face_embedding_bytes
                ).build_transaction({
                    'from': self.sender_address,
                    'nonce': nonce,
                    'gas': gas_limit,
                    'gasPrice': self._estimate_gas_price(),
                    'chainId': self.w3.eth.chain_id
                })
            
            except ContractLogicError as e:
                error_msg = str(e)
                # Parse common revert reasons
                if "already voted" in error_msg.lower():
                    raise ContractInteractionError("You have already voted. Each address can only vote once.")
                elif "invalid candidate" in error_msg.lower():
                    raise ContractInteractionError(f"Invalid candidate ID: {candidate_id}")
                elif "face embedding" in error_msg.lower():
                    raise ContractInteractionError("Face embedding validation failed")
                else:
                    raise ContractInteractionError(f"Contract error: {error_msg}")
            
            # Sign transaction
            print(f"[Contract] Signing transaction...")
            signed_txn = self.w3.eth.account.sign_transaction(transaction, self.private_key)
            
            # Send transaction
            print(f"[Contract] Sending transaction to network...")
            # Handle both rawTransaction (older web3) and raw_transaction (newer web3)
            raw_tx = getattr(signed_txn, 'raw_transaction', None) or getattr(signed_txn, 'rawTransaction', None)
            if raw_tx is None:
                raise ContractInteractionError("Could not get raw transaction from signed transaction")
            tx_hash = self.w3.eth.send_raw_transaction(raw_tx)
            print(f"[Contract] Transaction sent: {tx_hash.hex()}")
            
            # Wait for receipt
            print(f"[Contract] Waiting for transaction receipt...")
            try:
                receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=300)
            except TransactionNotFound:
                raise ContractInteractionError(f"Transaction not found: {tx_hash.hex()}")
            
            # Check transaction status
            if receipt.status != 1:
                raise ContractInteractionError(f"Transaction failed with status: {receipt.status}")
            
            print(f"[Contract] Transaction confirmed in block {receipt.blockNumber}")
            
            return {
                'transaction_hash': tx_hash.hex(),
                'block_number': receipt.blockNumber,
                'gas_used': receipt.gasUsed,
                'status': 'success',
                'contract_address': self.contract_address
            }
        
        except ContractInteractionError:
            raise
        except (ValueError, TypeError) as e:
            raise ContractInteractionError(f"Transaction validation failed: {str(e)}")
        except Exception as e:
            raise ContractInteractionError(f"Vote transaction failed: {str(e)}")
    
    def get_voter(self, voter_address: str) -> Dict[str, Any]:
        """
        Get voter information from the contract.
        
        Args:
            voter_address: Ethereum address of the voter (with 0x prefix)
        
        Returns:
            Dictionary containing:
                - user_id: User ID
                - candidate_id: Candidate ID voted for
                - face_embedding: Face embedding as hex string
                - has_voted: Whether the voter has voted
        
        Raises:
            ContractInteractionError: If retrieval fails
        """
        try:
            # Convert to checksum address
            voter_address = Web3.to_checksum_address(voter_address)
            
            print(f"[Contract] Fetching voter info for address: {voter_address}")
            result = self.contract.functions.getVoter(voter_address).call()
            
            # Unpack result tuple: (userId, candidateId, faceEmbedding, hasVoted)
            user_id, candidate_id, face_embedding_bytes, has_voted = result
            
            return {
                'user_id': user_id,
                'candidate_id': candidate_id,
                'face_embedding': face_embedding_bytes.hex() if face_embedding_bytes else None,
                'has_voted': has_voted,
                'voter_address': voter_address
            }
        
        except Exception as e:
            raise ContractInteractionError(f"Failed to get voter info: {str(e)}")
    
    def get_candidate(self, candidate_id: int) -> Dict[str, Any]:
        """
        Get candidate information from the contract.
        
        Args:
            candidate_id: ID of the candidate (uint256)
        
        Returns:
            Dictionary containing:
                - name: Candidate name
                - vote_count: Number of votes received
                - candidate_id: Candidate ID
        
        Raises:
            ContractInteractionError: If retrieval fails
        """
        try:
            print(f"[Contract] Fetching candidate info for ID: {candidate_id}")
            result = self.contract.functions.getCandidate(candidate_id).call()
            
            # Unpack result tuple: (name, voteCount)
            name, vote_count = result
            
            return {
                'candidate_id': candidate_id,
                'name': name,
                'vote_count': vote_count
            }
        
        except ContractLogicError as e:
            if "invalid candidate" in str(e).lower() or "does not exist" in str(e).lower():
                raise ContractInteractionError(f"Candidate with ID {candidate_id} does not exist")
            raise ContractInteractionError(f"Contract error: {str(e)}")
        except Exception as e:
            raise ContractInteractionError(f"Failed to get candidate info: {str(e)}")
    
    def get_all_candidates(self) -> List[Dict[str, Any]]:
        """
        Get all candidates from the contract.
        
        Returns:
            List of candidate dictionaries, each containing:
                - candidate_id: Candidate ID
                - name: Candidate name
                - vote_count: Number of votes received
        
        Raises:
            ContractInteractionError: If retrieval fails
        """
        try:
            print(f"[Contract] Fetching all candidates...")
            
            # Get candidate count
            candidate_count = self.contract.functions.getCandidateCount().call()
            
            # Get all candidate IDs
            candidate_ids = self.contract.functions.getAllCandidateIds().call()
            
            candidates = []
            for candidate_id in candidate_ids:
                candidate_info = self.get_candidate(candidate_id)
                candidates.append(candidate_info)
            
            print(f"[Contract] Retrieved {len(candidates)} candidates")
            return candidates
        
        except Exception as e:
            raise ContractInteractionError(f"Failed to get all candidates: {str(e)}")
    
    def get_candidate_vote_count(self, candidate_id: int) -> int:
        """
        Get vote count for a specific candidate.
        
        Args:
            candidate_id: ID of the candidate (uint256)
        
        Returns:
            int: Number of votes for the candidate
        
        Raises:
            ContractInteractionError: If retrieval fails
        """
        try:
            print(f"[Contract] Fetching vote count for candidate ID: {candidate_id}")
            vote_count = self.contract.functions.getCandidateVoteCount(candidate_id).call()
            return vote_count
        except ContractLogicError as e:
            if "invalid candidate" in str(e).lower():
                raise ContractInteractionError(f"Candidate with ID {candidate_id} does not exist")
            raise ContractInteractionError(f"Contract error: {str(e)}")
        except Exception as e:
            raise ContractInteractionError(f"Failed to get candidate vote count: {str(e)}")
    
    def get_contract_info(self) -> Dict[str, Any]:
        """
        Get general contract information.
        
        Returns:
            Dictionary containing contract address, chain ID, and network info
        """
        try:
            chain_id = self.w3.eth.chain_id
            latest_block = self.w3.eth.get_block('latest')
            
            return {
                'contract_address': self.contract_address,
                'chain_id': chain_id,
                'latest_block_number': latest_block.number,
                'network_connected': True
            }
        except Exception as e:
            return {
                'contract_address': self.contract_address,
                'network_connected': False,
                'error': str(e)
            }


def hex_string_to_bytes(hex_string: str) -> bytes:
    """
    Convert a hex string to bytes.
    
    Args:
        hex_string: Hex string (with or without 0x prefix)
    
    Returns:
        bytes representation
    
    Raises:
        ValueError: If hex string is invalid
    """
    hex_string = hex_string.strip()
    
    # Remove 0x prefix if present
    if hex_string.startswith('0x') or hex_string.startswith('0X'):
        hex_string = hex_string[2:]
    
    # Validate hex string
    try:
        return bytes.fromhex(hex_string)
    except ValueError as e:
        raise ValueError(f"Invalid hex string: {str(e)}")


def base64_string_to_bytes(base64_string: str) -> bytes:
    """
    Convert a base64 string to bytes.
    
    Args:
        base64_string: Base64 encoded string
    
    Returns:
        bytes representation
    
    Raises:
        ValueError: If base64 string is invalid
    """
    import base64
    
    try:
        # Remove data URL prefix if present (e.g., "data:application/octet-stream;base64,")
        if ',' in base64_string:
            base64_string = base64_string.split(',')[-1]
        
        return base64.b64decode(base64_string)
    except Exception as e:
        raise ValueError(f"Invalid base64 string: {str(e)}")


def string_to_bytes(embedding_string: str, encoding: str = 'hex') -> bytes:
    """
    Convert a string representation of face embedding to bytes.
    Supports both hex and base64 encodings.
    
    Args:
        embedding_string: String representation (hex or base64)
        encoding: 'hex' or 'base64' (default: 'hex')
    
    Returns:
        bytes representation
    
    Raises:
        ValueError: If conversion fails
    """
    if encoding.lower() == 'hex':
        return hex_string_to_bytes(embedding_string)
    elif encoding.lower() == 'base64':
        return base64_string_to_bytes(embedding_string)
    else:
        raise ValueError(f"Unsupported encoding: {encoding}. Use 'hex' or 'base64'")


# Global contract instance (can be initialized by FastAPI startup)
_contract_instance: Optional[VotingContract] = None


def initialize_contract(
    contract_address: str,
    contract_abi: list,
    rpc_url: str,
    private_key: Optional[str] = None
) -> VotingContract:
    """
    Initialize the global contract instance.
    
    Args:
        contract_address: Deployed contract address
        contract_abi: Contract ABI
        rpc_url: Ethereum RPC URL
        private_key: Private key for transactions (optional)
    
    Returns:
        VotingContract instance
    """
    global _contract_instance
    _contract_instance = VotingContract(
        contract_address=contract_address,
        contract_abi=contract_abi,
        rpc_url=rpc_url,
        private_key=private_key
    )
    return _contract_instance


def get_contract_instance() -> VotingContract:
    """
    Get the global contract instance.
    
    Returns:
        VotingContract instance
    
    Raises:
        ContractInteractionError: If contract not initialized
    """
    if _contract_instance is None:
        raise ContractInteractionError(
            "Contract not initialized. Call initialize_contract() first."
        )
    return _contract_instance

