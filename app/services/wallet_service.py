from typing import Any, Dict
from app.core.exceptions import InsufficientFundsError, ValidationError
from app.core.logging import logger
from app.database import get_db
from app.repositories.wallet_repo import WalletRepository
from app.repositories.user_repo import UserRepository
from app.services.privy_client import privy_client


def get_balance(user_id: int) -> Dict[str, Any]:
    with get_db() as conn:
        repo = WalletRepository(conn)
        balance = repo.get_balance(user_id)
        if not balance:
            return {"total": 0, "available": 0, "locked": 0}
        return balance


def get_transactions(user_id: int) -> Dict[str, Any]:
    with get_db() as conn:
        repo = WalletRepository(conn)
        return {"items": repo.get_transactions(user_id)}


def deposit(user_id: int, amount: float) -> Dict[str, Any]:
    if amount <= 0:
        raise ValidationError("Deposit amount must be positive")
    with get_db() as conn:
        repo = WalletRepository(conn)
        repo.deposit(user_id, amount)
    return {"message": "Deposit successful", "amount": amount}


def withdraw(user_id: int, amount: float) -> Dict[str, Any]:
    if amount <= 0:
        raise ValidationError("Withdrawal amount must be positive")
    with get_db() as conn:
        repo = WalletRepository(conn)
        balance = repo.get_balance(user_id)
        if not balance or balance["available"] < amount:
            raise InsufficientFundsError()
        repo.withdraw(user_id, amount)
    return {"message": "Withdrawal successful"}


async def get_deposit_address(user_id: int, wallet_address: str | None) -> Dict[str, Any]:
    # Check existing address
    if wallet_address and wallet_address.startswith("0x"):
        return {"address": wallet_address}

    # Create via Privy
    try:
        wallet_data = await privy_client.create_wallet(chain_type="ethereum")
        address = wallet_data.get("address")
        wallet_id = wallet_data.get("id")

        with get_db() as conn:
            user_repo = UserRepository(conn)
            user_repo.update_wallet_address(user_id, address)
            user_repo.update_privy_wallet_id(user_id, wallet_id)

        return {"address": address}
    except Exception as e:
        logger.error(f"Error creating server wallet: {e}")
        raise ValidationError("Could not generate deposit address")
