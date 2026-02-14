"""
API routes for interacting with the VotingWithFace smart contract on Ethereum

This module provides endpoints to interact with the deployed Solidity smart contract:
- POST /api/contract/vote - Cast a vote on the blockchain
- GET /api/contract/voter/{address} - Get voter information from the contract
- GET /api/contract/candidate/{candidate_id} - Get candidate information from the contract
"""

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field, validator
from typing import Optional
from backend.contract import (
    get_contract_instance,
    ContractInteractionError,
    string_to_bytes
)

router = APIRouter(prefix="/api/contract", tags=["smart-contract"])


class VoteRequest(BaseModel):
    """Request model for casting a vote on the smart contract"""
    candidate_id: int = Field(..., description="ID of the candidate to vote for", ge=0)
    user_id: int = Field(..., description="Unique user identifier", gt=0)
    face_embedding: str = Field(..., description="Face embedding as hex or base64 string")
    encoding: str = Field(default="hex", description="Encoding of face_embedding: 'hex' or 'base64'")
    
    @validator('encoding')
    def validate_encoding(cls, v):
        if v.lower() not in ['hex', 'base64']:
            raise ValueError("Encoding must be 'hex' or 'base64'")
        return v.lower()


class VoteResponse(BaseModel):
    """Response model for vote transaction"""
    success: bool
    transaction_hash: str
    block_number: int
    gas_used: int
    message: str
    contract_address: str


class VoterInfoResponse(BaseModel):
    """Response model for voter information"""
    user_id: int
    candidate_id: int
    face_embedding: Optional[str]  # Hex string
    has_voted: bool
    voter_address: str


class CandidateInfoResponse(BaseModel):
    """Response model for candidate information"""
    candidate_id: int
    name: str
    vote_count: int


@router.post("/vote", response_model=VoteResponse, status_code=status.HTTP_200_OK)
async def cast_vote_on_contract(vote_request: VoteRequest):
    """
    Cast a vote on the Ethereum smart contract.
    
    This endpoint:
    1. Converts the face embedding string to bytes
    2. Calls the smart contract's vote() function
    3. Signs and sends the transaction
    4. Waits for confirmation
    5. Returns the transaction receipt
    
    The face embedding can be provided as:
    - Hex string (default): "0x1234abcd..." or "1234abcd..."
    - Base64 string: Set encoding="base64"
    
    Note: The private key must be configured in the contract instance
    for this endpoint to work.
    
    Args:
        vote_request: Vote request containing candidate_id, user_id, face_embedding, and encoding
    
    Returns:
        VoteResponse with transaction details
    
    Raises:
        400: If the request is invalid or vote fails
        500: If there's an internal error
    """
    try:
        print(f"[API] Vote request received: user_id={vote_request.user_id}, candidate_id={vote_request.candidate_id}")
        
        # Get contract instance
        contract = get_contract_instance()
        
        # Convert face embedding string to bytes
        try:
            print(f"[API] Converting face embedding from {vote_request.encoding} to bytes...")
            face_embedding_bytes = string_to_bytes(
                vote_request.face_embedding,
                encoding=vote_request.encoding
            )
            print(f"[API] Face embedding converted successfully (length: {len(face_embedding_bytes)} bytes)")
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid face embedding format: {str(e)}"
            )
        
        # Call contract vote function
        try:
            result = contract.vote(
                user_id=vote_request.user_id,
                candidate_id=vote_request.candidate_id,
                face_embedding_bytes=face_embedding_bytes
            )
            
            print(f"[API] Vote transaction successful: {result['transaction_hash']}")
            
            return VoteResponse(
                success=True,
                transaction_hash=result['transaction_hash'],
                block_number=result['block_number'],
                gas_used=result['gas_used'],
                message="Vote cast successfully on blockchain",
                contract_address=result['contract_address']
            )
        
        except ContractInteractionError as e:
            print(f"[API] Contract interaction error: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
    
    except ContractInteractionError as e:
        if "not initialized" in str(e).lower():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Smart contract not configured. Please configure contract address and credentials."
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except HTTPException:
        raise
    except Exception as e:
        print(f"[API] Unexpected error in cast_vote_on_contract: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to cast vote: {str(e)}"
        )


@router.get("/voter/{address}", response_model=VoterInfoResponse)
async def get_voter_info(address: str):
    """
    Get voter information from the smart contract.
    
    Retrieves the voter's information stored on the blockchain, including:
    - User ID
    - Candidate ID they voted for
    - Face embedding (returned as hex string)
    - Whether they have voted
    
    Args:
        address: Ethereum address of the voter (with or without 0x prefix)
    
    Returns:
        VoterInfoResponse with voter information
    
    Raises:
        400: If the address is invalid or retrieval fails
        500: If there's an internal error
    """
    try:
        print(f"[API] Fetching voter info for address: {address}")
        
        # Get contract instance
        contract = get_contract_instance()
        
        # Get voter info from contract
        try:
            voter_info = contract.get_voter(address)
            
            print(f"[API] Voter info retrieved successfully")
            
            return VoterInfoResponse(**voter_info)
        
        except ContractInteractionError as e:
            print(f"[API] Contract interaction error: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
    
    except ContractInteractionError as e:
        if "not initialized" in str(e).lower():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Smart contract not configured. Please configure contract address and credentials."
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except HTTPException:
        raise
    except Exception as e:
        print(f"[API] Unexpected error in get_voter_info: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get voter info: {str(e)}"
        )


@router.get("/candidate/{candidate_id}", response_model=CandidateInfoResponse)
async def get_candidate_info(candidate_id: int):
    """
    Get candidate information from the smart contract.
    
    Retrieves the candidate's information stored on the blockchain, including:
    - Candidate ID
    - Candidate name
    - Vote count
    
    Args:
        candidate_id: ID of the candidate (non-negative integer)
    
    Returns:
        CandidateInfoResponse with candidate information
    
    Raises:
        400: If the candidate ID is invalid or candidate doesn't exist
        404: If the candidate is not found
        500: If there's an internal error
    """
    try:
        if candidate_id < 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Candidate ID must be non-negative"
            )
        
        print(f"[API] Fetching candidate info for ID: {candidate_id}")
        
        # Get contract instance
        contract = get_contract_instance()
        
        # Get candidate info from contract
        try:
            candidate_info = contract.get_candidate(candidate_id)
            
            print(f"[API] Candidate info retrieved successfully")
            
            return CandidateInfoResponse(**candidate_info)
        
        except ContractInteractionError as e:
            error_msg = str(e).lower()
            if "does not exist" in error_msg:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=str(e)
                )
            print(f"[API] Contract interaction error: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
    
    except ContractInteractionError as e:
        if "not initialized" in str(e).lower():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Smart contract not configured. Please configure contract address and credentials."
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except HTTPException:
        raise
    except Exception as e:
        print(f"[API] Unexpected error in get_candidate_info: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get candidate info: {str(e)}"
        )


@router.get("/info")
async def get_contract_info():
    """
    Get general contract information and connection status.
    
    Returns:
        Dictionary with contract address, chain ID, and network status
    """
    try:
        contract = get_contract_instance()
        info = contract.get_contract_info()
        return info
    except ContractInteractionError as e:
        if "not initialized" in str(e).lower():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Smart contract not configured. Please configure contract address and credentials."
            )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get contract info: {str(e)}"
        )

