import streamlit as st
import database
from wp_client import WordPressClient
from components.quill_editor import quill_editor
from pathlib import Path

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
            status = st.selectbox("Stato del post", options=["publish", "draft", "pending"], 
                                    format_func=lambda x: {"publish": "Pubblicato", "draft": "Bozza", "pending": "In attesa"}[x])
            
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
            creds = database.get_site_credentials(selected_site_id)
            wp_categories = []
            wp_tags_existing = []
            
            if creds:
                client_preview = WordPressClient(creds)
                
                # Fetch categorie
                try:
                    wp_categories = client_preview.get_categories()
                except Exception:
                    wp_categories = []
                
                # Fetch tag esistenti
                try:
                    wp_tags_existing = client_preview.get_tags()
                except Exception:
                    wp_tags_existing = []
            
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
            
            # Recupero impostazioni ottimizzazione
            image_optimization_enabled = database.get_setting("image_optimization_enabled", "False") == "True"
            image_quality = int(database.get_setting("image_quality", "80"))
            image_mode = database.get_setting("image_mode", "compressione_webp")

            # Checkbox per abilitare/disabilitare
            image_optimization_enabled = st.checkbox(
                "Abilita Ottimizzazione Immagini (Compressione + ottimizzazione WebP)",
                value=image_optimization_enabled
            )

            if image_optimization_enabled:
                image_quality = st.slider(
                    "Livello di qualità (solo per JPG)",
                    min_value=1,
                    max_value=100,
                    value=image_quality
                )
                image_mode = st.radio(
                    "Modalità di ottimizzazione",
                    options=["solo_compressione", "compressione_webp"],
                    format_func=lambda x: {
                        "solo_compressione": "Solo compressione (mantieni formato originale)",
                        "compressione_webp": "Compressione + WebP (formato moderno)"
                    }[x],
                    index=1 if image_mode == "compressione_webp" else 0
                )

            # Salva le impostazioni ogni volta che cambiano
            database.set_setting("image_optimization_enabled", str(image_optimization_enabled))
            database.set_setting("image_quality", str(image_quality))
            database.set_setting("image_mode", image_mode)

            featured_image = st.file_uploader(
                "Carica l'immagine in evidenza",
                type=["jpg", "jpeg", "png", "gif", "webp"],
                help="L'immagine verrà caricata su WordPress come media e impostata come featured image."
            )
            
            if featured_image is not None:
                image_name = getattr(featured_image, "name", "immagine")
                st.image(featured_image, caption=f"📷 {image_name}", use_container_width=True)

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
                            client = WordPressClient(creds)
                            
                            # Resolve categorie (crea quelle nuove)
                            if new_cats_input:
                                new_cat_names = [c.strip() for c in new_cats_input.split(',') if c.strip()]
                                with st.spinner("Creazione categorie..."):
                                    new_cat_ids = client.resolve_categories(new_cat_names)
                                    selected_cat_ids.extend(new_cat_ids)
                            
                            # Resolve tag (crea quelli nuovi automaticamente)
                            tag_ids = []
                            if tags_input:
                                tag_names = [t.strip() for t in tags_input.split(',') if t.strip()]
                                with st.spinner("Creazione tag..."):
                                    tag_ids = client.resolve_tags(tag_names)
                            
                            # --- LOGICA UPLOAD IMMAGINE ---
                            featured_media_id = None
                            if featured_image:
                                # 1. Carica l'ORIGINALE su WordPress (per averlo in libreria)
                                original_media = client.upload_media(
                                    featured_image.getvalue(),
                                    featured_image.name
                                )
                                
                                if 'error' in original_media:
                                    st.warning(f"⚠️ Upload immagine originale fallito: {original_media.get('message', 'Errore')}")
                                else:
                                    st.caption(f"✅ Immagine originale salvata in libreria (ID: {original_media['id']})")
                                    
                                    # 2. Se l'ottimizzazione è abilitata, processa e carica le versioni ottimizzate
                                    if image_optimization_enabled:
                                        from modules.image_optimizer import ImageOptimizer
                                        optimizer = ImageOptimizer()
                                        
                                        # Salva temporaneamente il file caricato
                                        temp_input = f"/tmp/{featured_image.name}"
                                        with open(temp_input, "wb") as f:
                                            f.write(featured_image.getvalue())
                                        
                                        # Ottimizza
                                        optimized_files = optimizer.optimize(
                                            temp_input,
                                            quality=image_quality,
                                            mode=image_mode
                                        )
                                        
                                        if optimized_files:
                                            # Carica la versione ottimizzata (JPG/PNG)
                                            if optimized_files['optimized']:
                                                with open(optimized_files['optimized'], "rb") as f:
                                                    opt_media = client.upload_media(
                                                        f.read(),
                                                        optimized_files['optimized'].name
                                                    )
                                                    if 'error' not in opt_media:
                                                        featured_media_id = opt_media['id']
                                                        st.caption(f"✅ Versione ottimizzata caricata (ID: {featured_media_id})")
                                            
                                            # Carica la versione WebP (se generata)
                                            if optimized_files['webp']:
                                                with open(optimized_files['webp'], "rb") as f:
                                                    webp_media = client.upload_media(
                                                        f.read(),
                                                        optimized_files['webp'].name
                                                    )
                                                    if 'error' not in webp_media:
                                                        # Se abbiamo caricato WebP, lo usiamo come featured image
                                                        featured_media_id = webp_media['id']
                                                        st.caption(f"✅ Versione WebP caricata (ID: {webp_media['id']})")
                                            
                                            # Pulizia
                                            optimizer.cleanup(Path(temp_input).stem)
                                    else:
                                        # Se l'ottimizzazione è disabilitata, usa l'originale come featured image
                                        featured_media_id = original_media['id']
                            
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
                database.save_site(s_name, s_url, s_user, s_pass)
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
