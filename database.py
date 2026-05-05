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
    """
    auth_str = f"{username}:{app_password}"
    encoded_bytes = base64.b64encode(auth_str.encode('utf-8'))
    return encoded_bytes.decode('utf-8')

def init_db():
    """Inizializza il database creando le tabelle necessarie."""
    with get_connection() as conn:
        cursor = conn.cursor()
        # Tabella siti per credenziali WordPress
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                site_name TEXT NOT NULL UNIQUE,
                username TEXT NOT NULL,
                app_password TEXT NOT NULL,
                blog_url TEXT NOT NULL,
                auth_token TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        # Tabella bozze per l'editor Tiptap
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS drafts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()

def save_site(site_name, username, app_password, blog_url):
    """
    Salva o aggiorna le credenziali di un sito specifico.
    """
    auth_token = calculate_auth_token(username, app_password)
    
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO sites (site_name, username, app_password, blog_url, auth_token) 
            VALUES (?, ?, ?, ?, ?) 
            ON CONFLICT(site_name) DO UPDATE SET 
                username=excluded.username, 
                app_password=excluded.app_password, 
                blog_url=excluded.blog_url, 
                auth_token=excluded.auth_token, 
                updated_at=CURRENT_TIMESTAMP
        """, (site_name, username, app_password, blog_url, auth_token))
        conn.commit()

def get_all_sites():
    """
    Recupera l'elenco di tutti i siti salvati.
    """
    with get_connection() as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT id, site_name FROM sites")
        return cursor.fetchall()

def get_site_credentials(site_id):
    """
    Recupera le credenziali di un sito specifico tramite ID.
    """
    with get_connection() as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM sites WHERE id = ?", (site_id,))
        return cursor.fetchone()

def delete_site(site_id):
    """
    Elimina un sito specifico dal database.
    """
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM sites WHERE id = ?", (site_id,))
        conn.commit()
        return cursor.rowcount

def save_draft(content):
    """
    Salva il contenuto di una bozza nel database.
    """
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO drafts (content) VALUES (?)", (content,))
        conn.commit()
        return cursor.lastrowid

def get_latest_draft():
    """
    Recupera l'ultima bozza salvata.
    """
    with get_connection() as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT content FROM drafts ORDER BY updated_at DESC LIMIT 1")
        return cursor.fetchone()

if __name__ == "__main__":
    init_db()
    print("Database multi-sito inizializzato con successo.")
