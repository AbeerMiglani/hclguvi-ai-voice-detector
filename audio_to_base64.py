import base64
import sys
import os

def convert_to_base64(file_path):
    if not os.path.exists(file_path):
        print(f"Error: File '{file_path}' not found.")
        return

    print(f"Reading {file_path}...")
    with open(file_path, "rb") as f:
        audio_content = f.read()

    # Encode to Base64
    b64_string = base64.b64encode(audio_content).decode('utf-8')
    
    # Save to a text file for easy copying
    output_file = file_path + ".b64.txt"
    with open(output_file, "w") as f:
        f.write(b64_string)
        
    print(f"\nSUCCESS! Converted {len(b64_string)} chars.")
    print(f"Base64 string saved to: {output_file}")
    print("\nYou can open that file and copy the entire string.")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python audio_to_base64.py <path_to_audio_file>")
    else:
        convert_to_base64(sys.argv[1])
