import os
from pathlib import Path
from PIL import Image
from modules.image_optimizer import ImageOptimizer

def create_test_image(path, color="red", size=(1000, 1000)):
    img = Image.new("RGB", size, color=color)
    img.save(path)
    print(f"Test image created: {path} ({os.path.getsize(path)} bytes)")

def run_test():
    optimizer = ImageOptimizer()
    test_img_path = "test_image.jpg"
    
    try:
        # 1. Create dummy image
        create_test_image(test_img_path)
        original_size = os.path.getsize(test_img_path)
        
        print("\n--- Testing Mode: Compression + WebP (Quality 50) ---")
        results = optimizer.optimize(test_img_path, quality=50, mode="compressione_webp")
        
        if results:
            if results['optimized']:
                opt_size = os.path.getsize(results['optimized'])
                print(f"Optimized JPG: {opt_size} bytes ({ (opt_size/original_size)*100:.2f}% of original)")
            
            if results['webp']:
                webp_size = os.path.getsize(results['webp'])
                print(f"WebP version: {webp_size} bytes ({ (webp_size/original_size)*100:.2f}% of original)")
        else:
            print("Optimization failed!")

        print("\n--- Testing Mode: Solo Compressione (Quality 90) ---")
        results_solo = optimizer.optimize(test_img_path, quality=90, mode="solo_compressione")
        if results_solo and results_solo['optimized']:
            solo_size = os.path.getsize(results_solo['optimized'])
            print(f"Optimized JPG (High Qual): {solo_size} bytes")
            print(f"WebP generated? {'Yes' if results_solo['webp'] else 'No'}")

    finally:
        if os.path.exists(test_img_path):
            os.remove(test_img_path)
        # Cleanup temp dirs
        optimizer.cleanup("test_image")

if __name__ == "__main__":
    run_test()
