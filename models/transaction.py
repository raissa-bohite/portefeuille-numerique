from datetime import datetime
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, Field


class TransactionType(str, Enum):
    DEPOSIT = "deposit"
    WITHDRAWAL = "withdrawal"
    TRANSFER_IN = "transfer_in"
    TRANSFER_OUT = "transfer_out"


class OperationRequest(BaseModel):
    """Corps de la requête d'un dépôt ou d'un retrait.

    Pydantic vérifie la FORME (un nombre, 2 décimales max).
    La RÈGLE (montant > 0, découvert...) est vérifiée par models/comptes.py.
    """
    amount: Decimal = Field(..., decimal_places=2, description="Montant de l'opération")


class Transaction(BaseModel):
    transaction_id: int
    account_id: int
    transaction_type: TransactionType
    amount: Decimal
    balance_after: Decimal
    created_at: datetime


class TransferRequest(BaseModel):
    """Corps de la requête d'un virement vers un autre compte (le mien ou celui d'un autre client)."""
    target_account_id: int
    amount: Decimal = Field(..., decimal_places=2, description="Montant dans la devise du compte source")
