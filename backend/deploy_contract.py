"""
Smart Contract Deployment Script for VotingWithFace.sol

This module provides functionality to compile and deploy the VotingWithFace
smart contract to Ethereum using Web3.py and py-solc-x.

Usage:
    As a module:
        from deploy_contract import deploy_voting_contract
        contract_address = deploy_voting_contract(candidate_names, private_key, rpc_url)
    
    As a script:
        python deploy_contract.py
"""

import os
import sys
import json
from typing import List, Optional, Dict, Any
from pathlib import Path

# Add parent directory to path to allow imports when running as script
if __name__ == "__main__":
    backend_dir = Path(__file__).parent
    parent_dir = backend_dir.parent
    if str(parent_dir) not in sys.path:
        sys.path.insert(0, str(parent_dir))

from web3 import Web3
from web3.exceptions import ContractLogicError, TransactionNotFound
from solcx import compile_source, set_solc_version, install_solc


class ContractDeploymentError(Exception):
    """Custom exception for contract deployment errors"""
    pass


def compile_contract(contract_path: str, solc_version: str = "0.8.20") -> Dict[str, Any]:
    """
    Compile a Solidity contract using py-solc-x.
    
    Args:
        contract_path: Path to the .sol contract file
        solc_version: Solidity compiler version (default: 0.8.20)
    
    Returns:
        Dictionary containing compiled contract data (abi, bytecode, etc.)
    
    Raises:
        ContractDeploymentError: If compilation fails
    """
    print(f"[*] Reading contract from: {contract_path}")
    
    # Read contract source code
    contract_file = Path(contract_path)
    if not contract_file.exists():
        raise ContractDeploymentError(f"Contract file not found: {contract_path}")
    
    with open(contract_file, 'r', encoding='utf-8') as f:
        contract_source = f.read()
    
    print(f"[*] Setting up Solidity compiler version {solc_version}...")
    try:
        # Install compiler if not already installed
        try:
            set_solc_version(solc_version)
            print(f"[✓] Solidity compiler {solc_version} already installed")
        except:
            print(f"[*] Installing Solidity compiler {solc_version}...")
            install_solc(solc_version)
            set_solc_version(solc_version)
            print(f"[✓] Solidity compiler {solc_version} installed and ready")
    except Exception as e:
        raise ContractDeploymentError(f"Failed to setup Solidity compiler: {str(e)}")
    
    print(f"[*] Compiling contract...")
    try:
        compiled = compile_source(
            contract_source,
            output_values=['abi', 'bin', 'metadata'],
            solc_version=solc_version
        )
        
        # Extract contract data (contract key is usually '<stdin>:ContractName')
        contract_key = None
        for key in compiled.keys():
            if 'VotingWithFace' in key:
                contract_key = key
                break
        
        if not contract_key:
            # Fallback: use the first contract
            contract_key = list(compiled.keys())[0]
        
        contract_data = compiled[contract_key]
        print(f"[✓] Contract compiled successfully")
        
        return {
            'abi': contract_data['abi'],
            'bytecode': contract_data['bin'],
            'contract_name': 'VotingWithFace'
        }
    
    except Exception as e:
        raise ContractDeploymentError(f"Contract compilation failed: {str(e)}")


def get_web3_instance(rpc_url: str) -> Web3:
    """
    Create and configure a Web3 instance.
    
    Args:
        rpc_url: Ethereum RPC endpoint URL
    
    Returns:
        Configured Web3 instance
    
    Raises:
        ContractDeploymentError: If connection fails
    """
    print(f"[*] Connecting to Ethereum network...")
    try:
        w3 = Web3(Web3.HTTPProvider(rpc_url))
        
        if not w3.is_connected():
            raise ContractDeploymentError("Failed to connect to Ethereum network")
        
        print(f"[✓] Connected to network (Chain ID: {w3.eth.chain_id})")
        return w3
    
    except Exception as e:
        raise ContractDeploymentError(f"Network connection failed: {str(e)}")


def estimate_gas_price(w3: Web3) -> int:
    """
    Estimate reasonable gas price for the transaction.
    
    Args:
        w3: Web3 instance
    
    Returns:
        Gas price in Wei
    """
    try:
        # Get current gas price
        current_gas_price = w3.eth.gas_price
        print(f"[*] Current gas price: {Web3.from_wei(current_gas_price, 'gwei'):.2f} Gwei")
        
        # Add 10% buffer for faster confirmation
        gas_price = int(current_gas_price * 1.1)
        return gas_price
    
    except Exception as e:
        print(f"[!] Warning: Could not fetch gas price, using default: {str(e)}")
        # Default to 20 Gwei if estimation fails
        return Web3.to_wei(20, 'gwei')


def deploy_voting_contract(
    candidate_names: List[str],
    private_key: str,
    rpc_url: str,
    contract_path: Optional[str] = None,
    solc_version: str = "0.8.20",
    gas_limit: Optional[int] = None
) -> Dict[str, Any]:
    """
    Deploy the VotingWithFace smart contract to Ethereum.
    
    Args:
        candidate_names: List of candidate names for contract initialization
        private_key: Private key of the deployer account (with 0x prefix)
        rpc_url: Ethereum RPC endpoint URL
        contract_path: Path to VotingWithFace.sol (default: contracts/VotingWithFace.sol)
        solc_version: Solidity compiler version (default: 0.8.20)
        gas_limit: Optional gas limit (will estimate if not provided)
    
    Returns:
        Dictionary containing:
            - contract_address: Deployed contract address
            - transaction_hash: Deployment transaction hash
            - abi: Contract ABI
            - block_number: Block number of deployment
    
    Raises:
        ContractDeploymentError: If deployment fails
    """
    try:
        # Validate inputs
        if not candidate_names:
            raise ContractDeploymentError("At least one candidate name is required")
        
        if not private_key or not private_key.startswith('0x'):
            raise ContractDeploymentError("Invalid private key format (must start with 0x)")
        
        # Set default contract path if not provided
        if contract_path is None:
            # Get project root (parent of backend directory)
            project_root = Path(__file__).parent.parent
            contract_path = project_root / "contracts" / "VotingWithFace.sol"
        
        print("=" * 60)
        print("VotingWithFace Smart Contract Deployment")
        print("=" * 60)
        print(f"[*] Candidates to initialize: {', '.join(candidate_names)}")
        print(f"[*] Number of candidates: {len(candidate_names)}")
        
        # Compile contract
        compiled_contract = compile_contract(str(contract_path), solc_version)
        
        # Connect to network
        w3 = get_web3_instance(rpc_url)
        
        # Get deployer account
        account = w3.eth.account.from_key(private_key)
        deployer_address = account.address
        print(f"[*] Deployer address: {deployer_address}")
        
        # Check balance
        balance = w3.eth.get_balance(deployer_address)
        balance_eth = Web3.from_wei(balance, 'ether')
        print(f"[*] Account balance: {balance_eth:.4f} ETH")
        
        if balance == 0:
            raise ContractDeploymentError("Deployer account has zero balance. Add ETH to continue.")
        
        # Create contract instance
        VotingContract = w3.eth.contract(
            abi=compiled_contract['abi'],
            bytecode=compiled_contract['bytecode']
        )
        
        # Build transaction
        print(f"[*] Building deployment transaction...")
        constructor = VotingContract.constructor(candidate_names)
        
        # Estimate gas
        if gas_limit is None:
            try:
                print(f"[*] Estimating gas...")
                estimated_gas = constructor.estimate_gas({'from': deployer_address})
                gas_limit = int(estimated_gas * 1.2)  # Add 20% buffer
                print(f"[✓] Estimated gas: {estimated_gas:,} (using {gas_limit:,} with buffer)")
            except Exception as e:
                print(f"[!] Warning: Gas estimation failed: {str(e)}")
                print(f"[*] Using default gas limit: 3,000,000")
                gas_limit = 3_000_000
        
        # Get gas price
        gas_price = estimate_gas_price(w3)
        
        # Build transaction
        transaction = constructor.build_transaction({
            'from': deployer_address,
            'nonce': w3.eth.get_transaction_count(deployer_address),
            'gas': gas_limit,
            'gasPrice': gas_price,
            'chainId': w3.eth.chain_id
        })
        
        # Sign transaction
        print(f"[*] Signing transaction...")
        signed_txn = w3.eth.account.sign_transaction(transaction, private_key)
        
        # Send transaction
        print(f"[*] Sending transaction to network...")
        tx_hash = w3.eth.send_raw_transaction(signed_txn.raw_transaction)

        print(f"[✓] Transaction sent: {tx_hash.hex()}")
        print(f"[*] Waiting for transaction receipt...")
        
        # Wait for transaction receipt
        try:
            receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=300)
        except TransactionNotFound:
            raise ContractDeploymentError(f"Transaction not found: {tx_hash.hex()}")
        
        # Check if deployment was successful
        if receipt.status != 1:
            raise ContractDeploymentError(f"Transaction failed with status: {receipt.status}")
        
        contract_address = receipt.contractAddress
        
        if not contract_address:
            raise ContractDeploymentError("Contract address not found in receipt")
        
        print("=" * 60)
        print("DEPLOYMENT SUCCESSFUL!")
        print("=" * 60)
        print(f"Contract Address: {contract_address}")
        print(f"Transaction Hash: {tx_hash.hex()}")
        print(f"Block Number: {receipt.blockNumber}")
        print(f"Gas Used: {receipt.gasUsed:,}")
        print(f"Gas Price: {Web3.from_wei(gas_price, 'gwei'):.2f} Gwei")
        print(f"Total Cost: {Web3.from_wei(receipt.gasUsed * gas_price, 'ether'):.6f} ETH")
        print("=" * 60)
        
        result = {
            'contract_address': contract_address,
            'transaction_hash': tx_hash.hex(),
            'abi': compiled_contract['abi'],
            'block_number': receipt.blockNumber,
            'gas_used': receipt.gasUsed,
            'gas_price': gas_price,
            'deployment_cost_eth': float(Web3.from_wei(receipt.gasUsed * gas_price, 'ether'))
        }
        
        # Optionally save ABI to file
        try:
            abi_file = Path(__file__).parent.parent / "contracts" / "VotingWithFace.abi.json"
            abi_file.parent.mkdir(parents=True, exist_ok=True)
            with open(abi_file, 'w', encoding='utf-8') as f:
                json.dump(compiled_contract['abi'], f, indent=2)
            print(f"[✓] Contract ABI saved to: {abi_file}")
        except Exception as e:
            print(f"[!] Warning: Could not save ABI to file: {str(e)}")
        
        return result
    
    except ContractDeploymentError:
        raise
    except Exception as e:
        raise ContractDeploymentError(f"Deployment failed: {str(e)}")


def deploy_with_database_candidates(
    private_key: str,
    rpc_url: str,
    contract_path: Optional[str] = None,
    solc_version: str = "0.8.20"
) -> Dict[str, Any]:
    """
    Deploy contract with candidates fetched from database.
    
    This function fetches candidate names from the PostgreSQL database
    and deploys the contract with those candidates.
    
    Args:
        private_key: Private key of the deployer account (with 0x prefix)
        rpc_url: Ethereum RPC endpoint URL
        contract_path: Path to VotingWithFace.sol (optional)
        solc_version: Solidity compiler version (default: 0.8.20)
    
    Returns:
        Dictionary containing deployment result (same as deploy_voting_contract)
    
    Raises:
        ContractDeploymentError: If deployment fails or no candidates found
    """
    try:
        # Import database module (handle both script and module execution)
        try:
            from backend import database
        except ImportError:
            # If running as script from backend directory
            import database
        
        # Fetch candidates from database (candidates table)
        print("[*] Fetching candidates from database (candidates table)...")
        print("[*] Database URL:", database.DATABASE_URL.split('@')[0] + '@***' if '@' in database.DATABASE_URL else database.DATABASE_URL)
        
        try:
            candidates = database.list_candidates()
        except Exception as db_error:
            error_msg = str(db_error)
            if "password authentication failed" in error_msg.lower():
                raise ContractDeploymentError(
                    "Database connection failed: Password authentication failed.\n"
                    "Please check your DATABASE_URL environment variable.\n"
                    "Format: postgresql://postgres:postgres@localhost:5432/voting_system"
                    "Current DATABASE_URL: {database.DATABASE_URL.split('@')[0] + '@***' if '@' in database.DATABASE_URL else database.DATABASE_URL}\n"
                    "You can set it with: $env:DATABASE_URL=\"postgresql://user:password@localhost:5432/voting_system\""
                )
            elif "connection" in error_msg.lower():
                raise ContractDeploymentError(
                    f"Database connection failed: {error_msg}\n"
                    "Please ensure:\n"
                    "1. PostgreSQL is running\n"
                    "2. DATABASE_URL is set correctly\n"
                    "3. Database credentials are correct"
                )
            else:
                raise ContractDeploymentError(f"Database error: {error_msg}")
        
        if not candidates:
            raise ContractDeploymentError(
                "No candidates found in database 'candidates' table. "
                "Please add candidates to the database first using the admin panel or database directly."
            )
        
        # Extract candidate names
        candidate_names = [c["name"] for c in candidates]
        print(f"[✓] Found {len(candidate_names)} candidates in database:")
        for i, name in enumerate(candidate_names):
            print(f"  [{i}] {name}")
        print(f"[*] Deploying contract with {len(candidate_names)} candidates: {', '.join(candidate_names)}")
        
        # Deploy contract with database candidates
        return deploy_voting_contract(
            candidate_names=candidate_names,
            private_key=private_key,
            rpc_url=rpc_url,
            contract_path=contract_path,
            solc_version=solc_version
        )
    
    except ImportError:
        raise ContractDeploymentError(
            "Database module not found. Cannot fetch candidates from database."
        )
    except ContractDeploymentError:
        raise  # Re-raise our custom errors
    except Exception as e:
        raise ContractDeploymentError(f"Failed to deploy with database candidates: {str(e)}")


def main():
    """
    Main function for standalone script execution.
    Set YOUR_PRIVATE_KEY environment variable or modify this function.
    """
    # Configuration - try environment variable first, then check contract_config, then use default
    YOUR_PRIVATE_KEY = os.getenv('PRIVATE_KEY')
    
    # If not in environment, try to get from contract_config
    if not YOUR_PRIVATE_KEY:
        try:
            try:
                from backend import contract_config
            except ImportError:
                import contract_config
            if contract_config.PRIVATE_KEY:
                YOUR_PRIVATE_KEY = contract_config.PRIVATE_KEY
                print("[*] Using private key from contract_config.py")
        except (ImportError, AttributeError):
            pass
    
    # Default fallback private key (change this if needed)
    if not YOUR_PRIVATE_KEY:
        YOUR_PRIVATE_KEY = "0x3dd2bf36e52dbf10f2db8f2488d5d3676c4ed57b16e6d0427c7d2ccb23319f72"
    
    RPC_URL = "https://eth-sepolia.g.alchemy.com/v2/NhRUp1GHwvckeUzedD6I3"
    
    # Validate private key
    if not YOUR_PRIVATE_KEY or YOUR_PRIVATE_KEY == 'YOUR_PRIVATE_KEY':
        print("=" * 60)
        print("ERROR: Private key not set!")
        print("=" * 60)
        print("Please set the PRIVATE_KEY environment variable:")
        print("\nFor PowerShell (Windows):")
        print("  $env:PRIVATE_KEY=\"0xYourPrivateKeyHere\"")
        print("\nFor Bash/Linux/Mac:")
        print("  export PRIVATE_KEY=0xYourPrivateKeyHere")
        print("\nOr modify the YOUR_PRIVATE_KEY variable in this script.")
        print("=" * 60)
        return
    
    try:
        # Deploy using candidates from database (required, no fallback)
        print("[*] Fetching candidates from database (candidates table)...")
        result = deploy_with_database_candidates(
            private_key=YOUR_PRIVATE_KEY,
            rpc_url=RPC_URL
        )
        
        print("\n[✓] Deployment completed successfully!")
        print(f"\nContract Address: {result['contract_address']}")
        
        # Ask if user wants to register voters
        print("\n" + "=" * 60)
        print("Voter Registration")
        print("=" * 60)
        print("[*] Would you like to register voters from the database?")
        print("[*] This will register all voters with face embeddings to the blockchain.")
        
        try:
            # Try importing register_voters (handle both script and module execution)
            try:
                from backend import register_voters
            except ImportError:
                import register_voters
            
            # Register voters
            print("\n[*] Registering voters from database...")
            voter_results = register_voters.register_all_voters_from_database(
                contract_address=result['contract_address'],
                rpc_url=RPC_URL,
                private_key=YOUR_PRIVATE_KEY
            )
            
            print("\n" + "=" * 60)
            print("Voter Registration Summary")
            print("=" * 60)
            print(f"Total Voters: {voter_results['total_voters']}")
            print(f"Registered: {voter_results['registered']}")
            print(f"Failed: {voter_results['failed']}")
            
            if voter_results['registered'] > 0:
                print("\n[✓] Voters registered successfully!")
            
        except Exception as e:
            print(f"\n[!] Could not register voters: {str(e)}")
            print("[!] You can register voters later using:")
            print("    python -c \"from backend import register_voters; register_voters.register_all_voters_from_database()\"")
        
        print("\n" + "=" * 60)
        print("Deployment Complete!")
        print("=" * 60)
        print(f"\nYou can now use this contract address in your FastAPI backend:")
        print(f"Contract Address: {result['contract_address']}")
        
    except ContractDeploymentError as e:
        print(f"\n[✗] Deployment failed: {str(e)}")
        print("\nNOTE: Make sure you have candidates in your database 'candidates' table.")
        print("You can add candidates using the admin panel or database directly.")
        return 1
    except Exception as e:
        print(f"\n[✗] Unexpected error: {str(e)}")
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())

