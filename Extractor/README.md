# Invoice Extractor

A powerful tool for extracting invoice information from various file formats including PDF documents, images, and text files.

## Features

- Works with multiple file formats: text, PDF (both text-based and scanned), and images (.jpg, .png, .tiff, etc.)
- Uses OCR technology for processing scanned PDFs and image files
- **IMPROVED: Automatic PDF conversion to structured text format for better extraction results**
- Intelligent file type detection (can process files with incorrect extensions)
- Extracts key invoice information including invoice numbers, dates, amounts, and vendor details
- Generates structured output in JSON format for each invoice
- Creates a summary CSV with all processed invoices

## File Structure

```
inv_extractor/
├── invoice_extractor.py  # Main program file
├── convert_pdf_script.py # Script to convert PDFs to structured text
├── input/                # Place invoice files here
├── output/               # Extracted data will be saved here
└── samples/              # Sample invoices for testing
```

## Installation

### Basic Installation (Text files only)

```bash
pip install pandas regex
```

### Complete Installation (All file types)

```bash
# Core requirements
pip install pandas regex PyPDF2

# For image processing 
pip install pillow pytesseract

# For scanned PDF processing
pip install pdf2image
```

### System Dependencies

#### Tesseract OCR (required for image files and scanned PDFs)

**Windows:**
1. Download installer from: https://github.com/UB-Mannheim/tesseract/wiki
2. Install and add to PATH
3. Or set the path in your code: `pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'`

**macOS:**
```bash
brew install tesseract
```

**Linux:**
```bash
sudo apt-get install tesseract-ocr
sudo apt-get install libtesseract-dev
```

#### Poppler (required for processing scanned PDFs)

**Windows:**
1. Download from: https://github.com/oschwartz10612/poppler-windows/releases/
2. Extract and add bin folder to PATH

**macOS:**
```bash
brew install poppler
```

**Linux:**
```bash
sudo apt-get install poppler-utils
```

## Basic Usage

1. Place your invoice files (text, PDF, or images) in the `input/` directory
2. Run the program:
   ```
   python invoice_extractor.py
   ```
3. Extracted data will be saved in the `output/` directory

## Command Line Options

Process a single file:
```
python invoice_extractor.py --input /path/to/invoice.pdf
```

Process a specific directory:
```
python invoice_extractor.py --input /path/to/invoices/ --output /path/to/results/
```

Disable automatic PDF conversion (if you want to process PDFs directly):
```
python invoice_extractor.py --input /path/to/invoice.pdf --no-convert-pdfs
```

## PDF Conversion for Better Results

All PDF files are now automatically converted to structured text format for improved extraction results. This feature:

1. Extracts text from the PDF (using OCR if it's a scanned document)
2. Reformats the content into a standardized structure resembling a clean text invoice
3. Processes this structured version for more accurate field extraction
4. Saves both the structured text file and extraction results in the output directory

### Using the dedicated script for one-off conversions:
```
python convert_pdf_script.py /path/to/invoice.pdf
```

### How PDF Conversion Works

The conversion process:
1. Extracts text from the PDF (using OCR if it's a scanned document)
2. Performs initial extraction to identify key elements
3. Reformats the content into a standardized structure resembling a clean text invoice
4. Places the data in clearly labeled sections that are easier for the extractor to parse

If for any reason you need to process PDFs directly without conversion, use the `--no-convert-pdfs` flag.

## Sample Files

The `samples/` directory contains example invoices for testing:
- `sample_text_invoice.txt` - A simple text-based invoice
- Images and PDFs can be added to test OCR functionality

## Output Format

For each invoice, a JSON file is created with the following structure:
```json
{
  "invoice_number": "INV-2023-04251",
  "date": "April 25, 2023",
  "due_date": "May 25, 2023",
  "total_amount": "$2,976.47",
  "vendor": "ACME CORPORATION",
  "file_type": "text"
}
```

A summary CSV will also be generated with all processed invoices.

## Supported File Types

- Text files (.txt)
- PDF documents (.pdf)
  - Text-based PDFs
  - Scanned PDFs (with OCR support)
- HTML files (.html, .htm)
- XML files (.xml)
- JSON files (.json)
- Image files:
  - JPEG (.jpg, .jpeg)
  - PNG (.png)
  - TIFF (.tiff, .tif)
  - BMP (.bmp)
  - GIF (.gif)

The tool can also detect and process files with incorrect extensions based on content analysis.

## Troubleshooting

If you encounter OCR-related issues:
1. Ensure Tesseract is properly installed and in your PATH
2. For low-quality images, try preprocessing the image before extraction
3. For languages other than English, install additional language data for Tesseract

PDF extraction issues:
1. If the PDF is password-protected, remove protection before processing
2. For complex PDF layouts, use the `--convert-pdfs` option or the `convert_pdf_script.py`
3. For very complex documents, you may need to manually edit the structured text file after conversion

## License

MIT License 