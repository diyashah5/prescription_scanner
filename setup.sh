#!/bin/bash

# Create a virtual environment
echo "Creating a virtual environment..."
python -m venv venv

# Activate the virtual environment
echo "Activating the virtual environment..."
source venv/bin/activate  # On Windows, use: .\venv\Scripts\activate

# Install Python dependencies
echo "Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Install Tesseract OCR (required for fallback text extraction)
if [[ "$OSTYPE" == "darwin"* ]]; then
    # macOS
    echo "Installing Tesseract on macOS..."
    brew install tesseract
elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
    # Linux
    echo "Installing Tesseract on Linux..."
    sudo apt-get update
    sudo apt-get install -y tesseract-ocr
    sudo apt-get install -y libtesseract-dev
elif [[ "$OSTYPE" == "msys" || "$OSTYPE" == "win32" ]]; then
    # Windows
    echo "Please download and install Tesseract OCR for Windows from:"
    echo "https://github.com/UB-Mannheim/tesseract/wiki"
    echo "Make sure to add Tesseract to your system PATH during installation."
fi

# Create necessary directories
echo "Creating necessary directories..."
mkdir -p uploads
mkdir -p data

# Download the medicine database if it doesn't exist
if [ ! -f "data/medicine_db_clean.csv" ]; then
    echo "Downloading medicine database..."
    # Add your database download logic here or provide instructions
    echo "Please place your medicine database file at 'data/medicine_db_clean.csv'"
fi

echo ""
"""
Setup complete!

To start the application, run:

1. Activate the virtual environment:
   - On macOS/Linux: source venv/bin/activate
   - On Windows: .\\venv\\Scripts\\activate

2. Start the server:
   python run_server.py

3. Open your browser and go to:
   http://localhost:8000
"""
