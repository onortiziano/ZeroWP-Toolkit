import requests
import base64
import database
import json

def debug_wordpress():
    print("--- START DEBUG WP ---")
    try:
        sites = database.get_all_sites()
        if not sites:
            print("❌ Nessun sito trovato nel database.")
            return

        # Testiamo il primo sito trovato
        site_id = sites[0]['id']
        creds = database.get_site_credentials(site_id)
        
        url = creds['blog_url'].rstrip('/')
        user = creds['username']
        password = creds['app_password']
        
        print(f"\n🌐 Sito: {creds['site_name']}")
        print(f"🔗 URL: {url}")
        print(f"👤 User: {user}")
        print(f"🔑 Password (primi 4 char): {password[:4]}... (lunghezza: {len(password)})")

        # 1. Costruzione Auth Standard
        auth_str = f"{user}:{password}"
        encoded_auth = base64.b64encode(auth_str.encode('utf-8')).decode('utf-8')
        headers = {
            'Authorization': f'Basic {encoded_auth}',
            'Content-Type': 'application/json'
        }

        # 2. Costruzione Auth Clean (Rimuove spazi)
        password_clean = password.replace(' ', '')
        auth_str_clean = f"{user}:{password_clean}"
        encoded_auth_clean = base64.b64encode(auth_str_clean.encode('utf-8')).decode('utf-8')
        headers_clean = {
            'Authorization': f'Basic {encoded_auth_clean}',
            'Content-Type': 'application/json'
        }

        # 3. Test /users/me (Chi sono?) - Standard
        print("\n--- Test 1a: Verifica Identità (Standard) ---")
        me_url = f"{url}/wp-json/wp/v2/users/me"
        response_me = requests.get(me_url, headers=headers, timeout=15)
        print(f"Status: {response_me.status_code}")
        print(f"Response: {response_me.text}")

        # 4. Test /users/me (Chi sono?) - Clean Password
        print("\n--- Test 1b: Verifica Identità (Password Clean) ---")
        response_me_clean = requests.get(me_url, headers=headers_clean, timeout=15)
        print(f"Status: {response_me_clean.status_code}")
        print(f"Response: {response_me_clean.text}")

        # 5. Test creazione post (Standard)
        print("\n--- Test 2: Creazione Post (Standard) ---")
        post_url = f"{url}/wp-json/wp/v2/posts"
        payload = {
            'title': 'Debug ZeroWP',
            'content': 'Test di debug completo',
            'status': 'publish'
        }
        response_post = requests.post(post_url, json=payload, headers=headers, timeout=15)
        print(f"Status: {response_post.status_code}")
        print(f"Response: {response_post.text}")
        print(f"Headers: {response_post.headers}")

    except Exception as e:
        print(f"💥 Errore durante il debug: {str(e)}")
    print("\n--- END DEBUG WP ---")

if __name__ == '__main__':
    debug_wordpress()