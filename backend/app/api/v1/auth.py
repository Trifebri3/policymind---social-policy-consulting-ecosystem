"""Database-backed Authentication API endpoints for POLICYMIND."""

import hashlib
import hmac
import secrets
from typing import Any

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import UserRecord
from app.schemas.nlp.document import ErrorResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])


def hash_password(password: str, salt: str | None = None) -> str:
    actual_salt = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), actual_salt.encode("utf-8"), 120_000)
    return f"pbkdf2_sha256${actual_salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        scheme, salt, hex_digest = stored_hash.split("$", 2)
        if scheme != "pbkdf2_sha256":
            return False
        candidate = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000).hex()
        return hmac.compare_digest(candidate, hex_digest)
    except ValueError:
        return False


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=1)


@router.post("/login", summary="Authenticate user against MySQL users table")
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> Any:
    user = db.query(UserRecord).filter(UserRecord.email == payload.email.lower().strip()).first()
    if user is None or not user.is_active or not verify_password(payload.password, user.password_hash):
        return JSONResponse(
            status_code=401,
            content=ErrorResponse(
                error_code="INVALID_CREDENTIALS",
                detail="Email atau password salah.",
            ).model_dump(),
        )

    return {
        "id": user.user_id,
        "email": user.email,
        "full_name": user.full_name,
        "roles": user.roles_json,
        "permissions": user.permissions_json,
        "organization": {
            "id": user.organization_id,
            "name": user.organization_name,
            "tenant_id": user.tenant_id,
        },
        "auth_source": "backend",
    }


@router.post("/logout", summary="Sign out current session")
def logout() -> dict[str, str]:
    return {"status": "logged_out"}
