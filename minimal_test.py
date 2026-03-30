def main():
    print("Testing basic Python environment...")
    print("If you see this message, Python is working correctly.")
    
    # Test basic imports
    try:
        import pandas as pd
        print("✅ pandas is installed")
    except ImportError:
        print("❌ pandas is not installed")
    
    # Test file access
    try:
        with open('data/medicine_db_clean.csv', 'r', encoding='utf-8') as f:
            first_line = f.readline()
            print(f"✅ Successfully read first line of medicine database: {first_line[:100]}...")
    except Exception as e:
        print(f"❌ Failed to read medicine database: {str(e)}")

if __name__ == "__main__":
    main()
