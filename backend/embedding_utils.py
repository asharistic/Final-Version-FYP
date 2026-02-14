"""
Utility functions for converting face embeddings to bytes format for blockchain storage.

This module provides functions to convert face embeddings (numpy arrays or lists)
to bytes format that can be stored on the blockchain.
"""

import numpy as np
from typing import Union, List


def embedding_to_bytes(embedding: Union[np.ndarray, List[float]]) -> bytes:
    """
    Convert a face embedding to bytes format for blockchain storage.
    
    The embedding is stored as a packed array of float32 values.
    This allows efficient storage and retrieval of face embeddings on-chain.
    
    Args:
        embedding: Face embedding as numpy array or list of floats
                  (typically 128-dimensional for FaceNet)
    
    Returns:
        bytes: Packed bytes representation of the embedding
    
    Example:
        >>> embedding = [0.1, 0.2, 0.3, ...]  # 128 floats
        >>> embedding_bytes = embedding_to_bytes(embedding)
        >>> len(embedding_bytes)  # 128 * 4 = 512 bytes (for float32)
    """
    # Convert to numpy array if it's a list
    if isinstance(embedding, list):
        embedding = np.array(embedding, dtype=np.float32)
    elif isinstance(embedding, np.ndarray):
        # Ensure it's float32 for consistent storage
        embedding = embedding.astype(np.float32)
    else:
        raise ValueError(f"Embedding must be numpy array or list, got {type(embedding)}")
    
    # Pack the array as bytes (each float32 is 4 bytes)
    embedding_bytes = embedding.tobytes()
    
    return embedding_bytes


def bytes_to_embedding(embedding_bytes: bytes) -> np.ndarray:
    """
    Convert bytes back to a face embedding numpy array.
    
    This function is useful for reading embeddings from the blockchain
    and converting them back to numpy arrays for comparison.
    
    Args:
        embedding_bytes: Bytes representation of the embedding
    
    Returns:
        numpy.ndarray: Face embedding as numpy array of float32 values
    
    Example:
        >>> embedding_bytes = b'...'  # 512 bytes from blockchain
        >>> embedding = bytes_to_embedding(embedding_bytes)
        >>> embedding.shape  # (128,) for FaceNet
    """
    # Convert bytes to numpy array (float32, little-endian)
    embedding = np.frombuffer(embedding_bytes, dtype=np.float32)
    
    return embedding


def embedding_to_hex(embedding: Union[np.ndarray, List[float]]) -> str:
    """
    Convert a face embedding to hex string format.
    
    Useful for JSON serialization or debugging.
    
    Args:
        embedding: Face embedding as numpy array or list of floats
    
    Returns:
        str: Hex string representation (with 0x prefix)
    
    Example:
        >>> embedding = [0.1, 0.2, 0.3, ...]
        >>> hex_str = embedding_to_hex(embedding)
        >>> hex_str[:10]  # '0x3dcccccd'
    """
    embedding_bytes = embedding_to_bytes(embedding)
    return '0x' + embedding_bytes.hex()


def hex_to_embedding(hex_string: str) -> np.ndarray:
    """
    Convert hex string back to face embedding numpy array.
    
    Args:
        hex_string: Hex string representation (with or without 0x prefix)
    
    Returns:
        numpy.ndarray: Face embedding as numpy array
    """
    # Remove 0x prefix if present
    if hex_string.startswith('0x') or hex_string.startswith('0X'):
        hex_string = hex_string[2:]
    
    # Convert hex to bytes
    embedding_bytes = bytes.fromhex(hex_string)
    
    # Convert bytes to numpy array
    return bytes_to_embedding(embedding_bytes)


