import sqlite3
import bcrypt

DB_FILE = "users.db"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE,
        phone TEXT UNIQUE,
        password TEXT,
        email_verified INTEGER DEFAULT 0,
        phone_verified INTEGER DEFAULT 0
    )
    """)
    conn.commit()
    conn.close()
def get_user_by_email_or_phone(identifier):
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row  # Enable dict-like access to rows
    c = conn.cursor()
    c.execute("""
    SELECT * FROM users WHERE email = ? OR phone = ?
    """, (identifier, identifier))
    user_row = c.fetchone()
    conn.close()
    if user_row:
        return dict(user_row)  # Convert sqlite3.Row to dict
    return None
def insert_user(email, phone, password):
    hashed_pw = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
    INSERT INTO users (email, phone, password) VALUES (?, ?, ?)
    """, (email, phone, hashed_pw))
    conn.commit()
    conn.close()

def verify_password(stored_hash, password):
    return bcrypt.checkpw(password.encode("utf-8"), stored_hash.encode("utf-8"))

def mark_email_verified(email):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("UPDATE users SET email_verified = 1 WHERE email = ?", (email,))
    conn.commit()
    conn.close()

def mark_phone_verified(phone):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("UPDATE users SET phone_verified = 1 WHERE phone = ?", (phone,))
    conn.commit()
    conn.close()