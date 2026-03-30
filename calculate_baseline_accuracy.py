import pandas as pd
from PIL import Image
from transformers import TrOCRProcessor, VisionEncoderDecoderModel
import torch
import os

# Load your trained model and processor
processor = TrOCRProcessor.from_pretrained("microsoft/trocr-large-handwritten")
model = VisionEncoderDecoderModel.from_pretrained("microsoft/trocr-large-handwritten")
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model.to(device)

def perform_ocr(image: Image.Image) -> str:
    pixel_values = processor(images=image.convert("RGB"), return_tensors="pt").pixel_values
    pixel_values = pixel_values.to(device)
    generated_ids = model.generate(pixel_values)
    generated_text = processor.batch_decode(generated_ids, skip_special_tokens=True)[0]
    return generated_text

# Load your test dataset
labels_csv = "data/train/labels.csv"  # Change path if needed
images_folder = "data/train/images"

df = pd.read_csv(labels_csv)
total = len(df)
correct = 0
word_accs = []

for idx, row in df.iterrows():
    img_path = os.path.join(images_folder, row['filename'])
    gt_text = str(row['text']).strip()
    try:
        image = Image.open(img_path)
        pred_text = perform_ocr(image).strip()
        # Word-level accuracy
        gt_words = set(gt_text.split())
        pred_words = set(pred_text.split())
        word_acc = len(gt_words & pred_words) / max(1, len(gt_words))
        word_accs.append(word_acc)
        # Exact match
        if pred_text == gt_text:
            correct += 1
        print(f"{row['filename']}:")
        print(f"  GT:   {gt_text}")
        print(f"  Pred: {pred_text}")
        print(f"  Word Acc: {word_acc:.2f}")
    except Exception as e:
        print(f"Error processing {img_path}: {e}")

print(f"\nTotal samples: {total}")
print(f"Exact matches: {correct}")
print(f"Exact match accuracy: {correct/total:.2%}")
print(f"Average word accuracy: {sum(word_accs)/total:.2%}")