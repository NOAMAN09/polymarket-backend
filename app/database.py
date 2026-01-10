
import duckdb
import os
from contextlib import contextmanager

DB_PATH = "prediction.duckdb"

class Database:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Database, cls).__new__(cls)
            cls._instance.connection = duckdb.connect(DB_PATH)
        return cls._instance

    def get_connection(self):
        return self.connection

# Singleton instance
db = Database()

@contextmanager
def get_db():
    conn = db.get_connection()
    try:
        yield conn
    finally:
        pass

def init_db():
    conn = db.get_connection()
    # 1. users
    conn.execute("""
    CREATE SEQUENCE IF NOT EXISTS user_id_seq;
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY DEFAULT nextval('user_id_seq'),
        email VARCHAR UNIQUE, -- Made optional/unique if using pure Privy
        username VARCHAR UNIQUE,
        password_hash VARCHAR, -- Optional if Privy-only
        wallet_address VARCHAR, 
        avatar VARCHAR,
        privy_did VARCHAR UNIQUE, -- [NEW] Link to Privy User
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # 1.1 signers [NEW]
    conn.execute("""
    CREATE SEQUENCE IF NOT EXISTS signer_id_seq;
    CREATE TABLE IF NOT EXISTS signers (
        id INTEGER PRIMARY KEY DEFAULT nextval('signer_id_seq'),
        user_id INTEGER,
        public_key VARCHAR NOT NULL,
        type VARCHAR, -- 'SOLANA', 'ETHEREUM'
        permissions VARCHAR, -- JSON or Comma-separated
        status VARCHAR DEFAULT 'ACTIVE',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    );
    """)

    # 2. markets
    conn.execute("""
    CREATE SEQUENCE IF NOT EXISTS market_id_seq;
    CREATE TABLE IF NOT EXISTS markets (
        id INTEGER PRIMARY KEY DEFAULT nextval('market_id_seq'),
        title VARCHAR NOT NULL,
        description TEXT,
        category VARCHAR,
        yes_price DOUBLE DEFAULT 0.5,
        no_price DOUBLE DEFAULT 0.5,
        volume DOUBLE DEFAULT 0,
        liquidity DOUBLE DEFAULT 0,
        start_date TIMESTAMP,
        end_date TIMESTAMP,
        is_verified BOOLEAN DEFAULT FALSE,
        is_resolved BOOLEAN DEFAULT FALSE,
        resolution_outcome VARCHAR,
        creator_id INTEGER,
        FOREIGN KEY (creator_id) REFERENCES users(id)
    );
    """)

    # 3. orders
    conn.execute("""
    CREATE SEQUENCE IF NOT EXISTS order_id_seq;
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY DEFAULT nextval('order_id_seq'),
        user_id INTEGER,
        market_id INTEGER,
        outcome VARCHAR,
        amount DOUBLE,
        price DOUBLE,
        shares DOUBLE,
        status VARCHAR,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id),
        FOREIGN KEY (market_id) REFERENCES markets(id)
    );
    """)

    # 4. positions
    conn.execute("""
    CREATE SEQUENCE IF NOT EXISTS position_id_seq;
    CREATE TABLE IF NOT EXISTS positions (
        id INTEGER PRIMARY KEY DEFAULT nextval('position_id_seq'),
        user_id INTEGER,
        market_id INTEGER,
        outcome VARCHAR,
        shares DOUBLE,
        avg_price DOUBLE,
        status VARCHAR,
        FOREIGN KEY (user_id) REFERENCES users(id),
        FOREIGN KEY (market_id) REFERENCES markets(id)
    );
    """)

    # 5. wallets
    conn.execute("""
    CREATE SEQUENCE IF NOT EXISTS wallet_id_seq;
    CREATE TABLE IF NOT EXISTS wallets (
        id INTEGER PRIMARY KEY DEFAULT nextval('wallet_id_seq'),
        user_id INTEGER,
        total_balance DOUBLE DEFAULT 0,
        available_balance DOUBLE DEFAULT 0,
        locked_balance DOUBLE DEFAULT 0,
        currency VARCHAR DEFAULT 'USD',
        FOREIGN KEY (user_id) REFERENCES users(id)
    );
    """)

    # 6. transactions
    conn.execute("""
    CREATE SEQUENCE IF NOT EXISTS transaction_id_seq;
    CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY DEFAULT nextval('transaction_id_seq'),
        user_id INTEGER,
        type VARCHAR,
        amount DOUBLE,
        status VARCHAR,
        market_id INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    );
    """)

    # 7. comments
    conn.execute("""
    CREATE SEQUENCE IF NOT EXISTS comment_id_seq;
    CREATE TABLE IF NOT EXISTS comments (
        id INTEGER PRIMARY KEY DEFAULT nextval('comment_id_seq'),
        market_id INTEGER,
        user_id INTEGER,
        message TEXT,
        parent_id INTEGER,
        likes_count INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (market_id) REFERENCES markets(id),
        FOREIGN KEY (user_id) REFERENCES users(id)
    );
    """)

    # 8. comment_likes
    conn.execute("""
    CREATE SEQUENCE IF NOT EXISTS comment_like_id_seq;
    CREATE TABLE IF NOT EXISTS comment_likes (
        id INTEGER PRIMARY KEY DEFAULT nextval('comment_like_id_seq'),
        comment_id INTEGER,
        user_id INTEGER,
        FOREIGN KEY (comment_id) REFERENCES comments(id),
        FOREIGN KEY (user_id) REFERENCES users(id)
    );
    """)

    # 9. favorites
    conn.execute("""
    CREATE SEQUENCE IF NOT EXISTS favorite_id_seq;
    CREATE TABLE IF NOT EXISTS favorites (
        id INTEGER PRIMARY KEY DEFAULT nextval('favorite_id_seq'),
        user_id INTEGER,
        market_id INTEGER,
        FOREIGN KEY (user_id) REFERENCES users(id),
        FOREIGN KEY (market_id) REFERENCES markets(id)
    );
    """)

    # 10. notifications
    conn.execute("""
    CREATE SEQUENCE IF NOT EXISTS notif_id_seq;
    CREATE TABLE IF NOT EXISTS notifications (
        id INTEGER PRIMARY KEY DEFAULT nextval('notif_id_seq'),
        user_id INTEGER,
        type VARCHAR,
        title VARCHAR,
        message TEXT,
        is_read BOOLEAN DEFAULT FALSE,
        data JSON,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    );
    """)

    # 11. market_price_history
    conn.execute("""
    CREATE SEQUENCE IF NOT EXISTS history_id_seq;
    CREATE TABLE IF NOT EXISTS market_price_history (
        id INTEGER PRIMARY KEY DEFAULT nextval('history_id_seq'),
        market_id INTEGER,
        yes_price DOUBLE,
        no_price DOUBLE,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (market_id) REFERENCES markets(id)
    );
    """)

    # 12. refresh_tokens
    conn.execute("""
    CREATE SEQUENCE IF NOT EXISTS token_id_seq;
    CREATE TABLE IF NOT EXISTS refresh_tokens (
        id INTEGER PRIMARY KEY DEFAULT nextval('token_id_seq'),
        user_id INTEGER,
        token_hash VARCHAR,
        expires_at TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    );
    """)
    print("Database initialized successfully.")
