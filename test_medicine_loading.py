import sys
import os
import logging
from med_matcher import MedicineMatcher

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_medicine_loading():
    try:
        print("Testing MedicineMatcher initialization...")
        matcher = MedicineMatcher()
        
        # Check if medicines were loaded
        if matcher.medicines.empty:
            print("❌ Error: No medicines were loaded")
            return False
            
        print(f"✅ Successfully loaded {len(matcher.medicines)} medicine entries")
        print(f"✅ Found {len(matcher.medicine_names)} unique medicine names")
        
        # Print first few medicine names as a sample
        print("\nSample of loaded medicine names:")
        for i, name in enumerate(list(matcher.medicine_names)[:5]):
            print(f"  {i+1}. {name}")
            
        # Check some basic statistics
        print("\nDatabase statistics:")
        print(f"- Number of columns: {len(matcher.medicines.columns)}")
        print(f"- Column names: {', '.join(matcher.medicines.columns)}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error during testing: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_medicine_loading()
    if success:
        print("\n✅ Medicine database loading test completed successfully!")
    else:
        print("\n❌ Medicine database loading test failed!")
        sys.exit(1)
