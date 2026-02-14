"""
Complete Voting Workflow Example

This script demonstrates the complete workflow for:
1. Fetching candidates dynamically from database/system
2. Capturing user face and generating embedding
3. Converting embedding to bytes
4. Casting vote on Sepolia testnet
5. Verifying the vote on blockchain

Usage:
    python backend/voting_workflow_example.py
"""

import os
import sys
from pathlib import Path
from typing import Dict, Any, Optional, List

# Add backend to path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir.parent))

# Import required modules
from backend.blockchain_service import BlockchainService, BlockchainServiceError
from backend.face_utils import generate_face_embedding, base64_to_image
from backend.embedding_utils import embedding_to_bytes
from backend import database


class VotingWorkflow:
    """
    Complete voting workflow handler
    """
    
    def __init__(
        self,
        contract_address: Optional[str] = None,
        rpc_url: Optional[str] = None,
        private_key: Optional[str] = None
    ):
        """
        Initialize the voting workflow.
        
        Args:
            contract_address: Contract address (defaults to CONTRACT_ADDRESS env var)
            rpc_url: RPC URL (defaults to RPC_URL env var or Sepolia)
            private_key: Private key (defaults to PRIVATE_KEY env var)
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
            abi_path = backend_dir.parent / "contracts" / "VotingWithFace.abi.json"
            os.environ["CONTRACT_ABI_PATH"] = str(abi_path)
        
        # Initialize blockchain service
        try:
            self.blockchain_service = BlockchainService()
            print("[✓] Blockchain service initialized")
        except BlockchainServiceError as e:
            print(f"[✗] Failed to initialize blockchain service: {str(e)}")
            raise
    
    def fetch_candidates_from_database(self) -> list[Dict[str, Any]]:
        """
        Fetch candidates dynamically from the database.
        
        Returns:
            List of candidate dictionaries with candidate_id, name, etc.
        
        Raises:
            Exception: If database connection fails
        """
        print("\n" + "=" * 60)
        print("Step 1: Fetching Candidates from Database")
        print("=" * 60)
        
        try:
            candidates = database.list_candidates()
            
            if not candidates:
                raise Exception("No candidates found in database. Please add candidates first.")
            
            print(f"[✓] Found {len(candidates)} candidates:")
            for i, candidate in enumerate(candidates):
                print(f"  [{i}] {candidate.get('name', 'Unknown')} (ID: {candidate.get('candidate_id', 'N/A')})")
            
            return candidates
        
        except Exception as e:
            print(f"[✗] Error fetching candidates: {str(e)}")
            raise
    
    def fetch_candidates_from_blockchain(self) -> list[Dict[str, Any]]:
        """
        Fetch candidates from the blockchain contract.
        
        Returns:
            List of candidate dictionaries with candidate_id, name, vote_count
        """
        print("\n" + "=" * 60)
        print("Step 1 (Alternative): Fetching Candidates from Blockchain")
        print("=" * 60)
        
        try:
            # Get candidate count
            candidate_count = self.blockchain_service.contract.functions.getCandidateCount().call()
            print(f"[*] Total candidates on blockchain: {candidate_count}")
            
            candidates = []
            for i in range(candidate_count):
                candidate_info = self.blockchain_service.get_candidate(i)
                candidates.append(candidate_info)
                print(f"  [{i}] {candidate_info['name']} - {candidate_info['vote_count']} votes")
            
            return candidates
        
        except Exception as e:
            print(f"[✗] Error fetching candidates from blockchain: {str(e)}")
            raise
    
    def capture_face_and_generate_embedding(self, image_source: str) -> bytes:
        """
        Capture face from image and generate embedding.
        
        Args:
            image_source: Base64-encoded image string or path to image file
        
        Returns:
            bytes: Face embedding as bytes for blockchain storage
        """
        print("\n" + "=" * 60)
        print("Step 2: Capturing Face and Generating Embedding")
        print("=" * 60)
        
        try:
            # Convert image source to numpy array
            if os.path.exists(image_source):
                # File path
                from PIL import Image
                import numpy as np
                img = Image.open(image_source)
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                image_array = np.array(img)
                print(f"[*] Loaded image from file: {image_source}")
            else:
                # Base64 string
                image_array = base64_to_image(image_source)
                print("[*] Loaded image from base64 string")
            
            # Generate face embedding using DeepFace/FaceNet
            print("[*] Generating face embedding using DeepFace (FaceNet)...")
            embedding = generate_face_embedding(image_array)
            print(f"[✓] Embedding generated: {len(embedding)} dimensions")
            
            # Convert embedding to bytes for blockchain storage
            print("[*] Converting embedding to bytes format...")
            embedding_bytes = embedding_to_bytes(embedding)
            print(f"[✓] Embedding converted to bytes: {len(embedding_bytes)} bytes")
            
            return embedding_bytes
        
        except Exception as e:
            print(f"[✗] Error generating face embedding: {str(e)}")
            raise
    
    def cast_vote(
        self,
        user_id: int,
        candidate_id: int,
        face_embedding_bytes: bytes
    ) -> Dict[str, Any]:
        """
        Cast a vote on the blockchain.
        
        Args:
            user_id: Unique user identifier
            candidate_id: ID of the candidate to vote for
            face_embedding_bytes: Face embedding as bytes
        
        Returns:
            Dictionary with transaction details
        """
        print("\n" + "=" * 60)
        print("Step 3: Casting Vote on Blockchain")
        print("=" * 60)
        
        try:
            print(f"[*] Preparing vote: user_id={user_id}, candidate_id={candidate_id}")
            
            # Cast vote using blockchain service
            result = self.blockchain_service.vote(
                candidate_id=candidate_id,
                user_id=user_id,
                face_embedding=face_embedding_bytes
            )
            
            print(f"[✓] Vote cast successfully!")
            print(f"  Transaction Hash: {result['transaction_hash']}")
            print(f"  Block Number: {result['block_number']}")
            print(f"  Gas Used: {result['gas_used']:,}")
            
            return result
        
        except BlockchainServiceError as e:
            print(f"[✗] Voting failed: {str(e)}")
            raise
        except Exception as e:
            print(f"[✗] Unexpected error: {str(e)}")
            raise
    
    def verify_vote(self, voter_address: str, candidate_id: int) -> Dict[str, Any]:
        """
        Verify that a vote was recorded correctly on the blockchain.
        
        Args:
            voter_address: Ethereum address of the voter
            candidate_id: Expected candidate ID that was voted for
        
        Returns:
            Dictionary with verification results
        """
        print("\n" + "=" * 60)
        print("Step 4: Verifying Vote on Blockchain")
        print("=" * 60)
        
        try:
            # Get voter information
            print(f"[*] Fetching voter information for address: {voter_address}")
            voter_info = self.blockchain_service.get_voter(voter_address)
            
            print(f"[✓] Voter record found:")
            print(f"  User ID: {voter_info['user_id']}")
            print(f"  Candidate ID: {voter_info['candidate_id']}")
            print(f"  Has Voted: {voter_info['has_voted']}")
            print(f"  Face Embedding: {len(voter_info['face_embedding']) // 2 if voter_info['face_embedding'] else 0} bytes (hex)")
            
            # Verify vote details
            verification_passed = True
            issues = []
            
            if not voter_info['has_voted']:
                verification_passed = False
                issues.append("Voter record shows has_voted = false")
            
            if voter_info['candidate_id'] != candidate_id:
                verification_passed = False
                issues.append(f"Expected candidate_id {candidate_id}, got {voter_info['candidate_id']}")
            
            # Get candidate vote count
            print(f"\n[*] Fetching candidate vote count...")
            candidate_info = self.blockchain_service.get_candidate(candidate_id)
            print(f"[✓] Candidate: {candidate_info['name']}")
            print(f"  Vote Count: {candidate_info['vote_count']}")
            
            if verification_passed:
                print("\n[✓] Verification PASSED: Vote recorded correctly!")
            else:
                print("\n[✗] Verification FAILED:")
                for issue in issues:
                    print(f"  - {issue}")
            
            return {
                'verification_passed': verification_passed,
                'voter_info': voter_info,
                'candidate_info': candidate_info,
                'issues': issues
            }
        
        except BlockchainServiceError as e:
            print(f"[✗] Verification failed: {str(e)}")
            raise
        except Exception as e:
            print(f"[✗] Unexpected error: {str(e)}")
            raise
    
    def run_complete_workflow(
        self,
        user_id: int,
        candidate_id: int,
        face_image_source: str,
        voter_address: Optional[str] = None
    ):
        """
        Run the complete voting workflow.
        
        Args:
            user_id: Unique user identifier
            candidate_id: ID of the candidate to vote for
            face_image_source: Base64 string or file path to face image
            voter_address: Ethereum address of the voter (optional, for verification)
        """
        print("\n" + "=" * 80)
        print("COMPLETE VOTING WORKFLOW")
        print("=" * 80)
        
        try:
            # Step 1: Fetch candidates (from database or blockchain)
            try:
                candidates = self.fetch_candidates_from_database()
            except:
                print("[!] Could not fetch from database, trying blockchain...")
                candidates = self.fetch_candidates_from_blockchain()
            
            # Validate candidate_id
            if candidate_id < 0 or candidate_id >= len(candidates):
                raise ValueError(f"Invalid candidate_id: {candidate_id}. Must be between 0 and {len(candidates)-1}")
            
            # Step 2: Generate face embedding
            face_embedding_bytes = self.capture_face_and_generate_embedding(face_image_source)
            
            # Step 3: Cast vote
            vote_result = self.cast_vote(user_id, candidate_id, face_embedding_bytes)
            
            # Step 4: Verify vote (if voter address provided)
            if voter_address:
                verification_result = self.verify_vote(voter_address, candidate_id)
            else:
                # Get voter address from blockchain service (sender address)
                if self.blockchain_service.sender_address:
                    verification_result = self.verify_vote(
                        self.blockchain_service.sender_address,
                        candidate_id
                    )
                else:
                    print("\n[!] Voter address not provided, skipping verification")
                    verification_result = None
            
            print("\n" + "=" * 80)
            print("WORKFLOW COMPLETED SUCCESSFULLY")
            print("=" * 80)
            
            return {
                'candidates': candidates,
                'vote_result': vote_result,
                'verification_result': verification_result
            }
        
        except Exception as e:
            print("\n" + "=" * 80)
            print("WORKFLOW FAILED")
            print("=" * 80)
            print(f"Error: {str(e)}")
            raise


def main():
    """
    Example usage of the voting workflow.
    Modify the parameters as needed.
    """
    import argparse
    
    parser = argparse.ArgumentParser(description="Complete Voting Workflow Example")
    parser.add_argument("--contract-address", help="Contract address (or set CONTRACT_ADDRESS env var)")
    parser.add_argument("--rpc-url", help="RPC URL (or set RPC_URL env var)", 
                       default="https://eth-sepolia.g.alchemy.com/v2/NhRUp1GHwvckeUzedD6I3")
    parser.add_argument("--private-key", help="Private key (or set PRIVATE_KEY env var)")
    parser.add_argument("--user-id", type=int, required=True, help="User ID (must be > 0)")
    parser.add_argument("--candidate-id", type=int, required=True, help="Candidate ID (0-indexed)")
    parser.add_argument("--face-image", required=True, help="Path to face image file or base64 string")
    parser.add_argument("--voter-address", help="Voter address for verification (optional)")
    
    args = parser.parse_args()
    
    # Validate user_id
    if args.user_id <= 0:
        print("[✗] Error: user_id must be greater than 0")
        return 1
    
    # Validate candidate_id
    if args.candidate_id < 0:
        print("[✗] Error: candidate_id must be non-negative")
        return 1
    
    try:
        # Initialize workflow
        workflow = VotingWorkflow(
            contract_address=args.contract_address,
            rpc_url=args.rpc_url,
            private_key=args.private_key
        )
        
        # Run complete workflow
        result = workflow.run_complete_workflow(
            user_id=args.user_id,
            candidate_id=args.candidate_id,
            face_image_source=args.face_image,
            voter_address=args.voter_address
        )
        
        print("\n[✓] Workflow completed successfully!")
        return 0
    
    except Exception as e:
        print(f"\n[✗] Workflow failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit(main())

