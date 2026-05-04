import requests
import database

class WordPressClient:
    """
    Client per interagire con l'API REST di WordPress
    """
    def __init__(self, site_credentials):
        """
        Inizializza il client con le credenziali di un sito specifico.
        site_credentials deve essere un oggetto Row o un dizionario con 
        blog_url, username, app_password e auth_token.
        """
        self.base_url = site_credentials['blog_url'].rstrip('/')
        self.username = site_credentials['username']
        self.app_password = site_credentials['app_password']
        self.auth_token = site_credentials['auth_token']

    def create_post(self, title, content, status='publish'):
        """
        Crea un nuovo articolo sul blog
        """
        endpoint = f"{self.base_url}/wp-json/wp/v2/posts"
        
        # Utilizzo del token pre-calcolato dal database, pulito da spazi
        encoded_auth = self.auth_token.strip() if self.auth_token else ""
        
        headers = {
            'Authorization': f'Basic {encoded_auth}',
            'Content-Type': 'application/json'
        }
        payload = {
            'title': title,
            'content': content,
            'status': status
        }

        try:
            response = requests.post(endpoint, json=payload, headers=headers, timeout=30)
            if response.status_code == 201:
                return response.json()
            else:
                return {
                    'error': True,
                    'status_code': response.status_code,
                    'message': response.text
                }
        except Exception as e:
            return {
                'error': True,
                'message': str(e)
            }

if __name__ == "__main__":
    # Esempio di test
    try:
        sites = database.get_all_sites()
        if sites:
            creds = database.get_site_credentials(sites[0]['id'])
            client = WordPressClient(creds)
            result = client.create_post("Test Multi-Sito", "Test di pubblicazione via interfaccia!")
            print(result)
        else:
            print("Nessun sito configurato nel database.")
    except Exception as e:
        print(f"Errore: {e}")
