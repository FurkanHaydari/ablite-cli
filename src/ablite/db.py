import sqlite3
import uuid
from datetime import datetime
from typing import List, Dict, Optional

from ablite.config import config
from ablite.crypto import encrypt_data, decrypt_data

def get_connection():
    """Creates a database connection."""
    conn = sqlite3.connect(config["db_path"])
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Creates the database tables."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Conversations Table (We don't encrypt titles for fast searching in the menu, but it can be encrypted if desired)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS conversations (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Messages Table (content and embedding will be kept encrypted)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS messages (
            id TEXT PRIMARY KEY,
            conversation_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            embedding TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
        )
    ''')

    # Settings Table (For password verification, etc.)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
    ''')
    
    conn.commit()
    conn.close()

def get_verify_token() -> Optional[str]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM settings WHERE key = 'verify_token'")
    row = cursor.fetchone()
    conn.close()
    return row["value"] if row else None

def set_verify_token(token: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('verify_token', ?)", (token,))
    conn.commit()
    conn.close()

def create_conversation(title: str = "New Chat") -> str:
    """Creates a new chat and returns its ID."""
    conn = get_connection()
    cursor = conn.cursor()
    conv_id = str(uuid.uuid4())
    cursor.execute("INSERT INTO conversations (id, title) VALUES (?, ?)", (conv_id, title))
    conn.commit()
    conn.close()
    return conv_id

def get_all_conversations() -> List[Dict]:
    """Lists all chats, sorted by latest updated."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM conversations ORDER BY updated_at DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def delete_conversation(conv_id: str):
    """Deletes a chat and all its related messages."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM conversations WHERE id = ?", (conv_id,))
    conn.commit()
    conn.close()

def add_message(conversation_id: str, role: str, content: str) -> str:
    """Adds a new message to the chat (Encrypted)."""
    enc_content = encrypt_data(content)
    
    conn = get_connection()
    cursor = conn.cursor()
    msg_id = str(uuid.uuid4())
    cursor.execute(
        "INSERT INTO messages (id, conversation_id, role, content) VALUES (?, ?, ?, ?)",
        (msg_id, conversation_id, role, enc_content)
    )
    cursor.execute(
        "UPDATE conversations SET updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (conversation_id,)
    )
    conn.commit()
    conn.close()
    return msg_id

def get_messages(conversation_id: str) -> List[Dict]:
    """Fetches all messages in a chat in chronological order and decrypts them."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC", (conversation_id,))
    rows = cursor.fetchall()
    conn.close()
    
    messages = []
    for row in rows:
        d = dict(row)
        try:
            d["content"] = decrypt_data(d["content"])
        except Exception:
            d["content"] = "[Encrypted or Corrupted Message]"
        messages.append(d)
        
    return messages

def update_conversation_title(conv_id: str, new_title: str):
    """Updates the title of the chat."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE conversations SET title = ? WHERE id = ?", (new_title, conv_id))
    conn.commit()
    conn.close()

def delete_message(message_id: str):
    """Deletes the specified message."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM messages WHERE id = ?", (message_id,))
    conn.commit()
    conn.close()

def delete_conversation(conv_id: str):
    """Deletes a conversation and all its messages."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM messages WHERE conversation_id = ?", (conv_id,))
    cursor.execute("DELETE FROM conversations WHERE id = ?", (conv_id,))
    conn.commit()
    conn.close()

init_db()
