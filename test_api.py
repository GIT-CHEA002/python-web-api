"""
Test script to send mock face recognition data to the Render API.
This allows testing without needing deepface/tensorflow installed.
"""

import requests
import base64
import json
import time
import os
from datetime import datetime

# ────────────────────────────────────────────────────────────────────────────
# Configuration
# ────────────────────────────────────────────────────────────────────────────

# Use your Render API URL
API_URL = "https://python-web-api-hd4b.onrender.com"
# For local testing: API_URL = "http://127.0.0.1:5000"

DATABASE_DIR = r"D:\PythonIOT\database"
PEOPLE = []

# Load people from database directory
for person_name in os.listdir(DATABASE_DIR):
    person_path = os.path.join(DATABASE_DIR, person_name)
    if os.path.isdir(person_path):
        PEOPLE.append(person_name)

print(f"[TEST] Loaded {len(PEOPLE)} people from database:")
for person in PEOPLE:
    print(f"  - {person}")

# ────────────────────────────────────────────────────────────────────────────
# Helper Functions
# ────────────────────────────────────────────────────────────────────────────

def create_mock_image_base64():
    """Create a minimal valid JPEG base64 for testing."""
    # Minimal 1x1 JPEG
    jpeg_bytes = bytes([
        0xFF, 0xD8, 0xFF, 0xE0, 0x00, 0x10, 0x4A, 0x46,
        0x49, 0x46, 0x00, 0x01, 0x01, 0x00, 0x00, 0x01,
        0x00, 0x01, 0x00, 0x00, 0xFF, 0xDB, 0x00, 0x43,
        0x00, 0x08, 0x06, 0x06, 0x07, 0x06, 0x05, 0x08,
        0x07, 0x07, 0x07, 0x09, 0x09, 0x08, 0x0A, 0x0C,
        0x14, 0x0D, 0x0C, 0x0B, 0x0B, 0x0C, 0x19, 0x12,
        0x13, 0x0F, 0x14, 0x1D, 0x1A, 0x1F, 0x1E, 0x1D,
        0x1A, 0x1C, 0x1C, 0x20, 0x24, 0x2E, 0x27, 0x20,
        0x22, 0x2C, 0x23, 0x1C, 0x1C, 0x28, 0x37, 0x29,
        0x2C, 0x30, 0x31, 0x34, 0x34, 0x34, 0x1F, 0x27,
        0x39, 0x3D, 0x38, 0x32, 0x3C, 0x2E, 0x33, 0x34,
        0x32, 0xFF, 0xC0, 0x00, 0x0B, 0x08, 0x00, 0x01,
        0x00, 0x01, 0x01, 0x01, 0x11, 0x00, 0xFF, 0xC4,
        0x00, 0x1F, 0x00, 0x00, 0x01, 0x05, 0x01, 0x01,
        0x01, 0x01, 0x01, 0x01, 0x00, 0x00, 0x00, 0x00,
        0x00, 0x00, 0x00, 0x00, 0x01, 0x02, 0x03, 0x04,
        0x05, 0x06, 0x07, 0x08, 0x09, 0x0A, 0x0B, 0xFF,
        0xC4, 0x00, 0xB5, 0x10, 0x00, 0x02, 0x01, 0x03,
        0x03, 0x02, 0x04, 0x03, 0x05, 0x05, 0x04, 0x04,
        0x00, 0x00, 0x01, 0x7D, 0x01, 0x02, 0x03, 0x00,
        0x04, 0x11, 0x05, 0x12, 0x21, 0x31, 0x41, 0x06,
        0x13, 0x51, 0x61, 0x07, 0x22, 0x71, 0x14, 0x32,
        0x81, 0x91, 0xA1, 0x08, 0x23, 0x42, 0xB1, 0xC1,
        0x15, 0x52, 0xD1, 0xF0, 0x24, 0x33, 0x62, 0x72,
        0x82, 0x09, 0x0A, 0x16, 0x17, 0x18, 0x19, 0x1A,
        0x25, 0x26, 0x27, 0x28, 0x29, 0x2A, 0x34, 0x35,
        0x36, 0x37, 0x38, 0x39, 0x3A, 0x43, 0x44, 0x45,
        0x46, 0x47, 0x48, 0x49, 0x4A, 0x53, 0x54, 0x55,
        0x56, 0x57, 0x58, 0x59, 0x5A, 0x63, 0x64, 0x65,
        0x66, 0x67, 0x68, 0x69, 0x6A, 0x73, 0x74, 0x75,
        0x76, 0x77, 0x78, 0x79, 0x7A, 0x83, 0x84, 0x85,
        0x86, 0x87, 0x88, 0x89, 0x8A, 0x92, 0x93, 0x94,
        0x95, 0x96, 0x97, 0x98, 0x99, 0x9A, 0xA2, 0xA3,
        0xA4, 0xA5, 0xA6, 0xA7, 0xA8, 0xA9, 0xAA, 0xB2,
        0xB3, 0xB4, 0xB5, 0xB6, 0xB7, 0xB8, 0xB9, 0xBA,
        0xC2, 0xC3, 0xC4, 0xC5, 0xC6, 0xC7, 0xC8, 0xC9,
        0xCA, 0xD2, 0xD3, 0xD4, 0xD5, 0xD6, 0xD7, 0xD8,
        0xD9, 0xDA, 0xE1, 0xE2, 0xE3, 0xE4, 0xE5, 0xE6,
        0xE7, 0xE8, 0xE9, 0xEA, 0xF1, 0xF2, 0xF3, 0xF4,
        0xF5, 0xF6, 0xF7, 0xF8, 0xF9, 0xFA, 0xFF, 0xDA,
        0x00, 0x08, 0x01, 0x01, 0x00, 0x00, 0x3F, 0x00,
        0xFB, 0xD3, 0xFF, 0xD9
    ])
    return base64.b64encode(jpeg_bytes).decode('utf-8')


def send_recognition_data(faces):
    """
    Send recognition data to the API.
    
    faces: list of dicts with 'name', 'confidence', 'distance'
    """
    payload = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "image": create_mock_image_base64(),
        "faces": faces
    }
    
    try:
        response = requests.post(
            f"{API_URL}/api/recognition",
            json=payload,
            timeout=10
        )
        
        print(f"✅ POST /api/recognition")
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.json()}")
        return True
        
    except Exception as e:
        print(f"❌ Error sending to API: {e}")
        return False


def get_api_status():
    """Check if API is alive."""
    try:
        response = requests.get(f"{API_URL}/api/health", timeout=5)
        data = response.json()
        print(f"✅ API Status:")
        print(f"   Status: {data.get('status')}")
        print(f"   Total Entries: {data.get('total_entries')}")
        print(f"   Telegram Configured: {data.get('telegram_ok')}")
        return True
    except Exception as e:
        print(f"❌ Cannot reach API: {e}")
        print(f"   Make sure your API is running or check the URL: {API_URL}")
        return False


def get_latest_result():
    """Fetch the latest recognition result."""
    try:
        response = requests.get(f"{API_URL}/api/latest", timeout=5)
        data = response.json()
        if data:
            print(f"✅ Latest Result:")
            print(f"   Timestamp: {data.get('timestamp')}")
            print(f"   Faces: {[f['name'] for f in data.get('faces', [])]}")
        else:
            print(f"   No results yet")
        return data
    except Exception as e:
        print(f"❌ Error fetching latest: {e}")
        return None


# ────────────────────────────────────────────────────────────────────────────
# Main Test Menu
# ────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("\n" + "="*70)
    print("  PythonIOT API Test Script")
    print("="*70)
    print(f"\nAPI URL: {API_URL}\n")
    
    # Check API is alive
    if not get_api_status():
        print("\n⚠️  API is not responding. Make sure Render service is running.")
        exit(1)
    
    print("\n" + "="*70)
    print("Test Options:")
    print("="*70)
    print("1. Send test data with 1 random person")
    print("2. Send test data with all people")
    print("3. Send test data with unknown face")
    print("4. Get latest result")
    print("5. Get all results")
    print("6. Continuous test (sends data every 5 seconds)")
    print("0. Exit")
    
    while True:
        print()
        choice = input("Enter choice (0-6): ").strip()
        
        if choice == "0":
            print("Exiting...")
            break
            
        elif choice == "1":
            # Single random person
            if PEOPLE:
                person = PEOPLE[0]
                faces = [{"name": person, "confidence": 0.95, "distance": 0.05}]
                send_recognition_data(faces)
            else:
                print("❌ No people in database")
                
        elif choice == "2":
            # All people
            if PEOPLE:
                faces = [
                    {"name": person, "confidence": 0.90 + (i * 0.01), "distance": 0.05 + (i * 0.01)}
                    for i, person in enumerate(PEOPLE[:3])  # Limit to 3 for testing
                ]
                send_recognition_data(faces)
            else:
                print("❌ No people in database")
                
        elif choice == "3":
            # Unknown face
            faces = [{"name": "Unknown", "confidence": 0.0, "distance": 0.95}]
            send_recognition_data(faces)
            
        elif choice == "4":
            get_latest_result()
            
        elif choice == "5":
            try:
                response = requests.get(f"{API_URL}/api/results?limit=5")
                results = response.json()
                print(f"\n✅ Latest 5 Results:")
                for i, result in enumerate(results, 1):
                    print(f"   {i}. {result['timestamp']} - {[f['name'] for f in result.get('faces', [])]}")
            except Exception as e:
                print(f"❌ Error: {e}")
                
        elif choice == "6":
            print("Starting continuous test (Press Ctrl+C to stop)...")
            try:
                counter = 0
                while True:
                    counter += 1
                    if PEOPLE:
                        person = PEOPLE[counter % len(PEOPLE)]
                        faces = [{"name": person, "confidence": 0.92, "distance": 0.08}]
                    else:
                        faces = [{"name": "Unknown", "confidence": 0.0, "distance": 0.95}]
                    
                    print(f"\n[Test {counter}]", end=" ")
                    send_recognition_data(faces)
                    time.sleep(5)
            except KeyboardInterrupt:
                print("\n\nStopped.")
        else:
            print("Invalid choice. Try again.")
    
    print("\n✅ Test completed!")
