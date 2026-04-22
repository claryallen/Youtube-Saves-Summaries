import secrets

from fastapi import Header, HTTPException, status

from app.db import DATA_DIR

TOKEN_PATH = DATA_DIR / ".api_token"


def get_or_create_token() -> str:
    if not TOKEN_PATH.exists():
        # hex chars only (0-9, a-f) — iOS autocorrect can't mangle
        # capital O ↔ digit 0 or change letter case in this charset
        token = secrets.token_hex(24)
        TOKEN_PATH.write_text(token)
        try:
            TOKEN_PATH.chmod(0o600)
        except OSError:
            pass
    return TOKEN_PATH.read_text().strip()


def require_bearer_token(authorization: str = Header(default="")) -> None:
    expected = get_or_create_token()
    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer token",
        )
    provided = authorization[len("Bearer "):].strip()
    if not secrets.compare_digest(provided, expected):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid token",
        )
