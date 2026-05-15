import os
import subprocess
import shutil
from pathlib import Path

class ImageOptimizer:
    """
    Gestisce la pipeline di ottimizzazione immagini: 
    Compressione Originale e/o Conversione WebP.
    """
    def __init__(self, temp_dir="/tmp/zerowp_optimizer"):
        self.temp_dir = Path(temp_dir)
        self.temp_dir.mkdir(parents=True, exist_ok=True)

    def optimize(self, input_path, quality=80, mode="compressione_webp"):
        """
        Applica la pipeline di ottimizzazione.
        mode: "solo_compressione" oppure "compressione_webp"
        Restituisce un dizionario con i path dei file generati.
        """
        input_path = Path(input_path)
        filename = input_path.name
        stem = input_path.stem
        ext = input_path.suffix.lower()
        
        file_work_dir = self.temp_dir / stem
        file_work_dir.mkdir(exist_ok=True)
        
        # Copia l'originale nel workspace per non toccare il file sorgente
        work_file = file_work_dir / filename
        shutil.copy2(input_path, work_file)
        
        results = {
            'original': input_path, # Puntiamo al file originale caricato
            'optimized': None,
            'webp': None
        }

        try:
            # 1. Ottimizzazione Originale
            if ext in ['.jpg', '.jpeg']:
                subprocess.run(['jpegoptim', '--strip-all', '-m', str(quality), str(work_file)], 
                               check=True, capture_output=True)
                results['optimized'] = work_file
            
            elif ext in ['.png']:
                # per png usiamo optipng (non supporta qualità numerica come jpg, ma è lossless/efficiente)
                subprocess.run(['optipng', '-o2', str(work_file)], 
                               check=True, capture_output=True)
                results['optimized'] = work_file

            # 2. Conversione WebP (solo se richiesto)
            if mode == "compressione_webp" and ext in ['.jpg', '.jpeg', '.png']:
                webp_path = file_work_dir / f"{stem}.webp"
                subprocess.run(['cwebp', '-q', str(quality), str(work_file), '-o', str(webp_path)], 
                               check=True, capture_output=True)
                results['webp'] = webp_path

            return results

        except subprocess.CalledProcessError as e:
            print(f"Errore durante l'ottimizzazione di {filename}: {e}")
            return None

    def cleanup(self, stem):
        """Rimuove i file temporanei per un determinato file."""
        file_work_dir = self.temp_dir / stem
        if file_work_dir.exists():
            shutil.rmtree(file_work_dir)
