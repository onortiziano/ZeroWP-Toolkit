import requests
import database
import os
import mimetypes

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

    def _get_headers(self, content_type='application/json'):
        """Restituisce gli header di autenticazione standard."""
        encoded_auth = self.auth_token.strip() if self.auth_token else ""
        headers = {
            'Authorization': f'Basic {encoded_auth}',
        }
        if content_type:
            headers['Content-Type'] = content_type
        return headers

    def _api_get(self, endpoint, params=None):
        """Esegue una richiesta GET all'API WordPress."""
        url = f"{self.base_url}/wp-json/wp/v2/{endpoint}"
        try:
            response = requests.get(url, headers=self._get_headers(), params=params, timeout=30)
            if response.status_code == 200:
                return response.json()
            else:
                return {
                    'error': True,
                    'status_code': response.status_code,
                    'message': response.text
                }
        except Exception as e:
            return {'error': True, 'message': str(e)}

    # ================================================
    # CATEGORIE
    # ================================================
    def get_categories(self, per_page=100):
        """
        Recupera tutte le categorie del sito.
        Restituisce una lista di dict con 'id' e 'name'.
        """
        result = self._api_get('categories', params={'per_page': per_page, 'orderby': 'name'})
        if isinstance(result, list):
            return [{'id': c['id'], 'name': c['name']} for c in result]
        return []

    def create_category(self, category_name):
        """
        Crea una nuova categoria sul sito.
        Restituisce il dict della categoria creata con 'id' e 'name'.
        """
        url = f"{self.base_url}/wp-json/wp/v2/categories"
        try:
            response = requests.post(
                url,
                json={'name': category_name},
                headers=self._get_headers(),
                timeout=30
            )
            if response.status_code == 201:
                data = response.json()
                return {'id': data['id'], 'name': data['name']}
            elif response.status_code == 400:
                # La categoria potrebbe già esistere. Cerchiamola usando il parametro search
                search_res = self._api_get('categories', params={'search': category_name})
                if isinstance(search_res, list):
                    for c in search_res:
                        if c['name'].lower() == category_name.lower():
                            return c
                return {'error': True, 'message': response.text}
            else:
                return {'error': True, 'message': response.text}
        except Exception as e:
            return {'error': True, 'message': str(e)}

    def resolve_categories(self, category_names):
        """
        Dato un elenco di nomi di categorie, restituisce la lista degli ID.
        Crea automaticamente le categorie che non esistono ancora.
        """
        if not category_names:
            return []
        
        existing_cats = self.get_categories()
        existing_map = {c['name'].lower(): c['id'] for c in existing_cats}
        
        cat_ids = []
        for name in category_names:
            name = name.strip()
            if not name:
                continue
            lower_name = name.lower()
            if lower_name in existing_map:
                cat_ids.append(existing_map[lower_name])
            else:
                new_cat = self.create_category(name)
                if 'id' in new_cat:
                    cat_ids.append(new_cat['id'])
                    # Aggiunge alla mappa per evitare doppi tentativi di creazione se l'utente duplica i nomi
                    existing_map[lower_name] = new_cat['id'] 
        
        return cat_ids

    # ================================================
    # TAG
    # ================================================
    def get_tags(self, per_page=100):
        """
        Recupera tutti i tag del sito.
        Restituisce una lista di dict con 'id' e 'name'.
        """
        result = self._api_get('tags', params={'per_page': per_page, 'orderby': 'name'})
        if isinstance(result, list):
            return [{'id': t['id'], 'name': t['name']} for t in result]
        return []

    def create_tag(self, tag_name):
        """
        Crea un nuovo tag sul sito.
        Restituisce il dict del tag creato con 'id' e 'name'.
        """
        url = f"{self.base_url}/wp-json/wp/v2/tags"
        try:
            response = requests.post(
                url,
                json={'name': tag_name},
                headers=self._get_headers(),
                timeout=30
            )
            if response.status_code == 201:
                data = response.json()
                return {'id': data['id'], 'name': data['name']}
            elif response.status_code == 400:
                # Il tag potrebbe già esistere. Cerchiamolo usando il parametro search
                search_res = self._api_get('tags', params={'search': tag_name})
                if isinstance(search_res, list):
                    for t in search_res:
                        if t['name'].lower() == tag_name.lower():
                            return t
                return {'error': True, 'message': response.text}
            else:
                return {'error': True, 'message': response.text}
        except Exception as e:
            return {'error': True, 'message': str(e)}

    def resolve_tags(self, tag_names):
        """
        Dato un elenco di nomi di tag, restituisce la lista degli ID.
        Crea automaticamente i tag che non esistono ancora.
        """
        if not tag_names:
            return []
        
        existing_tags = self.get_tags()
        existing_map = {t['name'].lower(): t['id'] for t in existing_tags}
        
        tag_ids = []
        for name in tag_names:
            name = name.strip()
            if not name:
                continue
            lower_name = name.lower()
            if lower_name in existing_map:
                tag_ids.append(existing_map[lower_name])
            else:
                # Crea il tag
                new_tag = self.create_tag(name)
                if 'id' in new_tag:
                    tag_ids.append(new_tag['id'])
                    # Aggiunge alla mappa per evitare doppi tentativi
                    existing_map[lower_name] = new_tag['id'] 
        
        return tag_ids

    # ================================================
    # MEDIA (Immagine in Evidenza)
    # ================================================
    def upload_media(self, file_data, filename):
        """
        Carica un file media (immagine) sul sito WordPress.
        
        Args:
            file_data: bytes del file
            filename: nome del file (es. 'foto.jpg')
        
        Returns:
            dict con 'id' e 'source_url' del media caricato, o errore.
        """
        url = f"{self.base_url}/wp-json/wp/v2/media"
        
        mime_type = mimetypes.guess_type(filename)[0] or 'image/jpeg'
        
        headers = self._get_headers(content_type=None)
        headers['Content-Disposition'] = f'attachment; filename="{filename}"'
        headers['Content-Type'] = mime_type
        
        try:
            response = requests.post(
                url,
                data=file_data,
                headers=headers,
                timeout=60
            )
            if response.status_code == 201:
                data = response.json()
                return {
                    'id': data['id'],
                    'source_url': data.get('source_url', ''),
                    'title': data.get('title', {}).get('rendered', filename)
                }
            else:
                return {
                    'error': True,
                    'status_code': response.status_code,
                    'message': response.text
                }
        except Exception as e:
            return {'error': True, 'message': str(e)}

    # ================================================
    # CREAZIONE POST
    # ================================================
    def create_post(self, title, content, status='publish', slug=None, 
                    category_ids=None, tag_ids=None, featured_media_id=None):
        """
        Crea un nuovo articolo sul blog.
        
        Args:
            title: Titolo dell'articolo
            content: Contenuto HTML
            status: 'publish', 'draft', o 'pending'
            slug: Slug personalizzato per l'URL (opzionale)
            category_ids: Lista di ID categorie (opzionale)
            tag_ids: Lista di ID tag (opzionale)
            featured_media_id: ID dell'immagine in evidenza (opzionale)
        """
        endpoint = f"{self.base_url}/wp-json/wp/v2/posts"
        
        payload = {
            'title': title,
            'content': content,
            'status': status
        }
        
        # Campi opzionali
        if slug:
            payload['slug'] = slug
        if category_ids:
            payload['categories'] = category_ids
        if tag_ids:
            payload['tags'] = tag_ids
        if featured_media_id:
            payload['featured_media'] = featured_media_id

        try:
            response = requests.post(
                endpoint, 
                json=payload, 
                headers=self._get_headers(), 
                timeout=30
            )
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
