import streamlit as st
import streamlit.components.v1 as components
import database
from wp_client import WordPressClient
import os

# Configurazione Pagina
st.set_page_config(page_title="ZeroWP-Toolkit", page_icon="🦀", layout="centered")

# Inizializzazione Database
database.init_db()

st.title("🦀 ZeroWP-Toolkit")
st.markdown("L'interfaccia snella per i tuoi blog WordPress.")

# Creazione Tab
tab_editor, tab_sites = st.tabs(["✍️ Editor", "🌐 Gestione Siti"])

# --- TAB EDITOR ---
with tab_editor:
    st.header("Crea nuovo articolo")
    
    # Recupero siti per il dropdown
    sites = database.get_all_sites()
    
    if not sites:
        st.warning("⚠️ Nessun sito configurato. Vai alla tab 'Gestione Siti' per aggiungerne uno!")
    else:
        # Selezione Sito
        site_options = {site['site_name']: site['id'] for site in sites}
        selected_site_name = st.selectbox("Seleziona il sito di destinazione", options=list(site_options.keys()))
        selected_site_id = site_options[selected_site_name]
        
        # Titolo
        title = st.text_input("Titolo dell'articolo", placeholder="Inserisci un titolo accattivante...")
        
        # --- INTEGRAZIONE TIPTAP ---
        st.subheader("🎨 Editor Visuale")
        st.info("Scrivi qui il tuo articolo, usa i tasti per formattare, poi clicca **'📋 Copia HTML'** e incollalo nel campo sottostante.")
        
        # Caricamento file HTML dell'editor
        current_dir = os.path.dirname(os.path.abspath(__file__))
        editor_path = os.path.join(current_dir, "tiptap_editor.html")
        if os.path.exists(editor_path):
            with open(editor_path, "r", encoding="utf-8") as f:
                editor_html = f.read()
            
            # Iniezione credenziali per l'upload immagini
            creds = database.get_site_credentials(selected_site_id)
            editor_html = editor_html.replace("{{WP_URL}}", creds['site_url'])
            editor_html = editor_html.replace("{{WP_USER}}", creds['user'])
            editor_html = editor_html.replace("{{WP_PASS}}", creds['app_pass'])
            
            components.html(editor_html, height=500)
        else:
            st.error("Errore: File dell'editor non trovato.")

        # Campo Contenuto (dove l'utente incolla l'HTML di Tiptap)
        content = st.text_area("Contenuto finale (Incolla l'HTML di Tiptap qui)", placeholder="Incolla qui l'HTML generato dall'editor...", height=200)
        
        # Metadati in un expander
        with st.expander("⚙️ Impostazioni Avanzate"):
            status = st.selectbox("Stato del post", options=["publish", "draft", "pending"], 
                                    format_func=lambda x: {"publish": "Pubblicato", "draft": "Bozza", "pending": "In attesa"}[x])
            st.info("Al momento supportiamo Titolo, Contenuto e Stato. Altre opzioni in arrivo!")

        # Pulsante Pubblica
        if st.button("🚀 Pubblica Articolo", use_container_width=True):
            if not title or not content:
                st.error("Errore: Titolo e Contenuto sono obbligatori!")
            else:
                with st.spinner("Invio in corso su WordPress..."):
                    try:
                        # Recupero credenziali del sito scelto
                        creds = database.get_site_credentials(selected_site_id)
                        client = WordPressClient(creds)
                        
                        # Invio post
                        result = client.create_post(title, content, status=status)
                        
                        if 'error' not in result:
                            st.success(f"✅ Articolo pubblicato con successo! ID: {result['id']}")
                            st.balloons()
                        else:
                            st.error(f"❌ Errore WordPress: {result.get('message', 'Errore sconosciuto')}")
                    except Exception as e:
                        st.error(f"💥 Errore critico: {str(e)}")

# --- TAB GESTIONE SITI ---
with tab_sites:
    st.header("Configura i tuoi siti")
    
    # Form per aggiungere sito
    with st.form("add_site_form", clear_on_submit=True):
        st.subheader("Aggiungi/Aggiorna Sito")
        s_name = st.text_input("Nome Identificativo (es. Blog Personale)")
        s_url = st.text_input("URL del Blog (es. https://miosito.it)")
        s_user = st.text_input("Username WordPress")
        s_pass = st.text_input("App Password", type="password")
        
        submit_site = st.form_submit_button("Salva Sito")
        
        if submit_site:
            if s_name and s_url and s_user and s_pass:
                database.save_site(s_name, s_user, s_pass, s_url)
                st.success(f"Sito '{s_name}' salvato correttamente!")
                st.rerun()
            else:
                st.error("Per favore, compila tutti i campi.")

    st.divider()
    
    # Lista Siti
    st.subheader("Siti Salvati")
    current_sites = database.get_all_sites()
    
    if not current_sites:
        st.write("Nessun sito salvato.")
    else:
        for site in current_sites:
            col1, col2 = st.columns([3, 1])
            with col1:
                st.write(f"**{site['site_name']}**")
            with col2:
                if st.button("Elimina", key=f"del_{site['id']}"):
                    database.delete_site(site['id'])
                    st.rerun()