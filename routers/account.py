from fastapi import APIRouter, Depends, HTTPException, status
from models.account import AccountCreate
from models.custom import CustomUser
from repositories.account import (
    create_account, 
    get_account_by_id, 
    get_my_accounts,
    remove_account
    )
from auth.user import get_current_user
from dependencies.exceptions import MontantInvalideError, SoldeInsuffisantError
from models.transaction import OperationRequest
from repositories.transaction import get_transactions
from services import operations

router = APIRouter(
    tags=["Account Management"],
    prefix="/accounts"
)

def get_own_account_or_raise(account_id: int, current_user: CustomUser):
    """404 si le compte n'existe pas, 403 s'il appartient à quelqu'un d'autre."""
    account = get_account_by_id(account_id)
    if account is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    if account.user_id != current_user.user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only access your own accounts.")
    return account


@router.post("/create")
def create_account_endpoint(account: AccountCreate, current_user: CustomUser = Depends(get_current_user)):
    """
    Choose 'savings' or 'checking' as account_type when creating an account."""
    if account.user_id != current_user.user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only create accounts for yourself.")
    
    new_account = create_account(account)
    return {"message": "Account created successfully", "data": new_account}

@router.get("/all")
def get_my_accounts_endpoints(current_user: CustomUser = Depends(get_current_user)):
    accounts = get_my_accounts(current_user.user_id)
    return {"message": "Account list", "data": accounts}


@router.get("/{account_id}")
def get_account_by_id_endpoint(account_id: int, current_user: CustomUser = Depends(get_current_user)):
    account = get_own_account_or_raise(account_id, current_user)
    return {"message": "Account retrieved successfully", "data": account}


@router.delete("/{account_id}")
def remove_user_account(account_id: int, current_user: CustomUser = Depends(get_current_user)):
    get_own_account_or_raise(account_id, current_user)
    remove_account(current_user.user_id, account_id)

    return {"message": "Account delete successfully", "data": None}


@router.post("/{account_id}/deposit")
def deposit_endpoint(account_id: int, operation: OperationRequest, current_user: CustomUser = Depends(get_current_user)):
    get_own_account_or_raise(account_id, current_user)
    try:
        compte = operations.deposer(account_id, operation.amount)
    except MontantInvalideError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    return {"message": "Deposit successful", "data": {"account_id": account_id, "balance": compte.solde}}


@router.post("/{account_id}/withdraw")
def withdraw_endpoint(account_id: int, operation: OperationRequest, current_user: CustomUser = Depends(get_current_user)):
    get_own_account_or_raise(account_id, current_user)
    try:
        compte = operations.retirer(account_id, operation.amount)
    except (MontantInvalideError, SoldeInsuffisantError) as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    return {"message": "Withdrawal successful", "data": {"account_id": account_id, "balance": compte.solde}}


@router.get("/{account_id}/transactions")
def get_transactions_endpoint(account_id: int, current_user: CustomUser = Depends(get_current_user)):
    get_own_account_or_raise(account_id, current_user)
    return {"message": "Transaction list", "data": get_transactions(account_id)}
