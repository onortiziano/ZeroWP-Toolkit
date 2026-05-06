import streamlit.components.v1 as components
import os

# Percorso alla directory frontend del componente
_COMPONENT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frontend")

# Dichiarazione del componente Streamlit (static, senza dev server)
_component_func = components.declare_component("quill_editor", path=_COMPONENT_PATH)


def quill_editor(placeholder="Scrivi qui...", height=450, key=None):
    """
    Editor Quill bidirezionale con switch Visuale/HTML.
    
    Ritorna direttamente l'HTML del contenuto come stringa Python,
    pronto per essere inviato a WordPress.
    
    Args:
        placeholder: Testo placeholder dell'editor
        height: Altezza dell'iframe in pixel
        key: Chiave univoca Streamlit per il componente
    
    Returns:
        str: Contenuto HTML dell'editor
    """
    value = _component_func(
        placeholder=placeholder,
        height=height,
        key=key,
        default=""
    )
    return value if value else ""
