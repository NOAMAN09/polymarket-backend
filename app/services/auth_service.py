from typing import Optional, Dict, Any
from app.core import security
from app.core.config import settings
from app.core.exceptions import AuthenticationError, DuplicateError, NotFoundError
from app.core.logging import logger
from app.core.privy_auth import verify_privy_token
from app.database import get_db
from app.repositories.user_repo import UserRepository
from app.repositories.wallet_repo import WalletRepository
from datetime import datetime, timedelta


def get_current_user_from_token(auth_token: str) -> Dict[str, Any]:
    """Resolve a user from either a Privy token or internal JWT."""
    # 1. Try Privy token
    privy_user_id = None
    try:
        claims = verify_privy_token(auth_token)
        privy_user_id = claims.get("sub")
    except Exception:
        pass

    with get_db() as conn:
        user_repo = UserRepository(conn)

        if privy_user_id:
            user = user_repo.find_by_privy_did(privy_user_id)
            if not user:
                raise NotFoundError("User not registered. Call /auth/privy/register first.")
            return user

        # 2. Fallback: Internal JWT
        try:
            payload = security.verify_token(auth_token)
            subject: str = payload.get("sub")
            if subject is None:
                raise AuthenticationError("Invalid token")

            # subject can be user_id (int) or username (str)
            user = None
            try:
                user = user_repo.find_by_id(int(subject))
            except (ValueError, TypeError):
                user = user_repo.find_by_username(subject)

            if not user:
                raise AuthenticationError("User not found")
            return user
        except AuthenticationError:
            raise
        except Exception:
            raise AuthenticationError()


def signup(
    email: str,
    username: str,
    password: str,
    signer=None,
) -> Dict[str, Any]:
    privy_did = f"did:privy:{username}"

    with get_db() as conn:
        user_repo = UserRepository(conn)
        wallet_repo = WalletRepository(conn)

        if user_repo.exists_by_email_or_username(email, username):
            raise DuplicateError("Email or Username already registered")

        hashed_pw = security.get_password_hash(password)
        user_id = user_repo.create(email, username, hashed_pw, privy_did)

        if signer:
            user_repo.add_signer(user_id, signer.public_key, signer.type, signer.permissions)
            user_repo.update_wallet_address(user_id, signer.public_key)

        wallet_repo.create_wallet(user_id, settings.INITIAL_WALLET_BALANCE)

        access_token = security.create_access_token(subject=user_id)
        refresh_token = security.create_refresh_token(subject=user_id)

        expires_at = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        conn.execute(
            "INSERT INTO refresh_tokens (user_id, token_hash, expires_at) VALUES (?, ?, ?)",
            [user_id, refresh_token, expires_at.isoformat()],
        )

        return {
            "user": {
                "id": user_id,
                "email": email,
                "username": username,
                "wallet_address": signer.public_key if signer else None,
            },
            "token": access_token,
            "refreshToken": refresh_token,
        }


def login(email: str, password: str) -> Dict[str, Any]:
    with get_db() as conn:
        user_repo = UserRepository(conn)
        user = user_repo.find_by_email(email)

        if not user:
            raise AuthenticationError("Incorrect email or password")

        if not security.verify_password(password, user["password_hash"]):
            raise AuthenticationError("Incorrect email or password")

        user_id = user["id"]
        access_token = security.create_access_token(subject=user_id)
        refresh_token = security.create_refresh_token(subject=user_id)

        expires_at = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        conn.execute(
            "INSERT INTO refresh_tokens (user_id, token_hash, expires_at) VALUES (?, ?, ?)",
            [user_id, refresh_token, expires_at.isoformat()],
        )

        return {
            "user": {
                "id": user_id,
                "email": user["email"],
                "username": user["username"],
                "wallet_address": user["wallet_address"],
                "privy_did": user["privy_did"],
            },
            "token": access_token,
            "refreshToken": refresh_token,
        }


def refresh_token(token: str) -> Dict[str, Any]:
    """Verify refresh JWT, rotate tokens, return new pair."""
    try:
        payload = security.verify_token(token)
    except Exception:
        raise AuthenticationError("Invalid refresh token")

    if payload.get("type") != "refresh":
        raise AuthenticationError("Invalid token type")

    user_id = payload.get("sub")
    if user_id is None:
        raise AuthenticationError("Invalid refresh token")

    with get_db() as conn:
        # Verify token exists in DB
        row = conn.execute(
            "SELECT id FROM refresh_tokens WHERE token_hash = ? AND user_id = ?",
            [token, int(user_id)],
        ).fetchone()
        if not row:
            raise AuthenticationError("Refresh token not found")

        # Delete old token
        conn.execute("DELETE FROM refresh_tokens WHERE token_hash = ?", [token])

        # Issue new pair
        new_access = security.create_access_token(subject=user_id)
        new_refresh = security.create_refresh_token(subject=user_id)

        expires_at = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        conn.execute(
            "INSERT INTO refresh_tokens (user_id, token_hash, expires_at) VALUES (?, ?, ?)",
            [int(user_id), new_refresh, expires_at.isoformat()],
        )

        user_repo = UserRepository(conn)
        user = user_repo.find_by_id(int(user_id))

    return {
        "token": new_access,
        "refresh_token": new_refresh,
        "user": {
            "id": user["id"],
            "email": user["email"],
            "username": user["username"],
            "wallet_address": user.get("wallet_address"),
        },
    }


def logout(token: str) -> None:
    """Delete the refresh token from DB."""
    with get_db() as conn:
        conn.execute("DELETE FROM refresh_tokens WHERE token_hash = ?", [token])


def register_privy_user(auth_token: str, username: str, email: Optional[str]) -> Dict[str, Any]:
    try:
        claims = verify_privy_token(auth_token)
        privy_did = claims["sub"]
    except Exception as e:
        raise AuthenticationError(f"Invalid Privy Token: {e}")

    with get_db() as conn:
        user_repo = UserRepository(conn)

        if user_repo.exists_by_username(username):
            raise DuplicateError("Username taken")

        existing = user_repo.find_by_privy_did(privy_did)
        if existing:
            return {"message": "User already registered", "user_id": existing["id"]}

        dummy_pw = security.get_password_hash(
            security.create_access_token({"sub": privy_did})
        )
        user_id = user_repo.create(email, username, dummy_pw, privy_did)

    return {"user_id": user_id, "username": username}


def add_signer(user_id: int, public_key: str, signer_type: str, permissions: Optional[str]) -> Dict[str, Any]:
    with get_db() as conn:
        user_repo = UserRepository(conn)
        existing = user_repo.find_signer(user_id, public_key)
        if existing:
            return {"message": "Signer already exists", "id": existing["id"]}
        user_repo.add_signer(user_id, public_key, signer_type, permissions)
        return {"message": "Signer added"}


def get_signers(user_id: int):
    with get_db() as conn:
        user_repo = UserRepository(conn)
        return {"items": user_repo.list_signers(user_id)}
