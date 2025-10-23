# Document Processing Tool

This tool integrates a document classifier and invoice extractor to:
1. Classify PDF documents into categories (Contract, Email, Invoice, Resume)
2. For documents classified as invoices, provide an option to extract structured data

## Features

- Document classification using a pre-trained SetFit model
- Invoice data extraction for invoices
- Web interface with drag-and-drop file upload
- JSON export of extracted data

## Prerequisites

Install the required packages:
```bash
pip install -r requirements.txt
```

You'll also need to install Tesseract OCR on your system for image processing:
- **Windows**: Download and install from https://github.com/UB-Mannheim/tesseract/wiki
- **macOS**: `brew install tesseract`
- **Linux**: `sudo apt-get install tesseract-ocr`

## Usage Options

### Web Interface

1. Start the web server:
```bash
python app.py
```

2. Open your browser and go to http://127.0.0.1:5000

3. Use the drag-and-drop interface to:
   - Upload PDF documents
   - Classify them automatically
   - Extract data from invoices
   - Download the extracted data as JSON

### Command Line

1. Place PDF documents in the `input` folder.

2. Run the processing script:
```bash
python process_documents.py
```

3. Follow the prompts to classify documents and extract invoice data.

## Project Structure

- `Classifier/` - Contains the document classification model
- `Extractor/` - Contains the invoice extraction functionality
- `app.py` - Web interface implementation using Flask
- `process_documents.py` - Command-line interface
- `templates/` - HTML templates for the web interface
- `static/` - CSS and JavaScript files for the web interface
- `uploads/` - Temporary storage for uploaded files
- `output/` - Folder where extraction results are saved

## Supported Document Types

The classifier can identify:
- Contracts
- Emails
- Invoices
- Resumes

## Extracted Invoice Data

The invoice extractor can extract:
- Invoice number
- Invoice date
- Due date
- Total amount
- Company information
- Line items (when available)

## Troubleshooting

If you encounter dependency conflicts, try creating a fresh virtual environment with compatible versions:

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

For specific dependency issues, check the `setup_instructions.md` file. 