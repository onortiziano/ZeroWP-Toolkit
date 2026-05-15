import sqlite3
import base64
import os
import security

# Determina il percorso del database rispetto alla posizione di questo file
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(SCRIPT_DIR, "app_data.db")

def get_connection():
    """Crea o restituisce una connessione al database SQLite con row_factory impostata su Row."""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row  # <--- Fondamentale per accedere ai dati tramite nome colonna
    return conn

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
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                site_name TEXT NOT NULL UNIQUE,
                blog_url TEXT NOT NULL,
                username TEXT NOT NULL,
                app_password TEXT NOT NULL,
                auth_token TEXT NOT NULL
            )
        """)
        # Tabella per le impostazioni persistenti
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        """)
        conn.commit()

def save_site(site_name, blog_url, username, app_password):
    """
    Salva un sito crittografando la password e il token.
    """
    token = calculate_auth_token(username, app_password)
    
    # Crittografia
    encrypted_pw = security.encrypt(app_password)
    encrypted_token = security.encrypt(token)
    
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO sites (site_name, blog_url, username, app_password, auth_token)
            VALUES (?, ?, ?, ?, ?)
        """, (site_name, blog_url, username, encrypted_pw, encrypted_token))
        conn.commit()

def get_all_sites():
    """Recupera tutti i siti registrati."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM sites")
        return cursor.fetchall()

def get_site_credentials(site_id):
    """
    Recupera le credenziali di un sito, decrittografandole prima di restituirle.
    """
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM sites WHERE id = ?", (site_id,))
        site = cursor.fetchone()
        
        if site:
            try:
                decrypted_pw = security.decrypt(site['app_password'])
                decrypted_token = security.decrypt(site['auth_token'])
                
                return {
                    'id': site['id'],
                    'site_name': site['site_name'],
                    'blog_url': site['blog_url'],
                    'username': site['username'],
                    'app_password': decrypted_pw,
                    'auth_token': decrypted_token
                }
            except Exception as e:
                print(f"Errore decrittografia per sito {site['site_name']}: {e}")
                return {
                    'id': site['id'],
                    'site_name': site['site_name'],
                    'blog_url': site['blog_url'],
                    'username': site['username'],
                    'app_password': site['app_password'],
                    'auth_token': site['auth_token']
                }
        return None

def get_setting(key, default=None):
    """Recupera un'impostazione dal database."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT value FROM settings WHERE key = ?", (key,))
        row = cursor.fetchone()
        if row:
            return row['value']
        return default

def set_setting(key, value):
    """Salva un'impostazione nel database."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, str(value)))
        conn.commit()
