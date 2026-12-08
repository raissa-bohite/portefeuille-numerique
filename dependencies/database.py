import os
from sqlite3 import connect, Connection

def get_db_connection() -> Connection:
    # Les tests pointent DATABASE_PATH vers une base temporaire.
    conn = connect(os.getenv("DATABASE_PATH", "wallet.db"))
    conn.row_factory = lambda cursor, row: {col[0]: row[idx] for idx, col in enumerate(cursor.description)}
    return conn

def initialize_database():
    conn = get_db_connection()
    cursor = conn.cursor()

    # Create users table
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            hashed_password TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT
        )
        """
    )

    # Create accounts table
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS accounts (
            account_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            account_type TEXT NOT NULL,
            currency TEXT NOT NULL DEFAULT 'XOF',
            balance TEXT NOT NULL DEFAULT '0',  -- texte exact, relu en Decimal (REAL = float = arrondis)
            created_at TEXT NOT NULL,
            updated_at TEXT,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        )
        """
    )

    # Create transactions table (montants en TEXT pour la même raison que balance)
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS transactions (
            transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
            account_id INTEGER NOT NULL,
            transaction_type TEXT NOT NULL
                CHECK(transaction_type IN ('deposit', 'withdrawal', 'transfer_in', 'transfer_out')),
            amount TEXT NOT NULL,
            balance_after TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (account_id) REFERENCES accounts (account_id)
        )
        """
    )

    conn.commit()
    conn.close()