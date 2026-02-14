"""
Tamper-proof Audit Trail Service with Hash Chaining

Each log entry includes:
- transaction_id: Unique identifier
- timestamp: When the action occurred
- action_type: Type of action
- user_role: Admin/Voter
- related_user_id: Associated user
- previous_log_hash: Hash of previous entry (chain link)
- current_log_hash: Hash of this entry
"""

import hashlib
import secrets
from datetime import datetime
from typing import Any, Optional

from backend import database as db


def _get_last_log_hash() -> str | None:
    """Get the hash of the most recent audit log entry"""
    with db.get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT current_log_hash FROM audit_logs ORDER BY id DESC LIMIT 1"
        )
        row = cur.fetchone()
        return row[0] if row else None


def _compute_log_hash(
    transaction_id: str,
    timestamp: str,
    action_type: str,
    user_role: str | None,
    related_user_id: str | None,
    previous_log_hash: str | None,
    details: str,
) -> str:
    """Compute SHA-256 hash for an audit log entry"""
    content = f"{transaction_id}|{timestamp}|{action_type}|{user_role or ''}|{related_user_id or ''}|{previous_log_hash or 'genesis'}|{details}"
    return hashlib.sha256(content.encode()).hexdigest()


def log_action(
    action_type: str,
    user_role: str = "Voter",
    related_user_id: str | None = None,
    details: dict | None = None,
) -> str:
    """
    Add a tamper-proof audit log entry with hash chaining.

    Returns:
        transaction_id of the created log entry
    """
    transaction_id = secrets.token_hex(16)
    timestamp = datetime.utcnow().isoformat()
    
    try:
        previous_hash = _get_last_log_hash()

        import json
        details_str = json.dumps(details or {}, sort_keys=True)

        current_hash = _compute_log_hash(
            transaction_id=transaction_id,
            timestamp=timestamp,
            action_type=action_type,
            user_role=user_role,
            related_user_id=related_user_id,
            previous_log_hash=previous_hash,
            details=details_str,
        )

        with db.get_connection() as conn:
            cur = conn.cursor()
            cur.execute(
                """INSERT INTO audit_logs 
                   (transaction_id, timestamp, action_type, user_role, related_user_id, 
                    previous_log_hash, current_log_hash, details)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s::jsonb)""",
                (
                    transaction_id,
                    timestamp,
                    action_type,
                    user_role,
                    related_user_id,
                    previous_hash,
                    current_hash,
                    json.dumps(details or {}),
                ),
            )

        return transaction_id
    except Exception as e:
        import traceback
        print(f"FAILED TO LOG ACTION: {e}")
        traceback.print_exc()
        return "logging_failed"


def get_audit_logs(limit: int = 100) -> list[dict]:
    """Retrieve audit logs in chronological order"""
    from psycopg.rows import dict_row
    with db.get_connection() as conn:
        cur = conn.cursor(row_factory=dict_row)
        cur.execute(
            """SELECT transaction_id, timestamp, action_type, user_role, related_user_id,
                      previous_log_hash, current_log_hash, details
               FROM audit_logs ORDER BY id DESC LIMIT %s""",
            (limit,),
        )
        rows = cur.fetchall()
        return [dict(r) for r in rows]


def verify_audit_chain() -> dict:
    """
    Verify the integrity of the audit log chain.
    Recomputes hashes and checks that each links to the previous.

    Returns:
        {"valid": bool, "message": str, "corrupted_at": str | None}
    """
    logs = []
    with db.get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """SELECT transaction_id, timestamp, action_type, user_role, related_user_id,
                      previous_log_hash, current_log_hash, details
               FROM audit_logs ORDER BY id ASC"""
        )
        for row in cur.fetchall():
            logs.append({
                "transaction_id": row[0],
                "timestamp": str(row[1]) if row[1] else "",
                "action_type": row[2],
                "user_role": row[3],
                "related_user_id": row[4],
                "previous_log_hash": row[5],
                "current_log_hash": row[6],
                "details": row[7],
            })

    if not logs:
        return {"valid": True, "message": "No logs to verify", "corrupted_at": None}

    prev_hash = None
    for i, log in enumerate(logs):
        import json
        d = log.get("details")
        if isinstance(d, dict):
            details_str = json.dumps(d, sort_keys=True)
        else:
            details_str = str(d) if d else "{}"
        expected_hash = _compute_log_hash(
            transaction_id=log["transaction_id"],
            timestamp=log["timestamp"],
            action_type=log["action_type"],
            user_role=log.get("user_role"),
            related_user_id=log.get("related_user_id"),
            previous_log_hash=log.get("previous_log_hash"),
            details=details_str or "{}",
        )
        if expected_hash != log["current_log_hash"]:
            return {
                "valid": False,
                "message": "Hash mismatch - tampering detected",
                "corrupted_at": log["transaction_id"],
            }
        if log["previous_log_hash"] != prev_hash:
            return {
                "valid": False,
                "message": "Chain link broken - previous hash mismatch",
                "corrupted_at": log["transaction_id"],
            }
        prev_hash = log["current_log_hash"]

    return {"valid": True, "message": "Audit chain integrity verified", "corrupted_at": None}
