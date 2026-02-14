"""
API routes for voter registration and verification using DeepFace
"""
from typing import Optional
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from backend import database as db
from backend.auth import get_password_hash
from backend.face_utils import (
    base64_to_image,
    detect_face,
    generate_face_embedding,
    verify_face_with_embedding,
    check_duplicate_face,
    get_verification_threshold,
    set_verification_threshold,
)
from backend.voter_utils import generate_unique_voter_id
from backend.audit_service import log_action

router = APIRouter(prefix="/api", tags=["voters"])


class VoterRegistration(BaseModel):
    voter_id: Optional[str] = None  # Legacy - auto-generated when using email
    name: str
    face_image: str  # Base64 encoded image
    email: Optional[str] = None
    gender: Optional[str] = None
    password: Optional[str] = None
    unit: Optional[str] = None


class FaceVerification(BaseModel):
    voter_id: str
    face_image: str  # Base64 encoded image


class RecoverVoterIdRequest(BaseModel):
    email: str


class ProfileAccessRequest(BaseModel):
    email: str
    password: str




class PasswordRecoveryRequest(BaseModel):
    email: str
    face_image: str  # Base64 encoded image
    new_password: str


@router.post("/auth/reset-password-face")
def reset_password_face(request: PasswordRecoveryRequest):
    """
    Reset password using facial recognition for verification.
    """
    # 1. Verify email exists
    voter = db.get_voter_by_email(request.email.strip().lower())
    if not voter:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No account found with this email address.",
        )

    # 2. Check for face embedding
    stored_embedding = voter.get("face_embedding")
    if not stored_embedding:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No face data found for this account. Cannot verify identity.",
        )

    # 3. Verify face
    try:
        image = base64_to_image(request.face_image)
        if not detect_face(image):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No face detected in the image.",
            )
        
        # Handle JSONB/dict formats
        import json
        if isinstance(stored_embedding, dict):
            stored_embedding = stored_embedding.get("embedding", stored_embedding)
        elif isinstance(stored_embedding, str):
            stored_embedding = json.loads(stored_embedding)

        is_match, distance = verify_face_with_embedding(image, stored_embedding)
        
        if not is_match:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Face verification failed. Identify could not be confirmed.",
            )

        # 4. Update password
        password_hash = get_password_hash(request.new_password)
        db.update_voter(voter["voter_id"], {"password_hash": password_hash})

        log_action(
            action_type="Password Reset (Face)",
            user_role="Voter",
            related_user_id=voter["voter_id"],
            details={"email": voter["email"]},
        )

        return {"success": True, "message": "Password reset successfully. You can now login."}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Recovery failed: {str(e)}"
        )



@router.post("/profile/access")
def profile_access(request: ProfileAccessRequest):
    """
    Validate email and password to access profile.
    Returns profile data if valid.
    """
    from backend.auth import verify_password
    voter = db.get_voter_by_email(request.email.strip().lower())
    if not voter or not voter.get("password_hash"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not verify_password(request.password, voter["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    return {
        "success": True,
        "voter_id": voter["voter_id"],
        "name": voter["name"],
        "email": voter.get("email"),
        "gender": voter.get("gender"),
        "verification_status": voter.get("verification_status", "Pending"),
        "has_voted": bool(voter.get("has_voted")),
        "unit": voter.get("unit"),
    }


class ProfileUpdateWithAuth(BaseModel):
    email: str
    password: str
    name: Optional[str] = None
    gender: Optional[str] = None
    new_password: Optional[str] = None
    face_image: Optional[str] = None


@router.put("/profile")
def update_profile(update: ProfileUpdateWithAuth):
    """
    Update voter profile. Requires email and password for authentication.
    Can update name, gender, password, and face data.
    """
    from backend.auth import verify_password
    voter = db.get_voter_by_email(update.email.strip().lower())
    if not voter or not voter.get("password_hash"):
        raise HTTPException(status_code=404, detail="Profile not found.")
    if not verify_password(update.password, voter["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    # Collect fields to update
    fields: dict = {}

    if update.name is not None:
        fields["name"] = update.name
    if update.gender is not None:
        fields["gender"] = update.gender
    if update.new_password:
        fields["password_hash"] = get_password_hash(update.new_password)

    if update.face_image:
        image = base64_to_image(update.face_image)
        if not detect_face(image):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No face detected in the image.",
            )
        existing_voters = db.list_voters_with_faces()
        duplicate = check_duplicate_face(
            image,
            [v for v in existing_voters if v["voter_id"] != voter["voter_id"]],
        )
        if duplicate:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This face is already registered to another account.",
            )
        face_embedding = generate_face_embedding(image)
        import json
        fields["face_embedding"] = json.dumps(face_embedding)

    if fields:
        db.update_voter(voter["voter_id"], fields)

    return {"success": True, "message": "Profile updated successfully."}


@router.post("/register")
def register_voter(voter_data: VoterRegistration):
    """
    Register a new voter with face embedding using DeepFace (FaceNet).

    Enhanced mode (when email and password provided):
    - Auto-generates unique Voter ID
    - Stores email, gender, hashed password
    - verification_status defaults to Pending

    Legacy mode (when voter_id provided, no email):
    - Uses provided voter_id for backward compatibility
    """
    use_enhanced = voter_data.email and voter_data.password

    if use_enhanced:
        # Enhanced registration: email required, generate voter_id
        email = voter_data.email.strip().lower()
        if db.get_voter_by_email(email):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered",
            )
        voter_id = generate_unique_voter_id()
    else:
        # Legacy registration: voter_id provided
        if not voter_data.voter_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Either provide email+password (enhanced) or voter_id (legacy)",
            )
        voter_id = voter_data.voter_id
        if db.get_voter_by_voter_id(voter_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Voter ID already registered",
            )

    try:
        image = base64_to_image(voter_data.face_image)
        
        # Optimize: Generate embedding first (implicitly detects face)
        try:
            face_embedding = generate_face_embedding(image)
        except ValueError as e:
            # Handle "No face detected" from generate_face_embedding
            if "No face detected" in str(e) or "Face could not be detected" in str(e):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No face detected in the image. Please ensure your face is clearly visible and facing the camera.",
                )
            raise e

        # Check for duplicates using the generated embedding
        existing_voters = db.list_voters_with_faces()
        duplicate_voter = check_duplicate_face(image, existing_voters, precomputed_embedding=face_embedding)
        
        if duplicate_voter:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"This face is already registered with voter ID: {duplicate_voter['voter_id']} (Name: {duplicate_voter['name']}). Each person can only register once.",
            )

        if use_enhanced:
            password_hash = get_password_hash(voter_data.password)
            db.create_voter_enhanced(
                voter_id=voter_id,
                name=voter_data.name,
                email=voter_data.email.strip().lower(),
                gender=voter_data.gender,
                password_hash=password_hash,
                face_embedding=face_embedding,
                unit=voter_data.unit.strip() if voter_data.unit else None,
            )
        else:
            db.create_voter(voter_id, voter_data.name, face_embedding)

        log_action(
            action_type="User Registration",
            user_role="Voter",
            related_user_id=voter_id,
            details={"name": voter_data.name, "email": voter_data.email if use_enhanced else None, "unit": voter_data.unit},
        )

        return {
            "success": True,
            "message": f"Voter {voter_data.name} registered successfully. " + (
                "Save your Voter ID securely. You can vote after admin approval."
                if use_enhanced
                else "You can vote after admin approval."
            ),
            "voter_id": voter_id,
            "embedding_dimensions": len(face_embedding),
        }

    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        import traceback
        print(f"[REGISTRATION ERROR] {e}\n{traceback.format_exc()}")
        error_msg = str(e)
        if "Face could not be detected" in error_msg or "No face detected" in error_msg:
            detail = "No face detected in the image. Please ensure your face is clearly visible and facing the camera."
        elif "embedding" in error_msg.lower():
            detail = "Failed to generate face embedding. Please try again with a clearer image."
        else:
            detail = f"Registration failed: {error_msg}"
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail)


@router.post("/verify-face")
def verify_face(verification_data: FaceVerification):
    """
    Verify voter's face before voting using DeepFace embedding comparison
    
    Process:
    1. Find voter by voter_id
    2. Check if voter has already voted
    3. Convert base64 image to numpy array
    4. Detect face in image
    5. Compare live face embedding with stored embedding
    6. Return verification result
    
    Returns:
        Success message if face matches, error if mismatch
    """
    # Find voter
    voter = db.get_voter_by_voter_id(verification_data.voter_id)
    
    if not voter:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Voter ID not found. Please register first."
        )
    
    # Check if voter has already voted
    if voter["has_voted"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You have already voted. Each voter can only vote once."
        )

    # Check verification_status - only Approved voters can proceed to vote
    verification_status = voter.get("verification_status") or "Pending"
    if verification_status != "Approved":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is not yet approved for voting. Please contact admin or wait for approval."
        )
    
    try:
        # Convert base64 to image
        image = base64_to_image(verification_data.face_image)
        
        # Check if face is detected
        if not detect_face(image):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No face detected in the image. Please ensure your face is clearly visible and facing the camera."
            )
        
        # Get stored embedding from database
        stored_embedding = voter.get("face_embedding")
        
        if not stored_embedding:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No face embedding found for this voter. Please re-register."
            )
        
        # Handle JSONB from PostgreSQL (might be dict or list)
        import json
        if isinstance(stored_embedding, dict):
            stored_embedding = stored_embedding.get("embedding", stored_embedding)
        elif isinstance(stored_embedding, str):
            stored_embedding = json.loads(stored_embedding)
        
        # Verify face using embedding comparison
        is_match, distance = verify_face_with_embedding(image, stored_embedding)
        
        if not is_match:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Face verification failed. Face does not match registered data. Distance: {distance:.4f} (threshold: {get_verification_threshold()})"
            )
        
        return {
            "success": True,
            "message": "Face verified successfully",
            "voter_name": voter["name"],
            "voter_id": voter["voter_id"],
            "distance": distance,
            "threshold": get_verification_threshold()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Verification failed: {str(e)}"
        )


@router.get("/voters")
def get_all_voters():
    """
    Get all registered voters (admin function)
    """
    voters = db.list_voters()
    return {
        "total_voters": len(voters),
        "voters": [
            {
                "voter_id": voter["voter_id"],
                "name": voter["name"],
                "has_voted": bool(voter["has_voted"]),
                "registered_at": voter.get("registered_at"),
                "has_embedding": voter.get("face_embedding") is not None,
                "unit": voter.get("unit")
            }
            for voter in voters
        ]
    }


class ThresholdConfig(BaseModel):
    threshold: float  # Face verification threshold (0.0 to 1.0)


@router.post("/config/threshold")
def set_face_threshold(config: ThresholdConfig):
    """
    Configure face verification threshold (admin function)
    
    Threshold values:
    - Lower threshold (e.g., 0.3) = Stricter matching (fewer false positives)
    - Higher threshold (e.g., 0.5) = More lenient matching (more false positives)
    - Recommended: 0.3-0.5 for FaceNet model
    
    Args:
        threshold: Distance threshold (0.0 to 1.0)
    """
    try:
        set_verification_threshold(config.threshold)
        return {
            "success": True,
            "message": f"Face verification threshold set to {config.threshold}",
            "threshold": get_verification_threshold()
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/config/threshold")
def get_face_threshold():
    """
    Get current face verification threshold
    """
    return {
        "threshold": get_verification_threshold(),
        "description": "Distance threshold for face matching. Lower = stricter matching."
    }
