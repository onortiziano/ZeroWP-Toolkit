import requests
import database

class WordPressClient:
    """
    Client per interagire con l'API REST di WordPress
    Utilizza le credenziali salvate nel database SQLite
    """
    def __init__(self):
        # Recupera le credenziali dal database
        creds = database.get_user_credentials()
        
        if not creds:
            raise Exception("Errore: Nessuna credenziale trovata nel database. Per favore, configura l'applicazione.")
        
        self.base_url = creds['blog_url'].rstrip('/')
        self.auth_token = creds['auth_token']

    def create_post(self, title, content, status='publish'):
        """
        Crea un nuovo articolo sul blog
        """
        endpoint = f"{self.base_url}/wp-json/wp/v2/posts"
        headers = {
            'Authorization': f'Basic {self.auth_token}',
            'Content-Type': 'application/json'
        }
        payload = {
            'title': title,
            'content': content,
            'status': status
        }

        response = requests.post(endpoint, json=payload, headers=headers)
        
        if response.status_code == 201:
            return response.json()
        else:
            return {
                'error': True,
                'status_code': response.status_code,
                'message': response.text
            }

if __name__ == "__main__":
    try:
        client = WordPressClient()
        result = client.create_post("Test Database", "Questo è un test della nuova struttura con SQLite!")
        print(result)
    except Exception as e:
        print(f"Errore: {e}")
