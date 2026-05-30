import sqlite3
import base64
import os
import logging
from typing import Optional, List, Dict, Any
from cryptography.fernet import Fernet
from urllib.parse import urlparse

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Determina il percorso del database rispetto alla posizione di questo file
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(SCRIPT_DIR, "app_data.db")
ENCRYPTION_KEY_FILE = os.path.join(SCRIPT_DIR, ".encryption_key")

# Costanti
MAX_SITE_NAME_LENGTH = 100
MAX_URL_LENGTH = 2048
MAX_USERNAME_LENGTH = 100


def _get_or_create_encryption_key() -> bytes:
    """Ottiene o crea la chiave di crittografia Fernet."""
    if os.path.exists(ENCRYPTION_KEY_FILE):
        with open(ENCRYPTION_KEY_FILE, 'rb') as f:
            return f.read()
    else:
        key = Fernet.generate_key()
        # Salva con permessi ristretti
        with open(ENCRYPTION_KEY_FILE, 'wb') as f:
            f.write(key)
        os.chmod(ENCRYPTION_KEY_FILE, 0o600)  # Solo lettura/scrittura owner
        logger.info("Chiave di crittografia generata")
        return key


def _get_cipher() -> Fernet:
    """Restituisce l'oggetto Fernet per la cifratura."""
    key = _get_or_create_encryption_key()
    return Fernet(key)


def encrypt_password(password: str) -> str:
    """Cifra una password usando Fernet."""
    cipher = _get_cipher()
    encrypted = cipher.encrypt(password.encode('utf-8'))
    return encrypted.decode('utf-8')


def decrypt_password(encrypted_password: str) -> str:
    """Decifra una password usando Fernet."""
    try:
        cipher = _get_cipher()
        decrypted = cipher.decrypt(encrypted_password.encode('utf-8'))
        return decrypted.decode('utf-8')
    except Exception as e:
        logger.error(f"Errore nella decifratura della password: {e}")
        raise ValueError("Impossibile decifrare la password. Chiave di crittografia corrotta?")


def validate_site_name(site_name: str) -> None:
    """Valida il nome del sito."""
    if not site_name or not isinstance(site_name, str):
        raise ValueError("Nome sito non valido: deve essere una stringa non vuota")
    
    if len(site_name) > MAX_SITE_NAME_LENGTH:
        raise ValueError(f"Nome sito troppo lungo (max {MAX_SITE_NAME_LENGTH} caratteri)")
    
    if len(site_name.strip()) == 0:
        raise ValueError("Nome sito non può contenere solo spazi bianchi")


def validate_url(blog_url: str) -> None:
    """Valida l'URL del blog."""
    if not blog_url or not isinstance(blog_url, str):
        raise ValueError("URL non valido: deve essere una stringa non vuota")
    
    if len(blog_url) > MAX_URL_LENGTH:
        raise ValueError(f"URL troppo lungo (max {MAX_URL_LENGTH} caratteri)")
    
    try:
        result = urlparse(blog_url)
        if not all([result.scheme, result.netloc]):
            raise ValueError("URL deve contenere schema (http/https) e dominio")
        
        if result.scheme not in ['http', 'https']:
            raise ValueError("Schema URL deve essere http o https")
    except Exception as e:
        raise ValueError(f"URL non valido: {e}")


def validate_username(username: str) -> None:
    """Valida lo username."""
    if not username or not isinstance(username, str):
        raise ValueError("Username non valido: deve essere una stringa non vuota")
    
    if len(username) > MAX_USERNAME_LENGTH:
        raise ValueError(f"Username troppo lungo (max {MAX_USERNAME_LENGTH} caratteri)")
    
    if len(username.strip()) == 0:
        raise ValueError("Username non può contenere solo spazi bianchi")


def calculate_auth_token(username: str, app_password: str) -> str:
    """
    Calcola la stringa di autenticazione Base64 richiesta da WordPress.
    NOTA: Base64 NON è crittografia! Usare sempre HTTPS in produzione.
    """
    auth_str = f"{username}:{app_password}"
    encoded_bytes = base64.b64encode(auth_str.encode('utf-8'))
    return encoded_bytes.decode('utf-8')


def get_connection() -> sqlite3.Connection:
    """Crea o restituisce una connessione al database SQLite."""
    return sqlite3.connect(DB_NAME)


def init_db() -> None:
    """Inizializza il database creando le tabelle necessarie."""
    with get_connection() as conn:
        cursor = conn.cursor()
        # Tabella siti per credenziali WordPress
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                site_name TEXT NOT NULL UNIQUE,
                username TEXT NOT NULL,
                app_password_encrypted TEXT NOT NULL,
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
        logger.info("Database inizializzato correttamente")


def save_site(site_name: str, username: str, app_password: str, blog_url: str) -> None:
    """
    Salva o aggiorna le credenziali di un sito specifico.
    
    Args:
        site_name: Nome identificativo del sito
        username: Username WordPress
        app_password: App Password di WordPress
        blog_url: URL del blog WordPress
    
    Raises:
        ValueError: Se la validazione degli input fallisce
    """
    # Validazione
    validate_site_name(site_name)
    validate_username(username)
    validate_url(blog_url)
    
    if not app_password or len(app_password) == 0:
        raise ValueError("App Password non può essere vuota")
    
    # Crittografia
    encrypted_password = encrypt_password(app_password)
    auth_token = calculate_auth_token(username, app_password)
    
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO sites (site_name, username, app_password_encrypted, blog_url, auth_token) 
                VALUES (?, ?, ?, ?, ?) 
                ON CONFLICT(site_name) DO UPDATE SET 
                    username=excluded.username, 
                    app_password_encrypted=excluded.app_password_encrypted, 
                    blog_url=excluded.blog_url, 
                    auth_token=excluded.auth_token, 
                    updated_at=CURRENT_TIMESTAMP
            """, (site_name, username, encrypted_password, blog_url, auth_token))
            conn.commit()
            logger.info(f"Sito '{site_name}' salvato correttamente")
    except sqlite3.IntegrityError as e:
        logger.error(f"Errore di integrità database: {e}")
        raise ValueError(f"Errore salvataggio sito: {e}")
    except Exception as e:
        logger.error(f"Errore durante il salvataggio del sito: {e}")
        raise


def get_all_sites() -> List[Dict[str, Any]]:
    """
    Recupera l'elenco di tutti i siti salvati (senza credenziali).
    
    Returns:
        Lista di dizionari con id e site_name
    """
    try:
        with get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT id, site_name FROM sites")
            return [dict(row) for row in cursor.fetchall()]
    except Exception as e:
        logger.error(f"Errore durante il recupero dei siti: {e}")
        return []


def get_site_credentials(site_id: int) -> Optional[Dict[str, Any]]:
    """
    Recupera le credenziali di un sito specifico tramite ID.
    La password viene decifrata prima di restituire.
    
    Args:
        site_id: ID del sito
    
    Returns:
        Dizionario con credenziali o None se non trovato
    """
    try:
        with get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM sites WHERE id = ?", (site_id,))
            row = cursor.fetchone()
            
            if row is None:
                return None
            
            result = dict(row)
            # Decifra la password prima di restituire
            result['app_password'] = decrypt_password(result['app_password_encrypted'])
            # Non restituire la versione cifrata
            del result['app_password_encrypted']
            
            return result
    except Exception as e:
        logger.error(f"Errore durante il recupero delle credenziali: {e}")
        return None


def delete_site(site_id: int) -> int:
    """
    Elimina un sito specifico dal database.
    
    Args:
        site_id: ID del sito da eliminare
    
    Returns:
        Numero di righe eliminate
    """
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM sites WHERE id = ?", (site_id,))
            conn.commit()
            rows_deleted = cursor.rowcount
            logger.info(f"Sito ID {site_id} eliminato ({rows_deleted} righe)")
            return rows_deleted
    except Exception as e:
        logger.error(f"Errore durante l'eliminazione del sito: {e}")
        return 0


def save_draft(content: str) -> int:
    """
    Salva il contenuto di una bozza nel database.
    
    Args:
        content: Contenuto HTML della bozza
    
    Returns:
        ID della bozza salvata
    """
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO drafts (content) VALUES (?)", (content,))
            conn.commit()
            draft_id = cursor.lastrowid
            logger.info(f"Bozza salvata con ID {draft_id}")
            return draft_id
    except Exception as e:
        logger.error(f"Errore durante il salvataggio della bozza: {e}")
        raise


def get_latest_draft() -> Optional[Dict[str, Any]]:
    """
    Recupera l'ultima bozza salvata.
    
    Returns:
        Dizionario con contenuto della bozza o None
    """
    try:
        with get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT content FROM drafts ORDER BY updated_at DESC LIMIT 1")
            row = cursor.fetchone()
            return dict(row) if row else None
    except Exception as e:
        logger.error(f"Errore durante il recupero della bozza: {e}")
        return None


if __name__ == "__main__":
    init_db()
    print("Database multi-sito inizializzato con successo.")
