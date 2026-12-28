import hashlib
import hmac
import json
import logging
import os
import secrets
from pathlib import Path

from fastapi import HTTPException, Request
from pydantic import BaseModel

logger = logging.getLogger(__name__)

PASSWORD_HASH_ITERATIONS = 600_000
SESSION_MAX_AGE = 8 * 60 * 60

SESSION_SECRET_CONFIGURED = bool(os.environ.get("SESSION_SECRET"))
SESSION_SECRET = os.environ.get("SESSION_SECRET") or secrets.token_urlsafe(32)
if SESSION_SECRET_CONFIGURED and len(SESSION_SECRET) < 32:
    raise RuntimeError("SESSION_SECRET must contain at least 32 characters")
if not SESSION_SECRET_CONFIGURED:
    logger.warning("SESSION_SECRET is unset; teacher login is disabled")

SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "true").lower() not in {
    "false",
    "0",
    "no",
}


class LoginRequest(BaseModel):
    username: str
    password: str


def hash_password(password: str) -> str:
    if not password:
        raise ValueError("Teacher password cannot be empty")
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_HASH_ITERATIONS
    )
    return f"pbkdf2_sha256${PASSWORD_HASH_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, password_hash: str) -> bool:
    if not password:
        return False
    algorithm, iterations, salt_hex, digest_hex = password_hash.split("$", 3)
    if algorithm != "pbkdf2_sha256" or int(iterations) != PASSWORD_HASH_ITERATIONS:
        raise ValueError("Unsupported teacher password hash")

    salt = bytes.fromhex(salt_hex)
    expected_digest = bytes.fromhex(digest_hex)
    if len(salt) != 16 or len(expected_digest) != 32:
        raise ValueError("Invalid teacher password hash")
    actual_digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_HASH_ITERATIONS
    )
    return hmac.compare_digest(actual_digest, expected_digest)


def _validate_password_hash(password_hash: str) -> bool:
    try:
        algorithm, iterations, salt_hex, digest_hex = password_hash.split("$", 3)
        salt = bytes.fromhex(salt_hex)
        digest = bytes.fromhex(digest_hex)
    except (ValueError, TypeError):
        return False
    return (
        algorithm == "pbkdf2_sha256"
        and iterations == str(PASSWORD_HASH_ITERATIONS)
        and len(salt) == 16
        and len(digest) == 32
    )


def _teachers_file() -> Path:
    configured_path = os.environ.get("TEACHERS_FILE")
    if configured_path:
        return Path(configured_path)
    return Path(__file__).with_name("teachers.json")


def load_teacher_hashes() -> dict[str, str]:
    path = _teachers_file()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=503,
            detail="Teacher login is not configured. Add server-side teacher credentials.",
        ) from exc
    except json.JSONDecodeError as exc:
        logger.exception("Teacher credential file contains invalid JSON")
        raise HTTPException(
            status_code=503, detail="Teacher login configuration is invalid."
        ) from exc

    teachers = data.get("teachers") if isinstance(data, dict) else None
    if not isinstance(teachers, list):
        logger.error("Teacher credential file must contain a 'teachers' list")
        raise HTTPException(
            status_code=503, detail="Teacher login configuration is invalid."
        )

    credentials: dict[str, str] = {}
    for teacher in teachers:
        if not isinstance(teacher, dict):
            raise HTTPException(
                status_code=503, detail="Teacher login configuration is invalid."
            )
        username = teacher.get("username")
        password_hash = teacher.get("password_hash")
        if not isinstance(username, str) or not username.strip():
            raise HTTPException(
                status_code=503, detail="Teacher login configuration is invalid."
            )
        if not isinstance(password_hash, str):
            raise HTTPException(
                status_code=503, detail="Teacher login configuration is invalid."
            )
        if not _validate_password_hash(password_hash):
            logger.error("Invalid password hash configured for teacher %s", username)
            raise HTTPException(
                status_code=503, detail="Teacher login configuration is invalid."
            )
        if username in credentials:
            logger.error("Duplicate teacher username configured: %s", username)
            raise HTTPException(
                status_code=503, detail="Teacher login configuration is invalid."
            )
        credentials[username] = password_hash

    return credentials


def authenticate_teacher(username: str, password: str) -> bool:
    credentials = load_teacher_hashes()
    password_hash = credentials.get(username)
    if password_hash is None:
        hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            b"teacher-auth-dummy-salt",
            PASSWORD_HASH_ITERATIONS,
        )
        return False
    return verify_password(password, password_hash)


def require_teacher(request: Request) -> str:
    if not SESSION_SECRET_CONFIGURED:
        raise HTTPException(
            status_code=503,
            detail="Teacher login is not configured. Set SESSION_SECRET first.",
        )
    username = request.session.get("teacher")
    if not isinstance(username, str):
        raise HTTPException(status_code=401, detail="Teacher login required.")
    if username not in load_teacher_hashes():
        request.session.clear()
        raise HTTPException(status_code=401, detail="Teacher login required.")
    return username
