import requests
import os
import mimetypes
import logging
from typing import Optional, List, Dict, Any

logger = logging.getLogger(__name__)

# Costanti API
WORDPRESS_API_VERSION = "v2"
WORDPRESS_API_BASE_PATH = "wp-json/wp"
DEFAULT_TIMEOUT = 30
UPLOAD_TIMEOUT = 60
DEFAULT_PER_PAGE = 100

# Estensioni file consentite
ALLOWED_IMAGE_EXTENSIONS = {'jpg', 'jpeg', 'png', 'gif', 'webp'}
MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10 MB


class WordPressClient:
    """
    Client per interagire con l'API REST di WordPress.
    
    Attributi:
        base_url: URL base del blog WordPress
        username: Username per l'autenticazione
        app_password: App Password per l'autenticazione
        auth_token: Token Base64 precodificato
    """
    
    # Stati post validi
    VALID_POST_STATUSES = ("publish", "draft", "pending")
    
    def __init__(self, site_credentials: Dict[str, Any]) -> None:
        """
        Inizializza il client con le credenziali di un sito specifico.
        
        Args:
            site_credentials: Dizionario con chiavi:
                - blog_url: URL del blog
                - username: Username WordPress
                - app_password: App Password WordPress
                - auth_token: Token Base64 precodificato
        
        Raises:
            ValueError: Se credenziali mancanti o invalide
        """
        required_keys = {'blog_url', 'username', 'app_password', 'auth_token'}
        if not all(key in site_credentials for key in required_keys):
            raise ValueError(f"Credenziali incomplete. Richiesti: {required_keys}")
        
        self.base_url = site_credentials['blog_url'].rstrip('/')
        self.username = site_credentials['username']
        self.app_password = site_credentials['app_password']
        self.auth_token = site_credentials['auth_token']
        
        # Validazione URL base
        if not self.base_url.startswith(('http://', 'https://')):
            raise ValueError("URL blog deve iniziare con http:// o https://")
    
    def _get_headers(self, content_type: Optional[str] = 'application/json') -> Dict[str, str]:
        """
        Restituisce gli header di autenticazione standard.
        
        Args:
            content_type: Tipo di contenuto (None per multipart)
        
        Returns:
            Dizionario con header HTTP
        """
        encoded_auth = self.auth_token.strip() if self.auth_token else ""
        headers = {
            'Authorization': f'Basic {encoded_auth}',
        }
        if content_type:
            headers['Content-Type'] = content_type
        return headers
    
    def _api_get(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any] | List[Any]:
        """
        Esegue una richiesta GET all'API WordPress.
        
        Args:
            endpoint: Endpoint API (es. 'categories')
            params: Parametri query
        
        Returns:
            Risposta JSON parsata o errore dict
        """
        if not endpoint or not isinstance(endpoint, str):
            return {'error': True, 'message': 'Endpoint non valido'}
        
        url = f"{self.base_url}/{WORDPRESS_API_BASE_PATH}/{WORDPRESS_API_VERSION}/{endpoint}"
        
        try:
            response = requests.get(
                url,
                headers=self._get_headers(),
                params=params,
                timeout=DEFAULT_TIMEOUT,
                verify=True  # Verifica sempre il certificato SSL
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.warning(f"GET {endpoint}: HTTP {response.status_code}")
                return {
                    'error': True,
                    'status_code': response.status_code,
                    'message': response.text[:200]  # Limita la lunghezza dell'errore
                }
        except requests.exceptions.Timeout:
            logger.error(f"Timeout durante GET {endpoint}")
            return {'error': True, 'message': 'Timeout connessione'}
        except requests.exceptions.RequestException as e:
            logger.error(f"Errore rete durante GET {endpoint}: {e}")
            return {'error': True, 'message': str(e)[:200]}
    
    # ================================================
    # CATEGORIE
    # ================================================
    def get_categories(self, per_page: int = DEFAULT_PER_PAGE) -> List[Dict[str, Any]]:
        """
        Recupera tutte le categorie del sito.
        
        Args:
            per_page: Numero di categorie per pagina
        
        Returns:
            Lista di dict con 'id' e 'name'
        """
        if per_page < 1 or per_page > 100:
            per_page = DEFAULT_PER_PAGE
        
        result = self._api_get('categories', params={'per_page': per_page, 'orderby': 'name'})
        
        if isinstance(result, list):
            return [{'id': c['id'], 'name': c['name']} for c in result if 'id' in c and 'name' in c]
        
        return []
    
    def create_category(self, category_name: str) -> Dict[str, Any]:
        """
        Crea una nuova categoria sul sito.
        
        Args:
            category_name: Nome della categoria
        
        Returns:
            Dict con 'id' e 'name' della categoria creata, o errore
        """
        if not category_name or not isinstance(category_name, str):
            return {'error': True, 'message': 'Nome categoria non valido'}
        
        category_name = category_name.strip()
        if len(category_name) == 0:
            return {'error': True, 'message': 'Nome categoria non può essere vuoto'}
        
        url = f"{self.base_url}/{WORDPRESS_API_BASE_PATH}/{WORDPRESS_API_VERSION}/categories"
        
        try:
            response = requests.post(
                url,
                json={'name': category_name},
                headers=self._get_headers(),
                timeout=DEFAULT_TIMEOUT,
                verify=True
            )
            
            if response.status_code == 201:
                data = response.json()
                return {'id': data['id'], 'name': data['name']}
            
            elif response.status_code == 400:
                # Categoria potrebbe già esistere
                search_res = self._api_get('categories', params={'search': category_name})
                if isinstance(search_res, list):
                    for c in search_res:
                        if c['name'].lower() == category_name.lower():
                            return {'id': c['id'], 'name': c['name']}
                
                logger.warning(f"Errore creazione categoria '{category_name}': {response.text[:100]}")
                return {'error': True, 'message': response.text[:200]}
            
            else:
                logger.error(f"Errore creazione categoria: HTTP {response.status_code}")
                return {'error': True, 'message': response.text[:200]}
        
        except requests.exceptions.RequestException as e:
            logger.error(f"Errore rete creazione categoria: {e}")
            return {'error': True, 'message': str(e)[:200]}
    
    def resolve_categories(self, category_names: List[str]) -> List[int]:
        """
        Risolve nomi di categorie a ID, creando automaticamente quelle mancanti.
        
        Args:
            category_names: Lista di nomi categorie
        
        Returns:
            Lista di ID categorie
        """
        if not category_names:
            return []
        
        if not isinstance(category_names, list):
            logger.warning("category_names non è una lista")
            return []
        
        existing_cats = self.get_categories()
        existing_map = {c['name'].lower(): c['id'] for c in existing_cats}
        
        cat_ids = []
        for name in category_names:
            if not isinstance(name, str):
                logger.warning(f"Nome categoria non valido: {name}")
                continue
            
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
                    existing_map[lower_name] = new_cat['id']
        
        return cat_ids
    
    # ================================================
    # TAG
    # ================================================
    def get_tags(self, per_page: int = DEFAULT_PER_PAGE) -> List[Dict[str, Any]]:
        """
        Recupera tutti i tag del sito.
        
        Args:
            per_page: Numero di tag per pagina
        
        Returns:
            Lista di dict con 'id' e 'name'
        """
        if per_page < 1 or per_page > 100:
            per_page = DEFAULT_PER_PAGE
        
        result = self._api_get('tags', params={'per_page': per_page, 'orderby': 'name'})
        
        if isinstance(result, list):
            return [{'id': t['id'], 'name': t['name']} for t in result if 'id' in t and 'name' in t]
        
        return []
    
    def create_tag(self, tag_name: str) -> Dict[str, Any]:
        """
        Crea un nuovo tag sul sito.
        
        Args:
            tag_name: Nome del tag
        
        Returns:
            Dict con 'id' e 'name' del tag creato, o errore
        """
        if not tag_name or not isinstance(tag_name, str):
            return {'error': True, 'message': 'Nome tag non valido'}
        
        tag_name = tag_name.strip()
        if len(tag_name) == 0:
            return {'error': True, 'message': 'Nome tag non può essere vuoto'}
        
        url = f"{self.base_url}/{WORDPRESS_API_BASE_PATH}/{WORDPRESS_API_VERSION}/tags"
        
        try:
            response = requests.post(
                url,
                json={'name': tag_name},
                headers=self._get_headers(),
                timeout=DEFAULT_TIMEOUT,
                verify=True
            )
            
            if response.status_code == 201:
                data = response.json()
                return {'id': data['id'], 'name': data['name']}
            
            elif response.status_code == 400:
                # Tag potrebbe già esistere
                search_res = self._api_get('tags', params={'search': tag_name})
                if isinstance(search_res, list):
                    for t in search_res:
                        if t['name'].lower() == tag_name.lower():
                            return {'id': t['id'], 'name': t['name']}
                
                logger.warning(f"Errore creazione tag '{tag_name}': {response.text[:100]}")
                return {'error': True, 'message': response.text[:200]}
            
            else:
                logger.error(f"Errore creazione tag: HTTP {response.status_code}")
                return {'error': True, 'message': response.text[:200]}
        
        except requests.exceptions.RequestException as e:
            logger.error(f"Errore rete creazione tag: {e}")
            return {'error': True, 'message': str(e)[:200]}
    
    def resolve_tags(self, tag_names: List[str]) -> List[int]:
        """
        Risolve nomi di tag a ID, creando automaticamente quelli mancanti.
        
        Args:
            tag_names: Lista di nomi tag
        
        Returns:
            Lista di ID tag
        """
        if not tag_names:
            return []
        
        if not isinstance(tag_names, list):
            logger.warning("tag_names non è una lista")
            return []
        
        existing_tags = self.get_tags()
        existing_map = {t['name'].lower(): t['id'] for t in existing_tags}
        
        tag_ids = []
        for name in tag_names:
            if not isinstance(name, str):
                logger.warning(f"Nome tag non valido: {name}")
                continue
            
            name = name.strip()
            if not name:
                continue
            
            lower_name = name.lower()
            
            if lower_name in existing_map:
                tag_ids.append(existing_map[lower_name])
            else:
                new_tag = self.create_tag(name)
                if 'id' in new_tag:
                    tag_ids.append(new_tag['id'])
                    existing_map[lower_name] = new_tag['id']
        
        return tag_ids
    
    # ================================================
    # MEDIA (Immagine in Evidenza)
    # ================================================
    def upload_media(self, file_data: bytes, filename: str) -> Dict[str, Any]:
        """
        Carica un file media (immagine) sul sito WordPress.
        
        Args:
            file_data: Bytes del file
            filename: Nome del file (es. 'foto.jpg')
        
        Returns:
            Dict con 'id' e 'source_url' del media caricato, o errore
        
        Raises:
            ValueError: Se file non valido
        """
        if not file_data or not isinstance(file_data, bytes):
            return {'error': True, 'message': 'Dati file non validi'}
        
        if len(file_data) > MAX_IMAGE_SIZE:
            return {'error': True, 'message': f'File troppo grande (max {MAX_IMAGE_SIZE // 1024 // 1024}MB)'}
        
        if not filename or not isinstance(filename, str):
            return {'error': True, 'message': 'Nome file non valido'}
        
        # Valida estensione
        file_ext = filename.split('.')[-1].lower()
        if file_ext not in ALLOWED_IMAGE_EXTENSIONS:
            return {'error': True, 'message': f'Estensione non consentita. Consentite: {', '.join(ALLOWED_IMAGE_EXTENSIONS)}'}
        
        url = f"{self.base_url}/{WORDPRESS_API_BASE_PATH}/{WORDPRESS_API_VERSION}/media"
        
        mime_type = mimetypes.guess_type(filename)[0] or 'image/jpeg'
        
        # Valida MIME type
        if not mime_type.startswith('image/'):
            return {'error': True, 'message': 'Solo immagini sono consentite'}
        
        headers = self._get_headers(content_type=None)
        headers['Content-Disposition'] = f'attachment; filename="{filename}"'
        headers['Content-Type'] = mime_type
        
        try:
            response = requests.post(
                url,
                data=file_data,
                headers=headers,
                timeout=UPLOAD_TIMEOUT,
                verify=True
            )
            
            if response.status_code == 201:
                data = response.json()
                return {
                    'id': data['id'],
                    'source_url': data.get('source_url', ''),
                    'title': data.get('title', {}).get('rendered', filename)
                }
            else:
                logger.error(f"Errore upload media: HTTP {response.status_code}")
                return {
                    'error': True,
                    'status_code': response.status_code,
                    'message': response.text[:200]
                }
        
        except requests.exceptions.RequestException as e:
            logger.error(f"Errore rete upload media: {e}")
            return {'error': True, 'message': str(e)[:200]}
    
    # ================================================
    # CREAZIONE POST
    # ================================================
    def create_post(self, title: str, content: str, status: str = 'publish',
                   slug: Optional[str] = None, category_ids: Optional[List[int]] = None,
                   tag_ids: Optional[List[int]] = None, featured_media_id: Optional[int] = None) -> Dict[str, Any]:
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
        
        Returns:
            Dict con dati del post creato o errore
        """
        # Validazione parametri
        if not title or not isinstance(title, str):
            return {'error': True, 'message': 'Titolo non valido'}
        
        title = title.strip()
        if len(title) == 0:
            return {'error': True, 'message': 'Titolo non può essere vuoto'}
        
        if not content or not isinstance(content, str):
            return {'error': True, 'message': 'Contenuto non valido'}
        
        content = content.strip()
        if len(content) == 0:
            return {'error': True, 'message': 'Contenuto non può essere vuoto'}
        
        if status not in self.VALID_POST_STATUSES:
            return {'error': True, 'message': f'Status non valido. Consentiti: {self.VALID_POST_STATUSES}'}
        
        if slug and not isinstance(slug, str):
            return {'error': True, 'message': 'Slug non valido'}
        
        endpoint = f"{self.base_url}/{WORDPRESS_API_BASE_PATH}/{WORDPRESS_API_VERSION}/posts"
        
        payload = {
            'title': title,
            'content': content,
            'status': status
        }
        
        # Aggiungi campi opzionali se forniti e validi
        if slug:
            slug = slug.strip()
            if slug:
                payload['slug'] = slug
        
        if category_ids and isinstance(category_ids, list):
            payload['categories'] = [int(c) for c in category_ids if isinstance(c, int)]
        
        if tag_ids and isinstance(tag_ids, list):
            payload['tags'] = [int(t) for t in tag_ids if isinstance(t, int)]
        
        if featured_media_id and isinstance(featured_media_id, int):
            payload['featured_media'] = featured_media_id
        
        try:
            response = requests.post(
                endpoint,
                json=payload,
                headers=self._get_headers(),
                timeout=DEFAULT_TIMEOUT,
                verify=True
            )
            
            if response.status_code == 201:
                return response.json()
            else:
                logger.error(f"Errore creazione post: HTTP {response.status_code}")
                return {
                    'error': True,
                    'status_code': response.status_code,
                    'message': response.text[:200]
                }
        
        except requests.exceptions.RequestException as e:
            logger.error(f"Errore rete creazione post: {e}")
            return {
                'error': True,
                'message': str(e)[:200]
            }


if __name__ == "__main__":
    import database
    
    try:
        database.init_db()
        sites = database.get_all_sites()
        if sites:
            creds = database.get_site_credentials(sites[0]['id'])
            if creds:
                client = WordPressClient(creds)
                result = client.create_post("Test Multi-Sito", "Test di pubblicazione via interfaccia!")
                print(result)
        else:
            print("Nessun sito configurato nel database.")
    except Exception as e:
        logger.error(f"Errore: {e}")
        print(f"Errore: {e}")
