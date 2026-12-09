from datetime import datetime

from dependencies.database import get_db_connection
from models.transaction import Transaction, TransactionType


def insert_transaction(conn, account_id: int, transaction_type: TransactionType, amount, balance_after) -> int:
    """Enregistre une ligne du journal. Utilise la connexion (et donc la transaction SQL) du service."""
    cursor = conn.execute(
        "INSERT INTO transactions (account_id, transaction_type, amount, balance_after, created_at) "
        "VALUES (?, ?, ?, ?, ?)",
        (account_id, transaction_type.value, f"{amount:.2f}", f"{balance_after:.2f}", str(datetime.now())),
    )
    return cursor.lastrowid


def get_transactions(account_id: int) -> list[Transaction]:
    conn = get_db_connection()
    rows = conn.execute(
        "SELECT * FROM transactions WHERE account_id = ? ORDER BY transaction_id", (account_id,)
    ).fetchall()
    conn.close()
    return [Transaction(**row) for row in rows]


def total_debits_du_jour(conn, account_id: int):
    """Somme des retraits + virements sortants d'aujourd'hui sur ce compte (extension E2)."""
    from datetime import date
    from decimal import Decimal

    rows = conn.execute(
        "SELECT amount FROM transactions WHERE account_id = ? "
        "AND transaction_type IN ('withdrawal', 'transfer_out') AND substr(created_at, 1, 10) = ?",
        (account_id, date.today().isoformat()),
    ).fetchall()
    return sum((Decimal(row["amount"]) for row in rows), Decimal("0"))
