from prescription_mapper import PrescriptionMapper

mapper = PrescriptionMapper()
extracted_text = """Dr. R. Keshwani  
M.B.B.S., PGDHS (Diabetology)  
Consultant Diabetologist - Sunshine Hospital  
Patient: Ms. Prathana  
Date: 15-03-17

1. Tab Oflazest OZ – 6  
  1 - 1

2. Tab Azenac MR – 6  
  1 - 1

3. Tab Andial – 5  
  2 (half) - 1 (half)

4. Tab Zofer 4mg – 6  
  1 - 1"""

mapper.add_mapping("2.jpg", extracted_text)
print("✅ Successfully added mapping for 2.jpg")