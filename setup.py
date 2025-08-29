#!/usr/bin/env python3
# setup.py
# Built by [Your Name] for Kenyan youth mental health
# Setup script for ZanaBot prototype

import os
import json
import subprocess
import sys

def check_python_version():
    """Check if Python version is 3.8 or higher"""
    if sys.version_info < (3, 8):
        print("Error: Python 3.8 or higher is required")
        sys.exit(1)
    print(f"✓ Python {sys.version_info.major}.{sys.version_info.minor} detected")

def install_requirements():
    """Install required Python packages"""
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✓ Python packages installed successfully")
    except subprocess.CalledProcessError:
        print("Error: Failed to install Python packages")
        sys.exit(1)

def create_data_files():
    """Create initial data files if they don't exist"""
    data_dir = "data"
    if not os.path.exists(data_dir):
        os.makedirs(data_dir)
        print(f"✓ Created {data_dir} directory")

    # Create users.json if it doesn't exist
    users_file = os.path.join(data_dir, "users.json")
    if not os.path.exists(users_file):
        users_data = [
            {"ID": "1", "username": "user1", "password": "pass1", "role": "youth"},
            {"ID": "2", "username": "admin1", "password": "adminpass", "role": "admin"}
        ]
        with open(users_file, 'w', encoding='utf-8') as f:
            json.dump(users_data, f, indent=2)
        print("✓ Created users.json with demo credentials")

    # Create cbt_scripts_db.json if it doesn't exist
    cbt_db_file = os.path.join(data_dir, "cbt_scripts_db.json")
    if not os.path.exists(cbt_db_file):
        # Load first 5 CBT scripts from cbt_scripts.json
        try:
            with open(os.path.join(data_dir, "cbt_scripts.json"), 'r', encoding='utf-8') as f:
                cbt_scripts = json.load(f)
            cbt_db_data = [{"ID": str(i+1), "content": v} for i, v in enumerate(list(cbt_scripts.values())[:5])]
            with open(cbt_db_file, 'w', encoding='utf-8') as f:
                json.dump(cbt_db_data, f, indent=2)
            print("✓ Created cbt_scripts_db.json with initial scripts")
        except FileNotFoundError:
            print("Warning: cbt_scripts.json not found, skipping cbt_scripts_db.json creation")

    # Create moodlog.json if it doesn't exist
    moodlog_file = os.path.join(data_dir, "moodlog.json")
    if not os.path.exists(moodlog_file):
        with open(moodlog_file, 'w', encoding='utf-8') as f:
            json.dump([], f)
        print("✓ Created moodlog.json")

def main():
    """Main setup function"""
    print("ZanaBot Setup - Mental Health Support for Kenyan Youth")
    print("=" * 50)
    
    check_python_version()
    install_requirements()
    create_data_files()
    
    print("\n" + "=" * 50)
    print("Setup completed successfully!")
    print("\nTo run ZanaBot:")
    print("1. python app.py")
    print("2. Open http://localhost:5000 in your browser")
    print("\nDemo credentials:")
    print("- Youth: user1 / pass1")
    print("- Admin: admin1 / adminpass")
    print("\nFor Firebase emulator (optional):")
    print("1. npm install -g firebase-tools")
    print("2. firebase init emulators")
    print("3. firebase emulators:start --only firestore")

if __name__ == "__main__":
    main() 