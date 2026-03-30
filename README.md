# 🏥 Prescription Scanner & Medicine Cart System

A comprehensive prescription scanning system that uses OCR to read medicine names from prescription images, verifies them through admin approval, and automatically adds approved medicines to a shopping cart.

## 🚀 Features

### Core Functionality
- **Prescription Upload**: Upload prescription images via web interface or API
- **OCR Processing**: Extract text from prescription images using TrOCR model
- **Medicine Matching**: Fuzzy matching against comprehensive medicine database
- **Admin Verification**: Admin approval workflow for prescription validation
- **Automatic Cart Addition**: Approved medicines automatically added to user's cart
- **Cart Management**: View, modify, and manage medicine cart contents

### Technical Features
- **FastAPI Backend**: RESTful API with automatic documentation
- **Web Interface**: User-friendly HTML interface for testing
- **JSON Database**: Lightweight file-based storage (easily upgradeable to SQL)
- **Comprehensive Medicine Database**: 60+ medicines with real pharmaceutical data
- **Fuzzy Matching**: Intelligent medicine name matching with confidence scores
- **Error Handling**: Robust error handling and validation

## 📋 Complete Workflow

1. **Upload Prescription** → User uploads prescription image
2. **OCR Scanning** → System extracts text using TrOCR model
3. **Medicine Matching** → Fuzzy matching against medicine database
4. **Admin Verification** → Admin reviews and approves/rejects prescription
5. **Cart Addition** → Approved medicines automatically added to user's cart
6. **Cart Management** → User can view and manage their cart

## 🛠️ Installation & Setup

### Prerequisites
- Python 3.8+
- Virtual environment (recommended)

### Installation Steps

1. **Clone/Download the project**
   ```bash
   cd presc
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   venv\Scripts\activate  # Windows
   # or
   source venv/bin/activate  # Linux/Mac
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Setup medicine database**
   ```bash
   python setup_medicine_db.py
   ```

5. **Run the application**
   ```bash
   uvicorn app:app --reload
   ```

6. **Access the system**
   - Web Interface: http://localhost:8000
   - API Documentation: http://localhost:8000/docs

## 📁 Project Structure

```
presc/
├── app.py                          # Main FastAPI application
├── requirements.txt                # Python dependencies
├── setup_medicine_db.py            # Database setup script
├── README.md                       # This file
├── data/
│   ├── medicines.csv               # Basic medicine database
│   ├── medicines_comprehensive.csv # Comprehensive database (created by setup)
│   ├── medicine_search_index.json  # Search index (created by setup)
│   ├── prescriptions.json          # Prescription storage
│   ├── carts.json                  # Cart storage
│   ├── processed/                  # Preprocessed images
│   ├── training/                   # Training data
│   ├── validation/                 # Validation data
│   └── testing/                    # Testing data
├── src/
│   ├── train_ocr.py               # TrOCR model training
│   ├── preprocess_images.py       # Image preprocessing
│   ├── download_medicine_data.py   # Medicine data downloader
│   ├── clean_labels.py            # Label cleaning
│   ├── check_dataset.py           # Dataset validation
│   ├── label_stats.py             # Label statistics
│   └── visualize_samples.py       # Data visualization
├── templates/
│   └── index.html                 # Web interface
└── uploads/                       # Uploaded prescription images
```

## 🔌 API Endpoints

### Prescription Management
- `POST /upload_prescription` - Upload prescription image
- `GET /prescriptions/{user_id}` - Get user's prescriptions
- `GET /prescription/{prescription_id}` - Get prescription details

### Admin Functions
- `GET /admin/prescriptions/pending` - Get pending prescriptions
- `POST /admin/verify_prescription/{prescription_id}` - Verify prescription
- `GET /admin/dashboard` - Admin dashboard statistics

### Cart Management
- `GET /cart/{user_id}` - Get user's cart
- `DELETE /cart/{user_id}/item/{item_index}` - Remove cart item

## 💊 Medicine Database

The system includes a comprehensive medicine database with:
- **60+ medicines** with real pharmaceutical data
- **Generic names** and **brand names**
- **Pricing information**
- **Medical descriptions**
- **Categories** (Analgesic, Antibiotic, etc.)
- **Dosage forms** (Tablet, Capsule, etc.)
- **Manufacturer information**

### Sample Medicines
- Paracetamol (Aceta, Tylenol, Panadol)
- Amoxicillin (Amoxil, Moxatag)
- Metformin (Glucophage, Fortamet)
- And many more...

## 🎯 Usage Examples

### Upload Prescription via API
```bash
curl -X POST "http://localhost:8000/upload_prescription" \
     -H "Content-Type: multipart/form-data" \
     -F "file=@prescription.jpg" \
     -F "user_id=1"
```

### Get Pending Prescriptions
```bash
curl "http://localhost:8000/admin/prescriptions/pending"
```

### Verify Prescription
```bash
curl -X POST "http://localhost:8000/admin/verify_prescription/{prescription_id}?approved=true"
```

### Get User Cart
```bash
curl "http://localhost:8000/cart/1"
```

## 🔧 Configuration

### Environment Variables
- `MEDICINE_CSV`: Path to medicine database (default: "data/medicines.csv")
- `UPLOAD_DIR`: Upload directory (default: "uploads")
- `PRESCRIPTIONS_DB`: Prescriptions storage (default: "data/prescriptions.json")
- `CARTS_DB`: Cart storage (default: "data/carts.json")

### TrOCR Model Integration
To use the trained TrOCR model:
1. Train the model using `src/train_ocr.py`
2. Update the `perform_ocr()` function in `app.py` to load the trained model
3. Replace the placeholder OCR with actual model inference

## 🚀 Future Enhancements

- **Database Integration**: Replace JSON files with PostgreSQL/MySQL
- **User Authentication**: Add user login and authentication
- **Payment Integration**: Add payment processing for cart checkout
- **Mobile App**: Create mobile application
- **Advanced OCR**: Integrate trained TrOCR model
- **Analytics**: Add prescription analytics and reporting
- **Notifications**: Email/SMS notifications for prescription status

## 🐛 Troubleshooting

### Common Issues
1. **Medicine database not found**: Run `python setup_medicine_db.py`
2. **OCR not working**: Check if TrOCR model is properly trained and integrated
3. **Upload errors**: Ensure uploads directory exists and has write permissions
4. **API errors**: Check FastAPI logs for detailed error messages

### Logs
- FastAPI logs: Check console output when running `uvicorn app:app --reload`
- Error logs: Check application console for detailed error messages

## 📄 License

This project is for educational and demonstration purposes.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📞 Support

For issues and questions:
- Check the troubleshooting section
- Review API documentation at http://localhost:8000/docs
- Check console logs for error details

---

**🎉 Happy Prescription Scanning!**
