# Document Processing Tool Setup Instructions

This guide will help you set up and use the document classifier and invoice extractor tool.

## Setup Environment

1. Create a Python virtual environment (Python 3.11):
```bash
python3 -m venv venv
```

2. Activate the virtual environment:
```bash
# On macOS/Linux
source venv/bin/activate

# On Windows
venv\Scripts\activate
```

3. Install required dependencies:
```bash
pip install -r requirements.txt
```

## Project Structure

- `Classifier/` - Contains the document classification model
- `Extractor/` - Contains the invoice extraction functionality
- `process_documents.py` - Main script that integrates classification and extraction
- `requirements.txt` - Dependencies for the project

## Running the Tool

1. Create input and output directories if they don't exist yet:
```bash
mkdir -p input output
```

2. Place PDF documents for processing in the `input` folder.

3. Run the document processing script:
```bash
python process_documents.py
```

4. The script will:
   - Classify each document (Contract, Email, Invoice, or Resume)
   - For documents classified as invoices, ask if you want to extract data
   - If you choose yes, it extracts and saves structured data to the output folder

5. Check the results in the `output` folder.

## Troubleshooting

If you encounter dependency conflicts, try:

1. Creating a clean environment:
```bash
rm -rf venv
python3 -m venv venv
source venv/bin/activate
```

2. Installing with specific version constraints:
```bash
pip install "transformers<4.30.0" "sentence-transformers<3.0.0" setfit PyPDF2 pandas pytesseract pillow tf-keras
```

3. If you encounter issues with TensorFlow/Keras compatibility, install tf-keras:
```bash
pip install tf-keras
```

## Additional Information

- The document classifier is trained to identify: Contracts, Emails, Invoices, and Resumes
- The invoice extractor extracts: invoice numbers, dates, amounts, company info, and more
- For best results, use PDF documents with extractable text (not scanned images)
- OCR is available for image-based documents but may be less accurate 