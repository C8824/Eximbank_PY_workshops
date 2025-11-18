import os

def create_directory():
    target_path = input("Enter a name for the new directory: ").strip()
    try:
        os.makedirs(target_path, exist_ok=True)
        print(f"Directory created (or already exists): {target_path}")
    except Exception as e:
        print(f"Error creating directory: {e}")

if __name__ == '__main__':
    create_directory()