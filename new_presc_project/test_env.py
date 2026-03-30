print("Testing Python environment...")
try:
    import pandas as pd
    print("✅ pandas is installed")
    
    import rapidfuzz
    print("✅ rapidfuzz is installed")
    
    # Create a simple DataFrame
    data = {
        'Brand Name': ['Oflazest OZ', 'Azenac MR', 'Andial', 'Zofer'],
        'Generic Name': ['Ofloxacin + Ornidazole', 'Aceclofenac + Paracetamol', 'Teneligliptin', 'Ondansetron'],
        'Manufacturer': ['XYZ Pharma', 'ABC Labs', 'PQR Meds', 'LMN Drugs']
    }
    
    df = pd.DataFrame(data)
    print("\nSample Medicine Database:")
    print(df)
    
    # Simple fuzzy matching
    from rapidfuzz import fuzz as rapidfuzz_fuzz
    
    query = "Oflazest"
    matches = []
    for name in df['Brand Name']:
        score = rapidfuzz_fuzz.ratio(query.lower(), name.lower())
        matches.append((name, score))
    
    print(f"\nFuzzy matching results for '{query}':")
    for name, score in matches:
        print(f"- {name}: {score}%")
    
except Exception as e:
    print(f"❌ Error: {str(e)}")
