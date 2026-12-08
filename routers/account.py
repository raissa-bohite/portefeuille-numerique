from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import HTMLResponse
from jinja2 import Environment, FileSystemLoader, select_autoescape
from models.account import AccountCreate
from models.custom import CustomUser
from repositories.account import (
    create_account, 
    get_account_by_id, 
    get_my_accounts,
    remove_account
    )
from auth.user import get_current_user
from dependencies.exceptions import (
    DeviseInconnueError,
    MontantInvalideError,
    PlafondDepasseError,
    SoldeInsuffisantError,
)
from models.transaction import OperationRequest, TransferRequest
from repositories.transaction import get_transactions
from services import operations

# autoescape : tout texte inséré dans le HTML est échappé (protection contre l'injection de HTML/JS)
templates = Environment(loader=FileSystemLoader(Path(__file__).parent), autoescape=select_autoescape(["html"]))

LIBELLES = {
    "deposit": "Dépôt",
    "withdrawal": "Retrait",
    "transfer_in": "Virement reçu",
    "transfer_out": "Virement émis",
}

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
    except (MontantInvalideError, SoldeInsuffisantError, PlafondDepasseError) as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    return {"message": "Withdrawal successful", "data": {"account_id": account_id, "balance": compte.solde}}


@router.get("/{account_id}/transactions")
def get_transactions_endpoint(account_id: int, current_user: CustomUser = Depends(get_current_user)):
    get_own_account_or_raise(account_id, current_user)
    return {"message": "Transaction list", "data": get_transactions(account_id)}


@router.post("/{account_id}/transfer")
def transfer_endpoint(account_id: int, transfer: TransferRequest, current_user: CustomUser = Depends(get_current_user)):
    get_own_account_or_raise(account_id, current_user)  # on ne vire que DEPUIS un compte à soi
    if get_account_by_id(transfer.target_account_id) is None:  # mais VERS n'importe quel compte existant
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target account not found")
    if transfer.target_account_id == account_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot transfer to the same account")
    try:
        source, cible, montant_credite = operations.virer(account_id, transfer.target_account_id, transfer.amount)
    except (MontantInvalideError, SoldeInsuffisantError, PlafondDepasseError, DeviseInconnueError) as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    return {
        "message": "Transfer successful",
        "data": {"account_id": account_id, "balance": source.solde, "amount_credited": montant_credite},
    }


@router.get("/{account_id}/statement", response_class=HTMLResponse)
def statement_endpoint(account_id: int, current_user: CustomUser = Depends(get_current_user)):
    """Relevé du compte en HTML (Jinja2)."""
    compte = get_own_account_or_raise(account_id, current_user)
    return templates.get_template("releve.html").render(
        compte=compte,
        titulaire=current_user.username,
        transactions=get_transactions(account_id),
        libelles=LIBELLES,
    )
