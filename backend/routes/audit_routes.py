"""
Audit trail API routes
"""
from fastapi import APIRouter, Depends
from backend.audit_service import get_audit_logs, verify_audit_chain
from backend.auth import require_admin

router = APIRouter(prefix="/api/admin", tags=["audit"], dependencies=[Depends(require_admin)])


@router.get("/audit-logs")
async def get_logs(limit: int = 100):
    """Get audit logs (admin only)"""
    logs = get_audit_logs(limit=limit)
    return {"total": len(logs), "logs": logs}


@router.get("/audit/verify")
async def verify_chain():
    """Verify audit chain integrity (admin only)"""
    result = verify_audit_chain()
    return result
