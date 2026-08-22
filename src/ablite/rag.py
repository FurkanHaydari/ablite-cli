import json
import numpy as np
from sentence_transformers import SentenceTransformer
from ablite.db import get_connection
from ablite.crypto import encrypt_data, decrypt_data

# We will load the model only when needed (lazy load)
_embedder = None

def get_embedder():
    global _embedder
    if _embedder is None:
        # We are using a lightweight and fast model
        _embedder = SentenceTransformer("all-MiniLM-L6-v2")
    return _embedder

def compute_embedding(text: str) -> np.ndarray:
    """Computes the vector embedding of the text."""
    embedder = get_embedder()
    return embedder.encode(text)

def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Calculates the cosine similarity between two vectors."""
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

def update_message_embedding(message_id: str, text: str):
    """Computes the embedding of a message, encrypts it, and saves it to the database."""
    emb = compute_embedding(text)
    emb_list = emb.tolist()
    emb_json = json.dumps(emb_list)
    enc_emb = encrypt_data(emb_json)
    
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE messages SET embedding = ? WHERE id = ?", (enc_emb, message_id))
    conn.commit()
    conn.close()

def retrieve_relevant_messages(current_text: str, current_conversation_id: str, top_k: int = 3) -> list:
    """Fetches past messages that are most similar to the given text."""
    current_emb = compute_embedding(current_text)
    
    conn = get_connection()
    cursor = conn.cursor()
    # Fetch all messages and their embeddings (only belonging to this chat)
    cursor.execute("SELECT id, role, content, embedding FROM messages WHERE embedding IS NOT NULL AND conversation_id = ?", (current_conversation_id,))
    rows = cursor.fetchall()
    conn.close()
    
    scored_messages = []
    for row in rows:
        enc_emb = row['embedding']
        if not enc_emb:
            continue
        try:
            # Decrypt the embedding
            dec_emb_json = decrypt_data(enc_emb)
            msg_emb = np.array(json.loads(dec_emb_json))
            score = cosine_similarity(current_emb, msg_emb)
            
            # We must also decrypt the content (because it will be added to the prompt)
            msg_dict = dict(row)
            msg_dict['content'] = decrypt_data(msg_dict['content'])
            
            scored_messages.append((score, msg_dict))
        except Exception:
            continue
            
    # Sort from highest to lowest score
    scored_messages.sort(key=lambda x: x[0], reverse=True)
    
    # Return the top K messages
    return [msg for score, msg in scored_messages[:top_k]]
