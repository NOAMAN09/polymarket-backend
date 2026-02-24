
import duckdb
from contextlib import contextmanager
from app.core.logging import logger
from app.core.config import settings

DB_PATH = "prediction.duckdb"

@contextmanager
def get_db():
    conn = duckdb.connect(DB_PATH)
    try:
        yield conn
    finally:
        conn.close()

def init_db():
    with get_db() as conn:
        # 1. users
        conn.execute("""
        CREATE SEQUENCE IF NOT EXISTS user_id_seq;
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY DEFAULT nextval('user_id_seq'),
            email VARCHAR UNIQUE,
            username VARCHAR UNIQUE,
            password_hash VARCHAR,
            wallet_address VARCHAR,
            avatar VARCHAR,
            privy_did VARCHAR UNIQUE,
            privy_wallet_id VARCHAR,
            is_active BOOLEAN DEFAULT TRUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)

        # 1.1 signers
        conn.execute("""
        CREATE SEQUENCE IF NOT EXISTS signer_id_seq;
        CREATE TABLE IF NOT EXISTS signers (
            id INTEGER PRIMARY KEY DEFAULT nextval('signer_id_seq'),
            user_id INTEGER,
            public_key VARCHAR NOT NULL,
            type VARCHAR,
            permissions VARCHAR,
            status VARCHAR DEFAULT 'ACTIVE',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
        """)

        # 2. markets
        conn.execute(f"""
        CREATE SEQUENCE IF NOT EXISTS market_id_seq;
        CREATE TABLE IF NOT EXISTS markets (
            id INTEGER PRIMARY KEY DEFAULT nextval('market_id_seq'),
            title VARCHAR NOT NULL,
            description TEXT,
            category VARCHAR,
            yes_price DOUBLE DEFAULT {settings.DEFAULT_MARKET_PRICE},
            no_price DOUBLE DEFAULT {settings.DEFAULT_MARKET_PRICE},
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

        # 13. swipe_events (for recommendation engine)
        conn.execute("""
        CREATE SEQUENCE IF NOT EXISTS swipe_event_id_seq;
        CREATE TABLE IF NOT EXISTS swipe_events (
            id INTEGER PRIMARY KEY DEFAULT nextval('swipe_event_id_seq'),
            user_id INTEGER,
            market_id INTEGER,
            direction VARCHAR,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (market_id) REFERENCES markets(id)
        );
        """)

        # 14. recommendation_cache
        conn.execute("""
        CREATE SEQUENCE IF NOT EXISTS rec_cache_id_seq;
        CREATE TABLE IF NOT EXISTS recommendation_cache (
            id INTEGER PRIMARY KEY DEFAULT nextval('rec_cache_id_seq'),
            user_id INTEGER,
            market_ids JSON,
            scores JSON,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
        """)

        # 15. follows
        conn.execute("""
        CREATE SEQUENCE IF NOT EXISTS follow_id_seq;
        CREATE TABLE IF NOT EXISTS follows (
            id INTEGER PRIMARY KEY DEFAULT nextval('follow_id_seq'),
            follower_id INTEGER NOT NULL,
            following_id INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (follower_id) REFERENCES users(id),
            FOREIGN KEY (following_id) REFERENCES users(id)
        );
        """)

        # 16. activities
        conn.execute("""
        CREATE SEQUENCE IF NOT EXISTS activity_id_seq;
        CREATE TABLE IF NOT EXISTS activities (
            id INTEGER PRIMARY KEY DEFAULT nextval('activity_id_seq'),
            user_id INTEGER NOT NULL,
            activity_type VARCHAR NOT NULL,
            entity_type VARCHAR,
            entity_id INTEGER,
            metadata JSON,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
        """)

        # 17. user_blocks
        conn.execute("""
        CREATE SEQUENCE IF NOT EXISTS block_id_seq;
        CREATE TABLE IF NOT EXISTS user_blocks (
            id INTEGER PRIMARY KEY DEFAULT nextval('block_id_seq'),
            blocker_id INTEGER NOT NULL,
            blocked_id INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (blocker_id) REFERENCES users(id),
            FOREIGN KEY (blocked_id) REFERENCES users(id)
        );
        """)

        # 18. reports
        conn.execute("""
        CREATE SEQUENCE IF NOT EXISTS report_id_seq;
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY DEFAULT nextval('report_id_seq'),
            reporter_id INTEGER NOT NULL,
            reported_user_id INTEGER,
            content_type VARCHAR NOT NULL,
            content_id INTEGER NOT NULL,
            reason VARCHAR NOT NULL,
            description TEXT,
            status VARCHAR DEFAULT 'pending',
            resolved_by INTEGER,
            resolved_at TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (reporter_id) REFERENCES users(id)
        );
        """)

        # Migrate existing tables if needed
        try:
            conn.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS is_active BOOLEAN DEFAULT TRUE")
        except Exception:
            pass
        try:
            conn.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS privy_wallet_id VARCHAR")
        except Exception:
            pass

        # Profile columns on users table
        for col_sql in [
            "ALTER TABLE users ADD COLUMN IF NOT EXISTS display_name VARCHAR",
            "ALTER TABLE users ADD COLUMN IF NOT EXISTS bio TEXT",
            "ALTER TABLE users ADD COLUMN IF NOT EXISTS profile_image_url VARCHAR",
            "ALTER TABLE users ADD COLUMN IF NOT EXISTS profile_visibility VARCHAR DEFAULT 'public'",
        ]:
            try:
                conn.execute(col_sql)
            except Exception:
                pass

    logger.info("Database initialized successfully.")
