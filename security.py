import os
from cryptography.fernet import Fernet
from dotenv import load_dotenv

# Carica le variabili d'ambiente dal file .env
load_dotenv()

# Recupera la Master Key
MASTER_KEY = os.getenv('MASTER_KEY')

if not MASTER_KEY:
    raise RuntimeError("MASTER_KEY non trovata nel file .env. L'applicazione non può operare in modo sicuro.")

# Inizializza il cifrario
cipher = Fernet(MASTER_KEY.encode())

def encrypt(text):
    """Cifra un testo in chiaro."""
    if not text:
        return None
    return cipher.encrypt(text.encode()).decode()

def decrypt(text):
    """Decifra un testo cifrato."""
    if not text:
        return None
    return cipher.decrypt(text.encode()).decode()
