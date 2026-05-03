import sqlite3
import base64
import os

# Determina il percorso del database rispetto alla posizione di questo file
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(SCRIPT_DIR, "app_data.db")

def get_connection():
    """Crea o restituisce una connessione al database SQLite."""
    return sqlite3.connect(DB_NAME)

def calculate_auth_token(username, app_password):
    """
    Calcola la stringa di autenticazione Base64 richiesta da WordPress.
    Formato: base64(username:app_password)
    """
    auth_str = f"{username}:{app_password}"
    # Convertiamo la stringa in bytes, poi in base64, e infine di nuovo in stringa UTF-8
    encoded_bytes = base64.b64encode(auth_str.encode('utf-8'))
    return encoded_bytes.decode('utf-8')

def init_db():
    """Inizializza il database creando le tabelle necessarie."""
    with get_connection() as conn:
        cursor = conn.cursor()
        # Tabella utenti per credenziali WordPress
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                app_password TEXT NOT NULL,
                blog_url TEXT NOT NULL,
                auth_token TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()

def save_user_credentials(username, app_password, blog_url, auth_token=None):
    """
    Salva o aggiorna le credenziali dell'utente.
    Se auth_token non è fornito, viene calcolato automaticamente.
    """
    if auth_token is None:
        auth_token = calculate_auth_token(username, app_password)

    with get_connection() as conn:
        cursor = conn.cursor()
        # Controlliamo se l'utente esiste già (assumendo un solo utente per l'app)
        cursor.execute("SELECT id FROM users LIMIT 1")
        row = cursor.fetchone()
        
        if row:
            user_id = row[0]
            cursor.execute(
                "UPDATE users SET username=?, app_password=?, blog_url=?, auth_token=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                (username, app_password, blog_url, auth_token, user_id)
            )
        else:
            cursor.execute(
                "INSERT INTO users (username, app_password, blog_url, auth_token) VALUES (?, ?, ?, ?)",
                (username, app_password, blog_url, auth_token)
            )
        conn.commit()

def get_user_credentials():
    """Recupera le credenziali dell'utente attivo."""
    with get_connection() as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users LIMIT 1")
        return cursor.fetchone()

def delete_user_credentials():
    """
    Elimina le credenziali dell'utente dal database.
    """
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM users")
        conn.commit()
        return cursor.rowcount

if __name__ == "__main__":
    init_db()
    print("Database inizializzato con successo.")
