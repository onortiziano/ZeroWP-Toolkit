import database
import security
import sqlite3

def migrate():
    print("Avvio migrazione credenziali...")
    with database.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, app_password, auth_token FROM sites")
        sites = cursor.fetchall()
        
        if not sites:
            print("Nessun dato da migrare.")
            return

        count = 0
        for site_id, pw, token in sites:
            try:
                # Proviamo a decrittografare per vedere se è già crittografato
                security.decrypt(pw)
                print(f"Sito {site_id} già crittografato, salto.")
                continue
            except Exception:
                # Se fallisce, significa che è in chiaro. Crittografiamo.
                print(f"Crittografia sito {site_id}...")
                enc_pw = security.encrypt(pw)
                enc_token = security.encrypt(token)
                
                cursor.execute(
                    "UPDATE sites SET app_password = ?, auth_token = ? WHERE id = ?",
                    (enc_pw, enc_token, site_id)
                )
                count += 1
        
        conn.commit()
        print(f"Migrazione completata. {count} siti aggiornati.")

if __name__ == "__main__":
    migrate()
