from models.account import (
    Account, 
    AccountType, 
    SavingsAccount, 
    CheckingAccount, 
    AccountCreate,
    datetime
)
from dependencies.database import get_db_connection
from dependencies.helpers import OVERDRAFT_LIMIT, INTEREST_RATE


def create_account(account: AccountCreate) -> Account:
    conn = get_db_connection()
    cursor = conn.cursor()
    created_at = str(datetime.now())
    cursor.execute(
        "INSERT INTO accounts (user_id, account_type, currency, balance, created_at) VALUES (?, ?, ?, ?, ?)",
        (account.user_id, account.account_type.value, account.currency, f"{account.balance:.2f}", created_at),  # sqlite3 ne sait pas stocker un Decimal : on passe son texte exact
    )
    conn.commit()
    account_id = cursor.lastrowid
    conn.close()

    if account.account_type == AccountType.SAVINGS:
        savings_account = SavingsAccount(
            account_id=account_id,
            user_id=account.user_id,
            account_type=account.account_type,
            currency=account.currency,
            balance=account.balance,
            created_at=created_at,
            interest_rate=INTEREST_RATE
        )

        return savings_account
    
    elif account.account_type == AccountType.CHECKING:
        checking_account = CheckingAccount(
            account_id=account_id,
            user_id=account.user_id,
            account_type=account.account_type,
            currency=account.currency,
            balance=account.balance,
            created_at=created_at,
            overdraft_limit=OVERDRAFT_LIMIT
        )

        return checking_account


def get_account_by_id(account_id: int) -> Account | None:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM accounts WHERE account_id = ?", (account_id,))
    account_row = cursor.fetchone()
    conn.close()

    if account_row is None:
        return None

    account_type = account_row["account_type"]
    if account_type == AccountType.SAVINGS:
        savings_account = SavingsAccount(
            account_id=account_row["account_id"],
            user_id=account_row["user_id"],
            account_type=account_row["account_type"],
            currency=account_row["currency"],
                balance=account_row["balance"],
            created_at=account_row["created_at"],
            interest_rate=INTEREST_RATE
        )
        return savings_account
    
    elif account_type == AccountType.CHECKING:
        checking_account = CheckingAccount(
            account_id=account_row["account_id"],
            user_id=account_row["user_id"],
            account_type=account_row["account_type"],
            currency=account_row["currency"],
                balance=account_row["balance"],
            created_at=account_row["created_at"],
            overdraft_limit=OVERDRAFT_LIMIT
        )
        return checking_account

    return None

def get_my_accounts(user_id: int) -> list[Account]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM accounts WHERE user_id = ?", (user_id,))
    account_rows = cursor.fetchall()
    conn.close()

    accounts = []
    for account_row in account_rows:
        account_type = account_row["account_type"]
        if account_type == AccountType.SAVINGS:
            savings_account = SavingsAccount(
                account_id=account_row["account_id"],
                user_id=account_row["user_id"],
                account_type=account_row["account_type"],
                currency=account_row["currency"],
                balance=account_row["balance"],
                created_at=account_row["created_at"],
                interest_rate=INTEREST_RATE
            )
            accounts.append(savings_account)
        
        elif account_type == AccountType.CHECKING:
            checking_account = CheckingAccount(
                account_id=account_row["account_id"],
                user_id=account_row["user_id"],
                account_type=account_row["account_type"],
                currency=account_row["currency"],
                balance=account_row["balance"],
                created_at=account_row["created_at"],
                overdraft_limit=OVERDRAFT_LIMIT
            )
            accounts.append(checking_account)

    return accounts


def remove_account(user_id: int, account_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM accounts WHERE account_id = ? AND user_id = ?", (account_id, user_id))

    conn.commit()
    conn.close()

    deleted = cursor.rowcount > 0

    return deleted


# --- Fonctions utilisées par services/operations.py -------------------------
# Elles reçoivent la connexion en paramètre : le service ouvre UNE transaction SQL
# et toutes les lectures/écritures d'une opération passent par elle (tout ou rien).

def get_account_row(conn, account_id: int) -> dict | None:
    cursor = conn.execute("SELECT * FROM accounts WHERE account_id = ?", (account_id,))
    return cursor.fetchone()


def update_balance(conn, account_id: int, new_balance) -> None:
    conn.execute(
        "UPDATE accounts SET balance = ?, updated_at = ? WHERE account_id = ?",
        (f"{new_balance:.2f}", str(datetime.now()), account_id),
    )
