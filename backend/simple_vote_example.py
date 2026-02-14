"""
Simple Voting Example - Quick Start Guide

This is a simplified example showing the minimum code needed to:
1. Fetch candidates
2. Generate face embedding
3. Cast a vote
4. Verify the vote

Usage:
    python backend/simple_vote_example.py
"""

import os
import sys
from pathlib import Path

# Set environment variables (or use actual values)
os.environ.setdefault("CONTRACT_ADDRESS", "0xYourContractAddress")
os.environ.setdefault("RPC_URL", "https://eth-sepolia.g.alchemy.com/v2/YourApiKey")
os.environ.setdefault("PRIVATE_KEY", "0xYourPrivateKey")
os.environ.setdefault("CONTRACT_ABI_PATH", "contracts/VotingWithFace.abi.json")

# Add project root to path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir.parent))

from backend.blockchain_service import BlockchainService, BlockchainServiceError
from backend.face_utils import generate_face_embedding
from backend.embedding_utils import embedding_to_bytes
import numpy as np
from PIL import Image


def simple_vote_example():
    """Simple example of casting a vote with facial recognition"""
    
    print("=" * 60)
    print("Simple Voting Example")
    print("=" * 60)
    
    # Step 1: Initialize blockchain service
    print("\n[1] Initializing blockchain service...")
    try:
        service = BlockchainService()
        print(f"[✓] Connected to contract at {service.contract_address}")
    except BlockchainServiceError as e:
        print(f"[✗] Error: {str(e)}")
        return
    
    # Step 2: Fetch candidates
    print("\n[2] Fetching candidates...")
    try:
        candidates = service.get_all_candidates()
        print(f"[✓] Found {len(candidates)} candidates:")
        for candidate in candidates:
            print(f"  [{candidate['candidate_id']}] {candidate['name']} - {candidate['vote_count']} votes")
    except Exception as e:
        print(f"[✗] Error fetching candidates: {str(e)}")
        return
    
    # Step 3: Load face image and generate embedding
    print("\n[3] Generating face embedding...")
    try:
        # Load image (replace with your image path)
        image_path = "path/to/your/face.jpg"  # CHANGE THIS
        
        if not os.path.exists(image_path):
            print(f"[!] Image not found: {image_path}")
            print("[!] Please update image_path variable with a valid image path")
            return
        
        # Load and convert image
        image = Image.open(image_path)
        if image.mode != 'RGB':
            image = image.convert('RGB')
        image_array = np.array(image)
        
        # Generate embedding
        embedding = generate_face_embedding(image_array)
        print(f"[✓] Embedding generated: {len(embedding)} dimensions")
        
        # Convert to bytes
        embedding_bytes = embedding_to_bytes(embedding)
        print(f"[✓] Embedding converted to bytes: {len(embedding_bytes)} bytes")
        
    except Exception as e:
        print(f"[✗] Error generating embedding: {str(e)}")
        return
    
    # Step 4: Cast vote
    print("\n[4] Casting vote on blockchain...")
    try:
        user_id = 12345  # CHANGE THIS to your user ID
        candidate_id = 0  # CHANGE THIS to your chosen candidate ID
        
        result = service.vote(
            user_id=user_id,
            candidate_id=candidate_id,
            face_embedding=embedding_bytes
        )
        
        print(f"[✓] Vote cast successfully!")
        print(f"  Transaction Hash: {result['transaction_hash']}")
        print(f"  Block Number: {result['block_number']}")
        print(f"  Gas Used: {result['gas_used']:,}")
        
    except BlockchainServiceError as e:
        print(f"[✗] Voting failed: {str(e)}")
        return
    
    # Step 5: Verify vote
    print("\n[5] Verifying vote...")
    try:
        voter_address = service.sender_address
        voter_info = service.get_voter(voter_address)
        
        print(f"[✓] Vote verified:")
        print(f"  User ID: {voter_info['user_id']}")
        print(f"  Candidate ID: {voter_info['candidate_id']}")
        print(f"  Has Voted: {voter_info['has_voted']}")
        
        # Get updated candidate vote count
        candidate_info = service.get_candidate(candidate_id)
        print(f"  Candidate Vote Count: {candidate_info['vote_count']}")
        
    except Exception as e:
        print(f"[✗] Verification failed: {str(e)}")
        return
    
    print("\n" + "=" * 60)
    print("Example completed successfully!")
    print("=" * 60)


if __name__ == "__main__":
    simple_vote_example()


