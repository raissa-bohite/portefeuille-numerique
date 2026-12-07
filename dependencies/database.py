from sqlite3 import connect, Connection

def get_db_connection() -> Connection:
    conn = connect("wallet.db")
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
            balance REAL NOT NULL DEFAULT 0.0,
            created_at TEXT NOT NULL,
            updated_at TEXT,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        )
        """
    )

    # # Create transactions table
    # cursor.execute(
    #     """
    #     CREATE TABLE IF NOT EXISTS transactions (
    #         transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
    #         wallet_id INTEGER NOT NULL,
    #         amount REAL NOT NULL,
    #         transaction_type TEXT NOT NULL CHECK(transaction_type IN ('credit', 'debit')),
    #         created_at TEXT NOT NULL,
    #         FOREIGN KEY (wallet_id) REFERENCES wallets (wallet_id)
    #     )
    #     """
    # )

    conn.commit()
    conn.close()