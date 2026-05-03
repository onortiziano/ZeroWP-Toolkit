from wp_client import WordPressClient
import database

class ZeroWPToolkit:
    def __init__(self):
        try:
            self.client = WordPressClient()
            print("✅ Toolkit inizializzato con successo usando il database!")
        except Exception as e:
            print(f"❌ Errore di inizializzazione: {e}")
            self.client = None

    def check_connection(self):
        """Verifica se la connessione al sito WordPress è attiva."""
        if not self.client:
            return False
        try:
            # Usiamo un semplice GET per verificare l'auth
            import requests
            response = requests.get(f"{self.client.base_url}/wp-json/wp/v2/settings", 
                                     headers={'Authorization': f'Basic {self.client.auth_token}'})
            if response.status_code == 200:
                print("✅ Connessione stabilita con successo!")
                return True
            else:
                print(f"❌ Errore di connessione: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            print(f"💥 Errore imprevisto: {e}")
            return False

    def create_test_post(self, title="Test da Zero", content="Questo è un post di prova creato da ZeroToolkit 🦀"):
        """Crea un post di prova per verificare i permessi di scrittura."""
        if not self.client:
            print("❌ Client non disponibile.")
            return None
        
        result = self.client.create_post(title, content)
        if 'error' not in result:
            print(f"🚀 Post creato con successo! ID: {result.get('id')}")
            return result
        else:
            print(f"❌ Errore creazione post: {result['status_code']} - {result['message']}")
            return None

if __name__ == "__main__":
    toolkit = ZeroWPToolkit()
    if toolkit.check_connection():
        toolkit.create_test_post()
