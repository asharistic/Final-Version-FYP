"""
Blockchain Service Module for FastAPI

This module provides a clean interface for interacting with the VotingWithFace
smart contract on Ethereum. It handles configuration, connection, and all
contract interactions in a single, easy-to-use module.

Usage:
    from backend.blockchain_service import BlockchainService
    
    # Initialize the service (reads from environment variables)
    service = BlockchainService()
    
    # Use the service methods
    result = service.vote(candidate_id=0, user_id=123, face_embedding=b"...")
    voter_info = service.get_voter("0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb")
    candidate_info = service.get_candidate(0)
"""

import os
import json
from typing import Dict, Any, Optional, List
from pathlib import Path

from web3 import Web3
from web3.exceptions import ContractLogicError, TransactionNotFound
from eth_account import Account


class BlockchainServiceError(Exception):
    """Custom exception for blockchain service errors"""
    pass


class BlockchainService:
    """
    Service class for interacting with the VotingWithFace smart contract.
    
    This class handles:
    - Reading configuration from environment variables
    - Loading and validating the contract ABI
    - Connecting to the Ethereum blockchain
    - Creating contract instances
    - Providing methods for contract interactions
    """
    
    def __init__(self):
        """
        Initialize the BlockchainService.
        
        Reads configuration from environment variables:
        - CONTRACT_ADDRESS: Deployed contract address (required)
        - CONTRACT_ABI_PATH: Path to ABI JSON file (required)
        - RPC_URL: Ethereum RPC endpoint (optional, defaults to Alchemy)
        - PRIVATE_KEY: Private key for signing transactions (optional)
        
        Raises:
            BlockchainServiceError: If configuration is missing or invalid
        """
        # Step 1: Read environment variables
        self.contract_address = os.getenv("CONTRACT_ADDRESS", "")
        self.abi_path = os.getenv("CONTRACT_ABI_PATH", "")
        self.rpc_url = os.getenv(
            "RPC_URL", 
            "https://eth-mainnet.g.alchemy.com/v2/NhRUp1GHwvckeUzedD6I3"
        )
        # Private key: check environment variable first, then use default
        self.private_key = os.getenv("PRIVATE_KEY", "0x3dd2bf36e52dbf10f2db8f2488d5d3676c4ed57b16e6d0427c7d2ccb23319f72")
        
        # Step 2: Validate required configuration
        if not self.contract_address:
            raise BlockchainServiceError(
                "CONTRACT_ADDRESS environment variable is required. "
                "Please set it to your deployed contract address."
            )
        
        if not self.abi_path:
            raise BlockchainServiceError(
                "CONTRACT_ABI_PATH environment variable is required. "
                "Please set it to the path of your contract ABI JSON file."
            )
        
        # Step 3: Load the contract ABI from JSON file
        self.contract_abi = self._load_abi()
        
        # Step 4: Connect to Ethereum blockchain using Web3.py
        self.w3 = self._connect_to_blockchain()
        
        # Step 5: Create contract instance using address and ABI
        self.contract = self._create_contract_instance()
        
        # Step 6: Set up account for signing transactions (if private key provided)
        self.account = None
        self.sender_address = None
        if self.private_key:
            try:
                self.account = Account.from_key(self.private_key)
                self.sender_address = self.account.address
                print(f"[BlockchainService] Initialized with sender: {self.sender_address}")
            except Exception as e:
                raise BlockchainServiceError(f"Invalid private key: {str(e)}")
        else:
            print("[BlockchainService] Initialized in read-only mode (no private key)")
    
    def _load_abi(self) -> list:
        """
        Load the contract ABI from the JSON file.
        
        Returns:
            Contract ABI as a list of dictionaries
        
        Raises:
            BlockchainServiceError: If file not found or invalid JSON
        """
        abi_file = Path(self.abi_path)
        
        # Check if file exists
        if not abi_file.exists():
            raise BlockchainServiceError(
                f"ABI file not found: {self.abi_path}. "
                "Please ensure CONTRACT_ABI_PATH points to a valid file."
            )
        
        # Load and parse JSON
        try:
            with open(abi_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            raise BlockchainServiceError(
                f"Invalid JSON in ABI file: {str(e)}"
            )
        
        # Handle different ABI file formats
        # Some tools save ABI as direct array, others wrap it in an object
        if isinstance(data, list):
            # Direct ABI array
            return data
        elif isinstance(data, dict) and 'abi' in data:
            # ABI wrapped in object with 'abi' key
            return data['abi']
        else:
            raise BlockchainServiceError(
                "Invalid ABI file format. Expected array or object with 'abi' key."
            )
    
    def _connect_to_blockchain(self) -> Web3:
        """
        Connect to the Ethereum blockchain using Web3.py.
        
        Returns:
            Web3 instance connected to the blockchain
        
        Raises:
            BlockchainServiceError: If connection fails
        """
        try:
            # Create Web3 instance with HTTP provider
            w3 = Web3(Web3.HTTPProvider(self.rpc_url))
            
            # Test connection
            if not w3.is_connected():
                raise BlockchainServiceError(
                    f"Failed to connect to Ethereum network at {self.rpc_url}. "
                    "Please check your RPC_URL and network connectivity."
                )
            
            print(f"[BlockchainService] Connected to blockchain (Chain ID: {w3.eth.chain_id})")
            return w3
        
        except Exception as e:
            raise BlockchainServiceError(
                f"Failed to connect to blockchain: {str(e)}"
            )
    
    def _create_contract_instance(self):
        """
        Create a contract instance using the address and ABI.
        
        Returns:
            Contract instance ready for interaction
        
        Raises:
            BlockchainServiceError: If contract address is invalid
        """
        try:
            # Convert address to checksum format (required by Web3.py)
            checksum_address = Web3.to_checksum_address(self.contract_address)
            
            # Create contract instance
            contract = self.w3.eth.contract(address=checksum_address, abi=self.contract_abi)
            
            print(f"[BlockchainService] Contract instance created at {checksum_address}")
            return contract
        
        except ValueError as e:
            raise BlockchainServiceError(
                f"Invalid contract address format: {str(e)}"
            )
        except Exception as e:
            raise BlockchainServiceError(
                f"Failed to create contract instance: {str(e)}"
            )
    
    def _estimate_gas_price(self) -> int:
        """
        Estimate a reasonable gas price for transactions.
        Adds a 10% buffer for faster confirmation.
        
        Returns:
            Gas price in Wei
        """
        try:
            current_gas_price = self.w3.eth.gas_price
            # Add 10% buffer
            return int(current_gas_price * 1.1)
        except Exception:
            # Fallback to 20 Gwei if estimation fails
            return Web3.to_wei(20, 'gwei')
    
    def vote(
        self, 
        candidate_id: int, 
        user_id: int, 
        face_embedding: bytes
    ) -> Dict[str, Any]:
        """
        Cast a vote by calling the contract's vote() function.
        
        Args:
            candidate_id: ID of the candidate to vote for (uint256)
            user_id: Unique user identifier (uint256)
            face_embedding: Face embedding as bytes
        
        Returns:
            Dictionary containing:
                - transaction_hash: Transaction hash
                - block_number: Block number where transaction was mined
                - gas_used: Gas consumed
                - status: Transaction status
        
        Raises:
            BlockchainServiceError: If voting fails or private key not configured
        """
        # Check if private key is configured (required for write operations)
        if not self.private_key or not self.account:
            raise BlockchainServiceError(
                "Private key is required for voting. "
                "Please set the PRIVATE_KEY environment variable."
            )
        
        # Validate inputs
        if not face_embedding or len(face_embedding) == 0:
            raise BlockchainServiceError("Face embedding cannot be empty")
        
        if user_id <= 0:
            raise BlockchainServiceError("User ID must be greater than 0")
        
        if candidate_id < 0:
            raise BlockchainServiceError("Candidate ID must be non-negative")
        
        try:
            print(f"[BlockchainService] Preparing vote: user_id={user_id}, candidate_id={candidate_id}")
            
            # Get current nonce for the account
            nonce = self.w3.eth.get_transaction_count(self.sender_address)
            
            # Estimate gas for the transaction
            try:
                estimated_gas = self.contract.functions.vote(
                    user_id,
                    candidate_id,
                    face_embedding
                ).estimate_gas({'from': self.sender_address})
                
                # Add 20% buffer for safety
                gas_limit = int(estimated_gas * 1.2)
                print(f"[BlockchainService] Estimated gas: {estimated_gas:,} (using {gas_limit:,} with buffer)")
            
            except ContractLogicError as e:
                # Parse common revert reasons
                error_msg = str(e).lower()
                if "already voted" in error_msg:
                    raise BlockchainServiceError(
                        "You have already voted. Each address can only vote once."
                    )
                elif "invalid candidate" in error_msg:
                    raise BlockchainServiceError(f"Invalid candidate ID: {candidate_id}")
                else:
                    raise BlockchainServiceError(f"Contract error: {str(e)}")
            
            # Build the transaction
            transaction = self.contract.functions.vote(
                user_id,
                candidate_id,
                face_embedding
            ).build_transaction({
                'from': self.sender_address,
                'nonce': nonce,
                'gas': gas_limit,
                'gasPrice': self._estimate_gas_price(),
                'chainId': self.w3.eth.chain_id
            })
            
            # Sign the transaction
            print("[BlockchainService] Signing transaction...")
            signed_txn = self.w3.eth.account.sign_transaction(transaction, self.private_key)
            
            # Send the transaction
            print("[BlockchainService] Sending transaction to network...")
            # Handle both rawTransaction (older web3) and raw_transaction (newer web3)
            raw_tx = getattr(signed_txn, 'raw_transaction', None) or getattr(signed_txn, 'rawTransaction', None)
            if raw_tx is None:
                raise BlockchainServiceError("Could not get raw transaction from signed transaction")
            tx_hash = self.w3.eth.send_raw_transaction(raw_tx)
            print(f"[BlockchainService] Transaction sent: {tx_hash.hex()}")
            
            # Wait for transaction receipt
            print("[BlockchainService] Waiting for transaction receipt...")
            try:
                receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=300)
            except TransactionNotFound:
                raise BlockchainServiceError(f"Transaction not found: {tx_hash.hex()}")
            
            # Check transaction status
            if receipt.status != 1:
                raise BlockchainServiceError(f"Transaction failed with status: {receipt.status}")
            
            print(f"[BlockchainService] Vote transaction confirmed in block {receipt.blockNumber}")
            
            return {
                'transaction_hash': tx_hash.hex(),
                'block_number': receipt.blockNumber,
                'gas_used': receipt.gasUsed,
                'status': 'success',
                'contract_address': self.contract_address
            }
        
        except BlockchainServiceError:
            raise
        except Exception as e:
            raise BlockchainServiceError(f"Failed to cast vote: {str(e)}")
    
    def get_voter(self, address: str) -> Dict[str, Any]:
        """
        Get voter information from the contract.
        
        Args:
            address: Ethereum address of the voter (with or without 0x prefix)
        
        Returns:
            Dictionary containing:
                - user_id: User ID
                - voter_id_string: Voter ID string (from database)
                - name: Voter name
                - candidate_id: Candidate ID voted for
                - face_embedding: Face embedding as hex string
                - has_voted: Whether the voter has voted
                - voter_address: Voter's address (checksum format)
        
        Raises:
            BlockchainServiceError: If retrieval fails
        """
        try:
            # Convert to checksum address
            voter_address = Web3.to_checksum_address(address)
            
            print(f"[BlockchainService] Fetching voter info for: {voter_address}")
            
            # Call the contract's getVoter function (view function, no transaction needed)
            result = self.contract.functions.getVoter(voter_address).call()
            
            # Unpack result tuple: (userId, voterIdString, name, candidateId, faceEmbedding, hasVoted)
            user_id, voter_id_bytes32, name, candidate_id, face_embedding_bytes, has_voted = result
            
            # Convert bytes32 to string (remove null bytes)
            voter_id_string = voter_id_bytes32.decode('utf-8').rstrip('\x00') if voter_id_bytes32 else None
            
            return {
                'user_id': user_id,
                'voter_id_string': voter_id_string,
                'name': name,
                'candidate_id': candidate_id,
                'face_embedding': face_embedding_bytes.hex() if face_embedding_bytes else None,
                'has_voted': has_voted,
                'voter_address': voter_address
            }
        
        except ValueError as e:
            raise BlockchainServiceError(f"Invalid address format: {str(e)}")
        except Exception as e:
            raise BlockchainServiceError(f"Failed to get voter info: {str(e)}")
    
    def get_candidate(self, candidate_id: int) -> Dict[str, Any]:
        """
        Get candidate information from the contract.
        
        Args:
            candidate_id: ID of the candidate (uint256)
        
        Returns:
            Dictionary containing:
                - candidate_id: Candidate ID
                - name: Candidate name
                - vote_count: Number of votes received
        
        Raises:
            BlockchainServiceError: If candidate doesn't exist or retrieval fails
        """
        try:
            if candidate_id < 0:
                raise BlockchainServiceError("Candidate ID must be non-negative")
            
            print(f"[BlockchainService] Fetching candidate info for ID: {candidate_id}")
            
            # Call the contract's getCandidate function (view function)
            result = self.contract.functions.getCandidate(candidate_id).call()
            
            # Unpack result tuple: (name, voteCount)
            name, vote_count = result
            
            return {
                'candidate_id': candidate_id,
                'name': name,
                'vote_count': vote_count
            }
        
        except ContractLogicError as e:
            error_msg = str(e).lower()
            if "invalid candidate" in error_msg or "does not exist" in error_msg:
                raise BlockchainServiceError(f"Candidate with ID {candidate_id} does not exist")
            raise BlockchainServiceError(f"Contract error: {str(e)}")
        except Exception as e:
            raise BlockchainServiceError(f"Failed to get candidate info: {str(e)}")
    
    def get_all_candidates(self) -> List[Dict[str, Any]]:
        """
        Get all candidates from the blockchain contract.
        
        Returns:
            List of candidate dictionaries, each containing:
                - candidate_id: Candidate ID
                - name: Candidate name
                - vote_count: Number of votes received
        
        Raises:
            BlockchainServiceError: If retrieval fails
        """
        try:
            # Get candidate count
            candidate_count = self.contract.functions.getCandidateCount().call()
            
            # Get all candidate IDs
            candidate_ids = self.contract.functions.getAllCandidateIds().call()
            
            candidates = []
            for candidate_id in candidate_ids:
                candidate_info = self.get_candidate(candidate_id)
                candidates.append(candidate_info)
            
            return candidates
        
        except Exception as e:
            raise BlockchainServiceError(f"Failed to get all candidates: {str(e)}")
    
    def add_candidate(self, candidate_name: str, gas_limit: Optional[int] = None) -> Dict[str, Any]:
        """
        Add a new candidate to the contract (owner only).
        
        Args:
            candidate_name: Name of the candidate to add
            gas_limit: Optional gas limit (will estimate if not provided)
        
        Returns:
            Dictionary containing transaction details
        
        Raises:
            BlockchainServiceError: If addition fails or private key not configured
        """
        if not self.private_key or not self.account:
            raise BlockchainServiceError(
                "Private key is required for adding candidates. "
                "Please set the PRIVATE_KEY environment variable."
            )
        
        if not candidate_name or len(candidate_name.strip()) == 0:
            raise BlockchainServiceError("Candidate name cannot be empty")
        
        try:
            print(f"[BlockchainService] Adding candidate: {candidate_name}")
            
            # Get current nonce
            nonce = self.w3.eth.get_transaction_count(self.sender_address)
            
            # Estimate gas
            if gas_limit is None:
                try:
                    estimated_gas = self.contract.functions.addCandidate(
                        candidate_name
                    ).estimate_gas({'from': self.sender_address})
                    gas_limit = int(estimated_gas * 1.2)
                    print(f"[BlockchainService] Estimated gas: {estimated_gas:,}")
                except ContractLogicError as e:
                    error_msg = str(e).lower()
                    if "only owner" in error_msg:
                        raise BlockchainServiceError("Only contract owner can add candidates")
                    raise BlockchainServiceError(f"Contract error: {str(e)}")
            
            # Build transaction
            transaction = self.contract.functions.addCandidate(
                candidate_name
            ).build_transaction({
                'from': self.sender_address,
                'nonce': nonce,
                'gas': gas_limit,
                'gasPrice': self._estimate_gas_price(),
                'chainId': self.w3.eth.chain_id
            })
            
            # Sign and send transaction
            print("[BlockchainService] Signing transaction...")
            signed_txn = self.w3.eth.account.sign_transaction(transaction, self.private_key)
            
            print("[BlockchainService] Sending transaction...")
            # Handle both rawTransaction (older web3) and raw_transaction (newer web3)
            raw_tx = getattr(signed_txn, 'raw_transaction', None) or getattr(signed_txn, 'rawTransaction', None)
            if raw_tx is None:
                raise BlockchainServiceError("Could not get raw transaction from signed transaction")
            tx_hash = self.w3.eth.send_raw_transaction(raw_tx)
            print(f"[BlockchainService] Transaction sent: {tx_hash.hex()}")
            
            # Wait for receipt
            print("[BlockchainService] Waiting for transaction receipt...")
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=300)
            
            if receipt.status != 1:
                raise BlockchainServiceError(f"Transaction failed with status: {receipt.status}")
            
            print(f"[BlockchainService] Candidate added successfully in block {receipt.blockNumber}")
            
            return {
                'transaction_hash': tx_hash.hex(),
                'block_number': receipt.blockNumber,
                'gas_used': receipt.gasUsed,
                'status': 'success',
                'candidate_name': candidate_name
            }
        
        except BlockchainServiceError:
            raise
        except Exception as e:
            raise BlockchainServiceError(f"Failed to add candidate: {str(e)}")
    
    def add_candidates_batch(self, candidate_names: List[str], gas_limit: Optional[int] = None) -> Dict[str, Any]:
        """
        Add multiple candidates at once (owner only).
        
        Args:
            candidate_names: List of candidate names to add
            gas_limit: Optional gas limit (will estimate if not provided)
        
        Returns:
            Dictionary containing transaction details
        
        Raises:
            BlockchainServiceError: If addition fails
        """
        if not self.private_key or not self.account:
            raise BlockchainServiceError(
                "Private key is required for adding candidates. "
                "Please set the PRIVATE_KEY environment variable."
            )
        
        if not candidate_names or len(candidate_names) == 0:
            raise BlockchainServiceError("At least one candidate name is required")
        
        try:
            print(f"[BlockchainService] Adding {len(candidate_names)} candidates...")
            
            # Get current nonce
            nonce = self.w3.eth.get_transaction_count(self.sender_address)
            
            # Estimate gas
            if gas_limit is None:
                try:
                    estimated_gas = self.contract.functions.addCandidates(
                        candidate_names
                    ).estimate_gas({'from': self.sender_address})
                    gas_limit = int(estimated_gas * 1.2)
                    print(f"[BlockchainService] Estimated gas: {estimated_gas:,}")
                except ContractLogicError as e:
                    error_msg = str(e).lower()
                    if "only owner" in error_msg:
                        raise BlockchainServiceError("Only contract owner can add candidates")
                    raise BlockchainServiceError(f"Contract error: {str(e)}")
            
            # Build transaction
            transaction = self.contract.functions.addCandidates(
                candidate_names
            ).build_transaction({
                'from': self.sender_address,
                'nonce': nonce,
                'gas': gas_limit,
                'gasPrice': self._estimate_gas_price(),
                'chainId': self.w3.eth.chain_id
            })
            
            # Sign and send transaction
            print("[BlockchainService] Signing transaction...")
            signed_txn = self.w3.eth.account.sign_transaction(transaction, self.private_key)
            
            print("[BlockchainService] Sending transaction...")
            # Handle both rawTransaction (older web3) and raw_transaction (newer web3)
            raw_tx = getattr(signed_txn, 'raw_transaction', None) or getattr(signed_txn, 'rawTransaction', None)
            if raw_tx is None:
                raise BlockchainServiceError("Could not get raw transaction from signed transaction")
            tx_hash = self.w3.eth.send_raw_transaction(raw_tx)
            print(f"[BlockchainService] Transaction sent: {tx_hash.hex()}")
            
            # Wait for receipt
            print("[BlockchainService] Waiting for transaction receipt...")
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=300)
            
            if receipt.status != 1:
                raise BlockchainServiceError(f"Transaction failed with status: {receipt.status}")
            
            print(f"[BlockchainService] {len(candidate_names)} candidates added successfully in block {receipt.blockNumber}")
            
            return {
                'transaction_hash': tx_hash.hex(),
                'block_number': receipt.blockNumber,
                'gas_used': receipt.gasUsed,
                'status': 'success',
                'candidates_added': len(candidate_names),
                'candidate_names': candidate_names
            }
        
        except BlockchainServiceError:
            raise
        except Exception as e:
            raise BlockchainServiceError(f"Failed to add candidates: {str(e)}")
    
    def get_contract_info(self) -> Dict[str, Any]:
        """
        Get general contract information and connection status.
        
        Returns:
            Dictionary containing contract address, chain ID, and network status
        """
        try:
            chain_id = self.w3.eth.chain_id
            latest_block = self.w3.eth.get_block('latest')
            
            return {
                'contract_address': self.contract_address,
                'chain_id': chain_id,
                'latest_block_number': latest_block.number,
                'network_connected': True,
                'has_private_key': bool(self.private_key)
            }
        except Exception as e:
            return {
                'contract_address': self.contract_address,
                'network_connected': False,
                'error': str(e)
            }


# Global service instance (can be initialized at startup)
_service_instance: Optional[BlockchainService] = None


def get_service() -> BlockchainService:
    """
    Get or create the global BlockchainService instance.
    
    This function creates a singleton instance on first call,
    making it easy to use throughout the FastAPI application.
    
    Returns:
        BlockchainService instance
    
    Raises:
        BlockchainServiceError: If configuration is missing or invalid
    """
    global _service_instance
    
    if _service_instance is None:
        _service_instance = BlockchainService()
    
    return _service_instance


def initialize_service() -> BlockchainService:
    """
    Explicitly initialize the global service instance.
    Useful for initialization during FastAPI startup.
    
    Returns:
        BlockchainService instance
    """
    global _service_instance
    _service_instance = BlockchainService()
    return _service_instance

