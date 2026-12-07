from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum

class AccountType(str, Enum):
    SAVINGS = "savings"
    CHECKING = "checking"

class AccountCreate(BaseModel):
    user_id: int
    account_type: AccountType = AccountType.SAVINGS
    balance: float = Field(..., ge=0, description="Initial balance of the account")


class Account(BaseModel):
    account_id: int
    user_id: int
    account_type: AccountType
    balance: float
    created_at: datetime

    class Config:
        # orm_mode = True
        from_attributes = True


class SavingsAccount(Account):
    interest_rate: float

    class Config:
        # orm_mode = True
        from_attributes = True

class CheckingAccount(Account):
    overdraft_limit: float

    class Config:
        # orm_mode = True
        from_attributes = True