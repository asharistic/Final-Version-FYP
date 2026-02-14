"""
Configuration for Smart Contract Integration

This module handles configuration for connecting to the VotingWithFace smart contract.
Configuration can be set via environment variables or by calling initialize_contract_config().
"""

import os
import json
from typing import Optional, Dict, Any
from pathlib import Path


# Contract configuration - can be set via environment variables
CONTRACT_ADDRESS = os.getenv("CONTRACT_ADDRESS", "")
RPC_URL = os.getenv("RPC_URL", "https://eth-mainnet.g.alchemy.com/v2/NhRUp1GHwvckeUzedD6I3")
# You can hardcode your private key here for development (NOT RECOMMENDED FOR PRODUCTION)
# Better to use environment variable: $env:PRIVATE_KEY="0x..."
PRIVATE_KEY = os.getenv("PRIVATE_KEY", "0x3dd2bf36e52dbf10f2db8f2488d5d3676c4ed57b16e6d0427c7d2ccb23319f72")  # Optional, only needed for write operations

# Default ABI path - points to where deploy_contract.py saves the ABI
_DEFAULT_ABI_PATH = Path(__file__).parent.parent / "contracts" / "VotingWithFace.abi.json"
CONTRACT_ABI_PATH = os.getenv("CONTRACT_ABI_PATH", str(_DEFAULT_ABI_PATH) if _DEFAULT_ABI_PATH.exists() else "")


def load_abi_from_file(abi_path: str) -> list:
    """
    Load contract ABI from a JSON file.
    
    Args:
        abi_path: Path to the ABI JSON file
    
    Returns:
        Contract ABI as a list
    
    Raises:
        FileNotFoundError: If the file doesn't exist
        json.JSONDecodeError: If the file is not valid JSON
    """
    abi_file = Path(abi_path)
    if not abi_file.exists():
        raise FileNotFoundError(f"ABI file not found: {abi_path}")
    
    with open(abi_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Handle both direct ABI array and ABI wrapped in an object
    if isinstance(data, list):
        return data
    elif isinstance(data, dict) and 'abi' in data:
        return data['abi']
    else:
        raise ValueError("Invalid ABI file format. Expected array or object with 'abi' key.")


def get_contract_abi() -> Optional[list]:
    """
    Get the contract ABI from configuration.
    Tries to load from file first, then falls back to environment variable.
    
    Returns:
        Contract ABI as a list, or None if not configured
    
    Raises:
        FileNotFoundError: If ABI file is specified but not found
        json.JSONDecodeError: If ABI file is invalid JSON
    """
    # Try loading from file path (if specified or default exists)
    if CONTRACT_ABI_PATH:
        abi_path = Path(CONTRACT_ABI_PATH)
        if abi_path.exists():
            return load_abi_from_file(CONTRACT_ABI_PATH)
    
    # Try loading from environment variable (JSON string)
    abi_json = os.getenv("CONTRACT_ABI", "")
    if abi_json:
        try:
            return json.loads(abi_json)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in CONTRACT_ABI environment variable: {str(e)}")
    
    return None


def is_contract_configured() -> bool:
    """
    Check if contract is properly configured.
    
    Returns:
        True if contract address and ABI are configured
    """
    if not CONTRACT_ADDRESS:
        return False
    
    try:
        abi = get_contract_abi()
        return abi is not None
    except Exception:
        return False


def get_contract_config() -> Dict[str, Any]:
    """
    Get current contract configuration (without sensitive data).
    
    Returns:
        Dictionary with configuration status
    """
    config = {
        'contract_address': CONTRACT_ADDRESS if CONTRACT_ADDRESS else None,
        'rpc_url': RPC_URL,
        'abi_configured': False,
        'private_key_configured': bool(PRIVATE_KEY),
        'fully_configured': False
    }
    
    try:
        abi = get_contract_abi()
        config['abi_configured'] = abi is not None
    except Exception:
        pass
    
    config['fully_configured'] = config['contract_address'] and config['abi_configured']
    
    return config

