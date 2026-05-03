import json
import requests
from requests.auth import HTTPBasicAuth

class ZeroWPToolkit:
    def __init__(self, config_path=None):
        if config_path is None:
            import os
            script_dir = os.path.dirname(os.path.abspath(__file__))
            config_path = os.path.join(script_dir, 'config.json')

        with open(config_path, 'r') as f:
            config = json.load(f)
        
        self.user = config['wp_user']
        self.password = config['wp_app_password']
        self.base_url = "http://ilblogdelciano.local/wp-json/wp/v2"
        self.auth = HTTPBasicAuth(self.user, self.password)

    def check_connection(self):
        """Verifica se la connessione al sito WordPress è attiva."""
        try:
            response = requests.get(f"{self.base_url}/settings", auth=self.auth)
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
        data = {
            "title": title,
            "content": content,
            "status": "publish"
        }
        try:
            response = requests.post(f"{self.base_url}/posts", auth=self.auth, json=data)
            if response.status_code == 201:
                print(f"🚀 Post creato con successo! ID: {response.json().get('id')}")
                return response.json()
            else:
                print(f"❌ Errore creazione post: {response.status_code} - {response.text}")
                return None
        except Exception as e:
            print(f"💥 Errore imprevisto: {e}")
            return None

if __name__ == "__main__":
    toolkit = ZeroWPToolkit()
    if toolkit.check_connection():
        toolkit.create_test_post()
