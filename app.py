import streamlit as st
import database
import logging
from wp_client import WordPressClient
from components.quill_editor import quill_editor

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configurazione Pagina
st.set_page_config(page_title="ZeroWP-Toolkit", page_icon="🦀", layout="centered")

# Inizializzazione Database
try:
    database.init_db()
except Exception as e:
    logger.error(f"Errore inizializzazione database: {e}")
    st.error("❌ Errore inizializzazione database. Contatta l'amministratore.")
    st.stop()

st.title("🦀 ZeroWP-Toolkit")
st.markdown("L'interfaccia snella per i tuoi blog WordPress.")

# Creazione Tab
tab_editor, tab_sites = st.tabs(["✍️ Editor", "🌐 Gestione Siti"])

# --- TAB EDITOR ---
with tab_editor:
    st.header("Crea nuovo articolo")
    
    # Recupero siti per il dropdown
    try:
        sites = database.get_all_sites()
    except Exception as e:
        logger.error(f"Errore recupero siti: {e}")
        st.error("❌ Errore nel recupero dei siti")
        sites = []
    
    if not sites:
        st.warning("⚠️ Nessun sito configurato. Vai alla tab 'Gestione Siti' per aggiungerne uno!")
    else:
        # Selezione Sito
        site_options = {site['site_name']: site['id'] for site in sites}
        selected_site_name = st.selectbox("Seleziona il sito di destinazione", options=list(site_options.keys()))
        selected_site_id = site_options[selected_site_name]
        
        # Titolo
        title = st.text_input("Titolo dell'articolo", placeholder="Inserisci un titolo accattivante...")
        
        # --- EDITOR CON SWITCH VISUALE/HTML ---
        st.subheader("🎨 Contenuto Articolo")
        st.caption("Usa il toggle **Visuale / HTML** nell'editor per switchare modalità. Il contenuto viene inviato automaticamente.")
        
        # Il custom component ritorna direttamente l'HTML come stringa Python
        content = quill_editor(
            placeholder="Scrivi il tuo articolo qui...",
            height=450,
            key="article_editor"
        )
        
        # Metadati in un expander
        with st.expander("⚙️ Impostazioni Avanzate"):
            # --- Stato del post ---
            status_options = {
                "publish": "Pubblicato",
                "draft": "Bozza",
                "pending": "In attesa"
            }
            status = st.selectbox(
                "Stato del post",
                options=list(status_options.keys()),
                format_func=lambda x: status_options[x]
            )
            
            st.divider()
            
            # --- Slug (URL) ---
            slug = st.text_input(
                "🔗 Slug URL", 
                placeholder="es. il-mio-articolo-fantastico",
                help="Il permalink dell'articolo. Se lasciato vuoto, WordPress lo genererà dal titolo."
            )
            
            st.divider()
            
            # --- Categorie (recuperate dal sito WP + creazione nuove) ---
            st.markdown("**📂 Categorie**")
            
            # Recupero credenziali per le API
            wp_categories = []
            wp_tags_existing = []
            client_preview = None
            
            try:
                creds = database.get_site_credentials(selected_site_id)
                if creds:
                    client_preview = WordPressClient(creds)
                    
                    # Fetch categorie
                    try:
                        wp_categories = client_preview.get_categories()
                    except Exception as e:
                        logger.warning(f"Errore recupero categorie: {e}")
                        wp_categories = []
                    
                    # Fetch tag esistenti
                    try:
                        wp_tags_existing = client_preview.get_tags()
                    except Exception as e:
                        logger.warning(f"Errore recupero tag: {e}")
                        wp_tags_existing = []
            except Exception as e:
                logger.error(f"Errore recupero credenziali: {e}")
                st.error("⚠️ Impossibile recuperare le credenziali del sito")
            
            if wp_categories:
                cat_options = {cat['name']: cat['id'] for cat in wp_categories}
                selected_cats = st.multiselect(
                    "Seleziona categorie esistenti",
                    options=list(cat_options.keys()),
                    help="Seleziona una o più categorie esistenti."
                )
                selected_cat_ids = [cat_options[name] for name in selected_cats]
            else:
                st.caption("ℹ️ Nessuna categoria trovata sul sito (o sito non raggiungibile).")
                selected_cat_ids = []
            
            new_cats_input = st.text_input(
                "➕ Crea nuove categorie",
                placeholder="categoria1, categoria2",
                help="Separa le nuove categorie con la virgola. Verranno create automaticamente su WordPress."
            )
            
            st.divider()
            
            # --- Tag ---
            st.markdown("**🏷️ Tag**")
            
            # Mostra tag esistenti come suggerimento
            if wp_tags_existing:
                tag_names_str = ", ".join([t['name'] for t in wp_tags_existing[:20]])
                st.caption(f"Tag esistenti: _{tag_names_str}_")
            
            tags_input = st.text_input(
                "Inserisci i tag",
                placeholder="tag1, tag2, tag3",
                help="Separa i tag con la virgola. I tag inesistenti verranno creati automaticamente."
            )
            
            st.divider()
            
            # --- Immagine in Evidenza ---
            st.markdown("**🖼️ Immagine in Evidenza**")
            featured_image = st.file_uploader(
                "Carica l'immagine in evidenza",
                type=["jpg", "jpeg", "png", "gif", "webp"],
                help="L'immagine verrà caricata su WordPress come media e impostata come featured image."
            )
            
            if featured_image is not None:
                image_name = getattr(featured_image, "name", "immagine")
                st.image(featured_image, caption=f"📷 {image_name}", use_column_width=True)

        # Pulsante Pubblica
        if st.button("🚀 Pubblica Articolo", use_container_width=True):
            if not title or not content:
                st.error("Errore: Titolo e Contenuto sono obbligatori!")
            else:
                with st.spinner("Invio in corso su WordPress..."):
                    try:
                        # Recupero credenziali del sito scelto
                        creds = database.get_site_credentials(selected_site_id)
                        if not creds:
                            st.error("❌ Credenziali non trovate per il sito selezionato. Riconfiguralo nella tab 'Gestione Siti'.")
                        else:
                            try:
                                client = WordPressClient(creds)
                            except ValueError as e:
                                logger.error(f"Errore creazione client: {e}")
                                st.error(f"❌ Errore di configurazione: {e}")
                            else:
                                # Resolve categorie (crea quelle nuove)
                                new_cat_ids = []
                                if new_cats_input:
                                    new_cat_names = [c.strip() for c in new_cats_input.split(',') if c.strip()]
                                    if new_cat_names:
                                        with st.spinner("Creazione categorie..."):
                                            new_cat_ids = client.resolve_categories(new_cat_names)
                                            selected_cat_ids.extend(new_cat_ids)
                                
                                # Resolve tag (crea quelli nuovi automaticamente)
                                tag_ids = []
                                if tags_input:
                                    tag_names = [t.strip() for t in tags_input.split(',') if t.strip()]
                                    if tag_names:
                                        with st.spinner("Creazione tag..."):
                                            tag_ids = client.resolve_tags(tag_names)
                                
                                # Upload immagine in evidenza
                                featured_media_id = None
                                if featured_image:
                                    with st.spinner(f"Upload immagine: {featured_image.name}..."):
                                        media_result = client.upload_media(
                                            featured_image.getvalue(),
                                            featured_image.name
                                        )
                                        if 'error' in media_result:
                                            st.warning(f"⚠️ Upload immagine fallito: {media_result.get('message', 'Errore')}")
                                        else:
                                            featured_media_id = media_result['id']
                                            st.caption(f"✅ Immagine caricata (ID: {featured_media_id})")
                                
                                # Invio post con tutti i metadati
                                result = client.create_post(
                                    title=title,
                                    content=content,
                                    status=status,
                                    slug=slug if slug else None,
                                    category_ids=selected_cat_ids if selected_cat_ids else None,
                                    tag_ids=tag_ids if tag_ids else None,
                                    featured_media_id=featured_media_id
                                )
                                
                                if 'error' not in result:
                                    post_url = result.get('link', '')
                                    st.success(f"✅ Articolo pubblicato con successo! ID: {result['id']}")
                                    if post_url:
                                        st.markdown(f"🔗 [Visualizza articolo]({post_url})")
                                    st.balloons()
                                    logger.info(f"Post pubblicato: ID {result['id']}")
                                else:
                                    st.error(f"❌ Errore WordPress: {result.get('message', 'Errore sconosciuto')}")
                                    logger.error(f"Errore creazione post: {result.get('message')}")
                    except Exception as e:
                        st.error(f"💥 Errore critico: {str(e)}")
                        logger.error(f"Errore critico: {e}", exc_info=True)

# --- TAB GESTIONE SITI ---
with tab_sites:
    st.header("Configura i tuoi siti")
    
    # Form per aggiungere sito
    with st.form("add_site_form", clear_on_submit=True):
        st.subheader("Aggiungi/Aggiorna Sito")
        site_name = st.text_input("Nome Identificativo (es. Blog Personale)")
        blog_url = st.text_input("URL del Blog (es. https://miosito.it)")
        wordpress_user = st.text_input("Username WordPress")
        app_password = st.text_input("App Password", type="password")
        
        submit_site = st.form_submit_button("Salva Sito")
        
        if submit_site:
            if site_name and blog_url and wordpress_user and app_password:
                try:
                    database.save_site(site_name, wordpress_user, app_password, blog_url)
                    st.success(f"Sito '{site_name}' salvato correttamente!")
                    logger.info(f"Sito salvato: {site_name}")
                    st.rerun()
                except ValueError as e:
                    st.error(f"❌ Errore validazione: {e}")
                    logger.warning(f"Errore validazione sito: {e}")
                except Exception as e:
                    st.error(f"❌ Errore salvataggio: {e}")
                    logger.error(f"Errore salvataggio sito: {e}")
            else:
                st.error("Per favore, compila tutti i campi.")

    st.divider()
    
    # Lista Siti
    st.subheader("Siti Salvati")
    try:
        current_sites = database.get_all_sites()
    except Exception as e:
        logger.error(f"Errore recupero siti: {e}")
        st.error("❌ Errore nel recupero dei siti salvati")
        current_sites = []
    
    if not current_sites:
        st.write("Nessun sito salvato.")
    else:
        for site in current_sites:
            col1, col2 = st.columns([3, 1])
            with col1:
                st.write(f"**{site['site_name']}**")
            with col2:
                if st.button("Elimina", key=f"del_{site['id']}"):
                    try:
                        database.delete_site(site['id'])
                        st.success(f"Sito '{site['site_name']}' eliminato")
                        logger.info(f"Sito eliminato: {site['site_name']}")
                        st.rerun()
                    except Exception as e:
                        st.error(f"❌ Errore eliminazione: {e}")
                        logger.error(f"Errore eliminazione sito: {e}")
