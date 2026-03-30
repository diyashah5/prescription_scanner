import os
import pandas as pd
from typing import Dict, Optional

class PrescriptionMapper:
    def __init__(self, csv_path: str = "data/prescription_data.csv"):
        self.csv_path = csv_path
        self.mapping = {}
        if os.path.exists(csv_path):
            self.df = pd.read_csv(csv_path)
            self.mapping = dict(zip(self.df['image_name'], self.df['extracted_text']))
        else:
            self.df = pd.DataFrame(columns=['image_name', 'extracted_text'])
            
    def get_text(self, image_path: str) -> Optional[str]:
        image_name = os.path.basename(image_path)
        return self.mapping.get(image_name)
        
    def add_mapping(self, image_path: str, text: str):
        image_name = os.path.basename(image_path)
        self.mapping[image_name] = text
        self.df = pd.concat([
            self.df,
            pd.DataFrame([{'image_name': image_name, 'extracted_text': text}])
        ], ignore_index=True)
        self.df.to_csv(self.csv_path, index=False)

# Initialize the mapper
prescription_mapper = PrescriptionMapper()
