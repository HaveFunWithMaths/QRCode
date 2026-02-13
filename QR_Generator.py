import qrcode
from PIL import Image, ImageDraw
import os

# --- Configuration ---
# BASE_URL should be your server's address. 
# For local testing, use http://127.0.0.1:5000
# In production, this would be https://yourdomain.com
BASE_URL = "https://my-qr-app.onrender.com"

LOGO_PATH = "Logo.png"
OUTPUT_DIR = "generated_qrs"

# Define your tracking IDs and their corresponding names for files
# These IDs must match the keys in server.py (if hardcoded) or be handled dynamically
PLACES = [
    {"id": "gaur_nitai", "name": "Gaur Nitai Home"},
    {"id": "main_entrance", "name": "Main Entrance"},
]

def generate_enhanced_qr(place_id, display_name, logo_path=None):
    """
    Generates a stylized QR code linked to the tracking server.
    """
    # 1. Create the Tracking Link
    tracking_link = f"{BASE_URL}/scan/{place_id}"
    
    print(f"Generating QR for: {display_name} -> {tracking_link}")

    # 2. Setup QR Code parameters
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=4,
    )
    qr.add_data(tracking_link)
    qr.make(fit=True)

    # 3. Create initial QR image with custom colors
    # Using a dark Navy/Charcoal for a premium feel instead of plain black
    qr_img = qr.make_image(fill_color="#1a1a2e", back_color="white").convert('RGB')
    qr_width, qr_height = qr_img.size

    # 4. Add the Logo with better error handling and styling
    if logo_path and os.path.exists(logo_path):
        try:
            logo = Image.open(logo_path)
            
            # Calculate logo size (max 22% to be safe)
            logo_max_size = int(qr_width * 0.22)
            logo.thumbnail((logo_max_size, logo_max_size))
            
            # Create a white background for the logo to make it pop/be readable
            bg_size = (logo.size[0] + 10, logo.size[1] + 10)
            logo_bg = Image.new("RGB", bg_size, "white")
            
            # Paste logo onto white background
            if logo.mode == 'RGBA':
                logo_bg.paste(logo, (5, 5), mask=logo)
            else:
                logo_bg.paste(logo, (5, 5))
            
            # Center the logo_bg on the QR
            pos = ((qr_width - logo_bg.size[0]) // 2, (qr_height - logo_bg.size[1]) // 2)
            qr_img.paste(logo_bg, pos)
            
        except Exception as e:
            print(f"Warning: Could not process logo: {e}")
    else:
        print(f"Note: Logo not found at {logo_path}, generating plain QR.")

    # 5. Save the final image
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        
    safe_name = display_name.lower().replace(" ", "_")
    filename = os.path.join(OUTPUT_DIR, f"qr_{safe_name}.png")
    qr_img.save(filename)
    return filename

def main():
    print("=== Enhanced QR Generator with Analytics ===")
    print(f"Target Server: {BASE_URL}")
    print("-" * 40)
    
    for place in PLACES:
        filepath = generate_enhanced_qr(place["id"], place["name"], LOGO_PATH)
        print(f"Success! Saved to: {filepath}")
    
    print("-" * 40)
    print("\nNext Steps:")
    print(f"1. Start the analytics server: python server.py")
    print(f"2. View scans at: {BASE_URL}/dashboard")

if __name__ == "__main__":
    main()