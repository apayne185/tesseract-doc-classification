import re
import os
import json
import pandas as pd
from datetime import datetime, timedelta
import argparse

# Add PDF handling libraries
try:
    import PyPDF2
    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False
    print("PyPDF2 not installed. PDF processing will not be available.")
    print("Install with: pip install PyPDF2")

# Add OCR and image handling libraries
try:
    from PIL import Image
    import pytesseract
    OCR_SUPPORT = True
except ImportError:
    OCR_SUPPORT = False
    print("PIL or pytesseract not installed. Image processing will not be available.")
    print("Install with: pip install pillow pytesseract")
    print("Note: You also need to install Tesseract OCR on your system.")
    print("See: https://tesseract-ocr.github.io/tessdoc/Installation.html")

class SimpleTextPreprocessor:
    """
    A simplified version of TextPreprocessor for standalone invoice extraction.
    """
    
    def __init__(self):
        """Initialize the text preprocessor."""
        # Enhanced regex patterns for entity extraction
        self.patterns = {
            'dates': [
                # Common formats
                r'\b\d{1,2}[/\.-]\d{1,2}[/\.-]\d{2,4}\b',  # DD/MM/YYYY or MM/DD/YYYY
                r'\b\d{2,4}[/\.-]\d{1,2}[/\.-]\d{1,2}\b',  # YYYY/MM/DD
                r'\b\d{1,2}\.\d{1,2}\.\d{2,4}\b',      # DD.MM.YYYY
                r'\b\d{2,4}\.\d{1,2}\.\d{1,2}\b',      # YYYY.MM.DD
                # Month name formats
                r'\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2},? \d{2,4}\b',
                r'\b\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{2,4}\b',
                r'\b(?:January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2},? \d{2,4}\b',
                r'\b\d{1,2} (?:January|February|March|April|May|June|July|August|September|October|November|December),? \d{2,4}\b'
            ],
            'amounts': [
                # Currency with symbols
                r'(?<![A-Za-z0-9])(?:\$|€|£|USD|EUR|GBP)[ ]?(\d+(?:,\d{3})*(?:\.\d{1,2})?)',
                r'(\d+(?:,\d{3})*(?:\.\d{1,2})?)[ ]?(?:USD|EUR|GBP|dollars|euros|pounds)',
                # Numbers that might be amounts
                r'(?<![A-Za-z0-9])(\d+(?:,\d{3})*\.\d{2})(?![A-Za-z0-9])',  # Likely an amount with cents
                r'(?<![A-Za-z0-9])(\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?)(?![A-Za-z0-9])',  # Formatted large numbers with commas
                # Amount texts near keywords
                r'(?:total|amount|sum|balance|due|pay)(?:\.|\s|:|of|:|\s)+(?:\$|€|£|USD|EUR|GBP)?[ ]?(\d+(?:,\d{3})*(?:\.\d{1,2})?)',
                r'(?:\$|€|£|USD|EUR|GBP)?[ ]?(\d+(?:,\d{3})*(?:\.\d{1,2})?)(?:[ ]|\w)+(?:total|amount|sum|balance|due)'
            ],
            'numbers': [
                r'(?<![A-Za-z0-9-])(\d{4,}(?![\.\d]))(?![A-Za-z-])',  # Long numbers (invoice numbers, etc.)
                r'(?:[^A-Za-z0-9])([A-Z0-9]{2,}-\d+)',  # Alphanumeric with dash
                r'(?:[^A-Za-z0-9])((?:[A-Z]{1,4})?[0-9]{4,}(?:/[A-Z0-9]+)?)',  # Codes possibly with slashes
                r'(?:ref|reference|no|nr|number|invoice|inv)[\.:\s#-]*([A-Z0-9][A-Z0-9-]*[0-9][A-Z0-9-]*)'  # After reference indicators
            ],
            'names': [
                r'(?:Company|Corporation|Inc|LLC|Ltd)[\.:\s]+([A-Z][A-Za-z0-9\s\.,&\']{2,50})',
                r'(?:from|sender|bill to|ship to|customer|client|attention|attn)[\.:\s]+([A-Z][A-Za-z0-9\s\.,&\']{2,50})'
            ]
        }
    
    def extract_entities(self, text):
        """
        Extract named entities, dates, amounts, and other structured data from text.
        
        Args:
            text (str): Input text
            
        Returns:
            dict: Dictionary of extracted entities by type
        """
        if not text:
            return {
                'dates': [],
                'amounts': [],
                'numbers': [],
                'names': []
            }
        
        # Initialize results dictionary
        extracted_entities = {
            'dates': [],
            'amounts': [],
            'numbers': [],
            'names': []
        }
        
        # Extract pattern-based entities
        for entity_type, patterns in self.patterns.items():
            matches = []
            for pattern in patterns:
                try:
                    found = re.findall(pattern, text, re.IGNORECASE)
                    matches.extend([match.strip() if isinstance(match, str) else match.strip() for match in found])
                except re.error:
                    continue
            
            # Remove duplicates while preserving order
            seen = set()
            unique_matches = []
            for match in matches:
                if match not in seen:
                    seen.add(match)
                    unique_matches.append(match)
            
            extracted_entities[entity_type] = unique_matches
        
        return extracted_entities


class SimpleInvoiceExtractor:
    """
    A simplified version of InvoiceExtractor that focuses on core extraction functionality.
    """
    
    def __init__(self):
        """Initialize the simplified invoice extractor."""
        # Define extraction patterns for different fields
        self.extraction_patterns = {
            'invoice_number': [
                r'(?i)invoice\s*(?:number|no|#)?[\s:]*([A-Za-z0-9][\w\-\.\/]{2,20})',
                r'(?i)invoice\s*number[\s:]*([\w\-\.\/]+)',
                r'(?i)inv\s*(?:number|no|#|num)?[\s:]*([A-Za-z0-9][\w\-\.\/]{2,20})',
                r'(?i)(?:number|no|#|num)[\s:]*([A-Za-z0-9][\w\-\.\/]{2,20})',
                r'#\s*([A-Za-z0-9][\w\-\.\/]{2,20})',
                r'\b([A-Z0-9]{2,}-\d+)\b',
                r'\b(INV-\d{4}-\d{4,})\b',
                r'\b(INV-\d{4,})\b',
                r'\b(INV\d{4,})\b'
            ],
            'invoice_date': [
                r'(?i)(?:invoice|bill)\s*date[:\s]+(\d{1,2}[\/\.-]\d{1,2}[\/\.-]\d{2,4})',
                r'(?i)(?:invoice|bill)\s*date[:\s]+((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2},? \d{2,4})',
                r'(?i)(?:date|dated|issued)[:\s]+(\d{1,2}[\/\.-]\d{1,2}[\/\.-]\d{2,4})',
                r'(?i)(?:date|dated|issued)[:\s]+((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2},? \d{2,4})'
            ],
            'due_date': [
                r'(?i)(?:due|payment)\s*date[:\s]+(\d{1,2}[\/\.-]\d{1,2}[\/\.-]\d{2,4})',
                r'(?i)(?:due|payment)\s*date[:\s]+((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2},? \d{2,4})',
                r'(?i)(?:due|pay|payment)\s*(?:by|before|on)[:\s]+(\d{1,2}[\/\.-]\d{1,2}[\/\.-]\d{2,4})',
                r'(?i)(?:due|pay|payment)\s*(?:by|before|on)[:\s]+((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2},? \d{2,4})',
                r'(?i)(?:payment|pay)\s*terms[:\s]+((?:Net|NET|net)\s*\d{1,3})'
            ],
            'total_amount': [
                r'(?i)(?:total|grand total|amount due|balance due|sum total|total due)[:\s$€£]*(\$\d{1,3}(?:,\d{3})*\.\d{2})',
                r'(?i)(?:total|grand total|amount due|balance due|sum total|total due)[:\s$€£]*(\d{1,3}(?:,\d{3})*\.\d{2})',
                r'(?i)(?:total|grand total|amount due|balance due|sum total|total due)[:\s$€£]*(\d{1,3}(?:\.\d{3})*,\d{2})'
            ],
            'issuer_name': [
                r'(?i)(?:from|sender|company|billed from|seller|vendor|supplier)[:\s]+([A-Z][A-Za-z0-9\s\.,&]{3,50})'
            ],
            'recipient_name': [
                r'(?i)(?:to|bill to|invoice to|sold to|ship to|customer|client|buyer)[:\s]+([A-Z][A-Za-z0-9\s\.,&]{3,50})'
            ]
        }
        
        # Common patterns for entity extraction
        self.date_patterns = [
            r'\b\d{1,2}[\/\.-]\d{1,2}[\/\.-]\d{2,4}\b',
            r'\b\d{2,4}[\/\.-]\d{1,2}[\/\.-]\d{1,2}\b',
            r'\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2},? \d{2,4}\b',
            r'\b\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{2,4}\b'
        ]
        
        self.amount_patterns = [
            r'\$\d{1,3}(?:,\d{3})*\.\d{2}',
            r'\d{1,3}(?:,\d{3})*\.\d{2}',
            r'(?:€|£)\d{1,3}(?:\.\d{3})*,\d{2}'
        ]

    def extract(self, document):
        """
        Extract structured information from an invoice document.
        
        Args:
            document (dict): Document data dictionary with 'text' key
            
        Returns:
            dict: Extracted information fields
        """
        text = document.get('text', '')
        if not text:
            return {}
        
        # Initialize extracted fields
        extracted_info = {
            'invoice_number': None,
            'invoice_date': None,
            'due_date': None,
            'total_amount': None,
            'issuer_name': None,
            'recipient_name': None
        }
        
        # Apply pattern-based extraction
        self._extract_using_patterns(text, extracted_info)
        
        # Apply entity extraction as fallback
        self._apply_entity_fallbacks(text, extracted_info)
        
        # Clean up extracted fields
        for field in extracted_info:
            if extracted_info[field]:
                extracted_info[field] = extracted_info[field].strip()
        
        return extracted_info
        
    def _extract_using_patterns(self, text, extracted_info):
        """
        Extract information using regex patterns.
        
        Args:
            text (str): Document text
            extracted_info (dict): Dictionary to store extracted information
        """
        # Direct pattern matching for each field
        for field, patterns in self.extraction_patterns.items():
            for pattern in patterns:
                if extracted_info[field]:  # Skip if already found
                    break
                
                try:
                    matches = re.findall(pattern, text)
                    if matches:
                        # Get the first match
                        match = matches[0]
                        if isinstance(match, tuple):
                            match = match[0]  # Extract from capturing group
                        
                        extracted_info[field] = match.strip()
                        break
                except Exception:
                    continue
        
        # Special case for invoice number in common format
        if not extracted_info['invoice_number'] or extracted_info['invoice_number'].lower() == 'invoice':
            # Try exact pattern match for "Invoice Number: XXX" format
            inv_match = re.search(r'Invoice Number:\s+([A-Za-z0-9][\w\-\.\/\d]{2,20})', text, re.IGNORECASE)
            if inv_match:
                extracted_info['invoice_number'] = inv_match.group(1).strip()
            
            # Try specific pattern for "INV-YYYY-XXXX" format
            inv_pattern_match = re.search(r'INV-\d{4}-\d{4,}', text)
            if inv_pattern_match:
                extracted_info['invoice_number'] = inv_pattern_match.group(0)
    
    def _apply_entity_fallbacks(self, text, extracted_info):
        """
        Apply fallbacks by extracting entities directly when pattern extraction fails.
        
        Args:
            text (str): Document text
            extracted_info (dict): Current extraction results
        """
        # Extract dates if needed
        if not extracted_info['invoice_date'] or not extracted_info['due_date']:
            dates = []
            for pattern in self.date_patterns:
                dates.extend(re.findall(pattern, text))
            
            # Assign dates if found
            if dates and not extracted_info['invoice_date']:
                extracted_info['invoice_date'] = dates[0]
                
            if dates and len(dates) > 1 and not extracted_info['due_date']:
                # Use second date as due date if different from invoice date
                if dates[1] != extracted_info['invoice_date']:
                    extracted_info['due_date'] = dates[1]
        
        # Extract total amount if needed
        if not extracted_info['total_amount']:
            amounts = []
            for pattern in self.amount_patterns:
                amounts.extend(re.findall(pattern, text))
            
            # Look for total amount near keywords
            for line in text.split('\n'):
                if 'total' in line.lower() and any(amount in line for amount in amounts):
                    for amount in amounts:
                        if amount in line:
                            extracted_info['total_amount'] = amount
                            break
                    if extracted_info['total_amount']:
                        break
            
            # If still not found, use the largest amount
            if not extracted_info['total_amount'] and amounts:
                try:
                    # Convert to float for comparison without currency symbols
                    numeric_amounts = []
                    for amount in amounts:
                        clean_amount = re.sub(r'[^\d.]', '', amount)
                        numeric_amounts.append((float(clean_amount), amount))
                    
                    if numeric_amounts:
                        # Use the largest amount as total
                        largest_amount = max(numeric_amounts, key=lambda x: x[0])
                        extracted_info['total_amount'] = largest_amount[1]
                except Exception:
                    # If parsing fails, just use the first amount
                    if amounts:
                        extracted_info['total_amount'] = amounts[0]
        
        # Extract company names from the beginning of the document
        if not extracted_info['issuer_name']:
            lines = text.split('\n')
            for line in lines[:5]:  # Check first few lines
                line = line.strip()
                if line and len(line) > 3 and len(line) < 50 and line[0].isupper():
                    if not any(keyword in line.lower() for keyword in ['invoice', 'date', 'bill']):
                        extracted_info['issuer_name'] = line
                        break

# Keep the InvoiceExtractor class for backward compatibility
class InvoiceExtractor(SimpleInvoiceExtractor):
    pass


def is_image_file(file_path):
    """
    Check if a file is an image, regardless of extension.
    
    Args:
        file_path (str): Path to the file to check
        
    Returns:
        bool: True if the file is an image, False otherwise
    """
    if not OCR_SUPPORT:
        return False
        
    try:
        with Image.open(file_path) as img:
            # If this works, it's an image
            return True
    except Exception:
        return False


def extract_text_from_pdf(file_path):
    """
    Extract text content from a PDF file, with fallback to OCR if needed.
    
    Args:
        file_path (str): Path to the PDF file
        
    Returns:
        str: Extracted text content
    """
    if not PDF_SUPPORT:
        raise ImportError("PyPDF2 not installed. Cannot process PDF files.")
        
    text = ""
    try:
        with open(file_path, 'rb') as file:  # Open in binary mode
            reader = PyPDF2.PdfReader(file)
            for page_num in range(len(reader.pages)):
                page = reader.pages[page_num]
                page_text = page.extract_text()
                text += page_text + "\n\n"
                
        # Check if the PDF is likely a scanned document (very little or no text)
        if len(text.strip()) < 100 and OCR_SUPPORT:
            print(f"PDF appears to be scanned or has minimal text. Attempting OCR...")
            # Try to use OCR as a fallback for scanned documents
            try:
                # For this to work, you need pdf2image installed
                try:
                    from pdf2image import convert_from_path
                    images = convert_from_path(file_path)
                    scanned_text = ""
                    for i, image in enumerate(images):
                        page_text = pytesseract.image_to_string(image)
                        scanned_text += f"Page {i+1}:\n{page_text}\n\n"
                    
                    if len(scanned_text.strip()) > len(text.strip()):
                        print(f"OCR extraction successful for scanned PDF")
                        return scanned_text
                except ImportError:
                    print("Warning: pdf2image not installed. OCR on PDFs not available.")
                    print("Install with: pip install pdf2image")
                    print("Note: You also need poppler installed on your system.")
            except Exception as e:
                print(f"OCR fallback failed: {str(e)}")
    except Exception as e:
        raise Exception(f"Error extracting text from PDF: {str(e)}")
        
    return text


def extract_text_from_image(file_path):
    """
    Extract text content from an image file using OCR.
    
    Args:
        file_path (str): Path to the image file
        
    Returns:
        str: Extracted text content
    """
    if not OCR_SUPPORT:
        raise ImportError("PIL or pytesseract not installed. Cannot process image files.")
        
    try:
        # Open the image using PIL
        image = Image.open(file_path)
        
        # Perform OCR using pytesseract
        text = pytesseract.image_to_string(image)
        
        return text
    except Exception as e:
        raise Exception(f"Error extracting text from image: {str(e)}")


def convert_pdf_to_structured_text(file_path, output_path=None):
    """
    Convert a PDF invoice to a structured text format for better extraction.
    This creates a standardized text file that follows the format of the sample text invoices.
    
    Args:
        file_path (str): Path to the PDF file
        output_path (str, optional): Path to save the structured text file
        
    Returns:
        str: Path to the created text file, or the structured text content if output_path is None
    """
    if not PDF_SUPPORT:
        raise ImportError("PyPDF2 not installed. Cannot process PDF files.")
    
    # Extract text from PDF (with OCR fallback if needed)
    try:
        text = extract_text_from_pdf(file_path)
    except Exception as e:
        print(f"Error extracting text from PDF: {str(e)}")
        return None
    
    # Preliminary extract key information to restructure
    extractor = SimpleInvoiceExtractor()
    document = {'text': text, 'file_name': os.path.basename(file_path)}
    extracted_info = extractor.extract(document)
    
    # Extract all dates and amounts for better reconstruction
    dates = []
    for pattern in extractor.date_patterns:
        dates.extend(re.findall(pattern, text))
    
    amounts = []
    for pattern in extractor.amount_patterns:
        amounts.extend(re.findall(pattern, text))
    
    # Create a structured text representation
    lines = []
    
    # Header section with company name
    if extracted_info['issuer_name']:
        lines.append(extracted_info['issuer_name'].upper())
    else:
        # Try to extract from first few lines
        first_lines = [line.strip() for line in text.split('\n')[:5] if line.strip()]
        for line in first_lines:
            if len(line) < 50 and not re.search(r'(invoice|date|bill|payment|due)', line.lower()):
                lines.append(line.upper())
                break
    
    # Add address placeholder if we found company name
    if lines:
        lines.append("123 Business Address")
        lines.append("City, State ZIP")
        lines.append("Tel: (xxx) xxx-xxxx")
        lines.append("-" * 50)
        lines.append("")
    
    # Invoice header
    lines.append("INVOICE")
    lines.append("")
    
    # Invoice number
    if extracted_info['invoice_number']:
        lines.append(f"Invoice Number: {extracted_info['invoice_number']}")
    else:
        lines.append("Invoice Number: UNKNOWN")
    
    # Dates
    if extracted_info['invoice_date']:
        lines.append(f"Date: {extracted_info['invoice_date']}")
    elif dates:
        lines.append(f"Date: {dates[0]}")
    else:
        lines.append("Date: UNKNOWN")
    
    if extracted_info['due_date']:
        lines.append(f"Due Date: {extracted_info['due_date']}")
    elif len(dates) > 1:
        lines.append(f"Due Date: {dates[1]}")
    else:
        lines.append("Due Date: UNKNOWN")
    
    lines.append("")
    
    # Recipient information
    lines.append("Bill To:")
    if extracted_info['recipient_name']:
        lines.append(extracted_info['recipient_name'])
    else:
        lines.append("UNKNOWN RECIPIENT")
    lines.append("Customer Address")
    lines.append("Customer City, State ZIP")
    lines.append("")
    
    # Add a separator
    lines.append("-" * 50)
    
    # Items section (create a simplified representation)
    lines.append("ITEM                            QTY   RATE      AMOUNT")
    lines.append("-" * 50)
    
    # Try to extract line items if present in the text
    item_lines = []
    in_items_section = False
    for line in text.split('\n'):
        line = line.strip()
        if not line:
            continue
            
        # Look for item section start indicators
        if not in_items_section and re.search(r'(item|description|qty|quantity|rate|price|amount)', line.lower()):
            in_items_section = True
            continue
            
        # Look for item section end indicators (usually totals)
        if in_items_section and re.search(r'(subtotal|total|sum|amount due)', line.lower()):
            break
            
        # Collect lines that look like items
        if in_items_section and not re.search(r'(invoice|bill|date|due)', line.lower()):
            # Only add if the line has some numeric content (likely a price)
            if re.search(r'\d', line):
                item_lines.append(line)
    
    # If we found item lines, add them
    if item_lines:
        for item in item_lines[:3]:  # Limit to first 3 items
            # Format to match our structure
            words = item.split()
            if len(words) >= 2:
                description = ' '.join(words[:-1])
                amount = words[-1]
                lines.append(f"{description[:30]:<30} 1    {amount:<10} {amount}")
    else:
        # Add a generic item if none found
        lines.append("Services                        1    $0.00      $0.00")
    
    lines.append("-" * 50)
    
    # Add totals
    amount_str = extracted_info['total_amount'] if extracted_info['total_amount'] else (amounts[-1] if amounts else "$0.00")
    
    # Try to parse the amount for subtotal calculation
    try:
        # Clean amount string for parsing
        amount_clean = re.sub(r'[^\d.]', '', amount_str)
        amount_value = float(amount_clean)
        subtotal = amount_value * 0.9  # Estimated subtotal (90% of total)
        tax = amount_value * 0.1       # Estimated tax (10% of total)
        
        lines.append(f"{'Subtotal:':<40} ${subtotal:.2f}")
        lines.append(f"{'Tax:':<40} ${tax:.2f}")
        lines.append(f"{'TOTAL:':<40} {amount_str}")
    except:
        # If parsing fails, just use the raw amount
        lines.append(f"{'Subtotal:':<40} {amount_str}")
        lines.append(f"{'TOTAL:':<40} {amount_str}")
    
    lines.append("-" * 50)
    lines.append("")
    
    # Add generic payment terms
    lines.append("Payment Terms: Net 30 days")
    lines.append("Payment Methods: Bank Transfer, Credit Card")
    lines.append("")
    lines.append("Notes:")
    lines.append("This is a structured representation of the original PDF invoice.")
    lines.append("Some details may be estimated or placeholder values.")
    lines.append("")
    lines.append("-" * 50)
    lines.append("This is a computer-generated invoice. No signature required.")
    
    # Join lines to create the final text
    structured_text = "\n".join(lines)
    
    # Save to file if output path is provided
    if output_path:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(structured_text)
        return output_path
    
    return structured_text


def process_file(file_path, output_dir, convert_pdfs=True):
    """
    Process a single invoice file and extract information.
    
    Args:
        file_path (str): Path to the invoice file
        output_dir (str): Directory to save the output JSON
        convert_pdfs (bool): If True, convert PDFs to structured text before extraction.
                             Default is now True to always convert PDFs.
        
    Returns:
        dict: The extracted information
    """
    try:
        # Make sure output directory exists
        os.makedirs(output_dir, exist_ok=True)
        
        # Determine file type and read content appropriately
        file_extension = os.path.splitext(file_path)[1].lower()
        
        # Special handling for PDFs - always convert to structured text
        if file_extension == '.pdf' and PDF_SUPPORT and convert_pdfs:
            print(f"Converting PDF to structured text: {file_path}")
            structured_text_path = os.path.join(
                output_dir, 
                f"{os.path.splitext(os.path.basename(file_path))[0]}_structured.txt"
            )
            convert_pdf_to_structured_text(file_path, structured_text_path)
            
            # Now process the structured text file instead - pass convert_pdfs=False to avoid infinite recursion
            print(f"Processing structured text version: {structured_text_path}")
            return process_file(structured_text_path, output_dir, convert_pdfs=False)
        
        # Process by file type
        if file_extension == '.pdf':
            # Handle PDF files
            text = extract_text_from_pdf(file_path)
        elif file_extension in ('.jpg', '.jpeg', '.png', '.tiff', '.tif', '.bmp', '.gif'):
            # Handle image files
            text = extract_text_from_image(file_path)
        elif OCR_SUPPORT and is_image_file(file_path):
            # If the file is detected as an image despite its extension
            print(f"File {file_path} detected as an image. Using OCR...")
            text = extract_text_from_image(file_path)
        else:
            # Handle text files
            try:
                with open(file_path, 'r', encoding='utf-8') as file:
                    text = file.read()
            except UnicodeDecodeError:
                # Try with a different encoding if UTF-8 fails
                with open(file_path, 'r', encoding='latin-1') as file:
                    text = file.read()
            except Exception:
                # If still fails, try to open as binary and check if it's an image
                if OCR_SUPPORT and is_image_file(file_path):
                    print(f"File {file_path} detected as an image. Using OCR...")
                    text = extract_text_from_image(file_path)
                else:
                    raise
        
        # If text extraction failed or returned empty text
        if not text:
            print(f"Warning: No text extracted from {file_path}")
            text = ""
            
        # Check for specific invoice number formats directly
        found_invoice_number = None
        invoice_match = re.search(r'Invoice\s+#:\s+([A-Za-z0-9][\w\-\.\/\d]{2,20})', text, re.IGNORECASE)
        if invoice_match:
            found_invoice_number = invoice_match.group(1).strip()
        
        # Create document dict
        document = {
            'text': text,
            'file_name': os.path.basename(file_path)
        }
        
        # Extract information
        extractor = InvoiceExtractor()
        extracted_info = extractor.extract(document)
        
        # Add file name to the results
        extracted_info['file_name'] = os.path.basename(file_path)
        
        # Inject the invoice number if found directly and not already extracted
        if found_invoice_number and not extracted_info['invoice_number']:
            extracted_info['invoice_number'] = found_invoice_number
        
        # Add source file type to the results
        extracted_info['file_type'] = file_extension[1:]  # Remove the dot
        
        # Save to JSON file
        output_file = os.path.join(output_dir, f"{os.path.splitext(os.path.basename(file_path))[0]}_extracted.json")
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(extracted_info, f, indent=4)
        
        print(f"Processed {file_path} -> {output_file}")
        return extracted_info
        
    except Exception as e:
        print(f"Error processing file {file_path}: {str(e)}")
        return None


def process_directory(input_dir, output_dir, convert_pdfs=True):
    """
    Process all supported invoice files in a directory.
    
    Args:
        input_dir (str): Directory containing invoice files
        output_dir (str): Directory to save the output JSON files
        convert_pdfs (bool): If True, convert PDFs to structured text before extraction.
                             Default is now True.
        
    Returns:
        int: Number of files processed
    """
    # Make sure the output directory exists
    os.makedirs(output_dir, exist_ok=True)
    
    # Process each file
    count = 0
    results = []
    
    # Supported file extensions
    supported_extensions = (
        '.txt', '.pdf', '.html', '.htm', '.xml', '.json',
        '.jpg', '.jpeg', '.png', '.tiff', '.tif', '.bmp', '.gif'
    )
    
    # Get all supported files in the directory
    for filename in os.listdir(input_dir):
        file_path = os.path.join(input_dir, filename)
        if os.path.isfile(file_path) and filename.lower().endswith(supported_extensions):
            result = process_file(file_path, output_dir, convert_pdfs)
            if result:
                results.append(result)
                count += 1
    
    # Generate summary CSV if files were processed
    if results:
        try:
            df = pd.DataFrame(results)
            summary_path = os.path.join(output_dir, 'summary.csv')
            df.to_csv(summary_path, index=False)
            print(f"Summary saved to {summary_path}")
        except Exception as e:
            print(f"Error creating summary: {str(e)}")
    else:
        print(f"No supported files found in {input_dir}")
    
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Extract information from invoice files')
    parser.add_argument('--input', '-i', required=False, help='Input file or directory')
    parser.add_argument('--output', '-o', required=False, help='Output directory')
    parser.add_argument('--no-convert-pdfs', '-n', action='store_true', 
                        help='Disable automatic PDF to structured text conversion')
    
    args = parser.parse_args()
    
    # Default directories if not specified
    input_path = args.input if args.input else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'input')
    output_dir = args.output if args.output else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output')
    convert_pdfs = not args.no_convert_pdfs  # Invert the flag so default is True
    
    # Display information about available capabilities
    print("\n=== Invoice Extractor Capabilities ===")
    
    # Check core dependencies
    print("\n1. Core Functionality:")
    print("   ✓ Text file processing is available")
    
    # Check PDF support
    print("\n2. PDF Processing:")
    if PDF_SUPPORT:
        print("   ✓ PDF text extraction is available")
    else:
        print("   ✗ PDF processing is NOT available")
        print("   → Install with: pip install PyPDF2")
    
    # Check OCR support
    print("\n3. Image Processing (OCR):")
    if OCR_SUPPORT:
        print("   ✓ Image OCR is available")
        # Check if Tesseract is properly configured
        try:
            version = pytesseract.get_tesseract_version()
            print(f"   ✓ Tesseract OCR version: {version}")
        except Exception as e:
            print(f"   ⚠ Tesseract is installed but may not be properly configured: {str(e)}")
            print("   → Make sure Tesseract is in your PATH or configure pytesseract.pytesseract.tesseract_cmd")
    else:
        print("   ✗ Image processing is NOT available")
        print("   → Install with: pip install pillow pytesseract")
        print("   → Also install Tesseract OCR: https://tesseract-ocr.github.io/tessdoc/Installation.html")
    
    # Check Scanned PDF support
    print("\n4. Scanned PDF Support:")
    try:
        from pdf2image import convert_from_path
        print("   ✓ Scanned PDF processing is available")
    except ImportError:
        print("   ✗ Scanned PDF processing is NOT available")
        print("   → Install with: pip install pdf2image")
        print("   → Also install Poppler:")
        print("     • Windows: https://github.com/oschwartz10612/poppler-windows/releases/")
        print("     • macOS: brew install poppler")
        print("     • Linux: sudo apt-get install poppler-utils")
    
    print("\n========================================")
    
    # Check if input is a file or directory
    if os.path.isfile(input_path):
        process_file(input_path, output_dir, convert_pdfs)
    else:
        print(f"Processing all files in {input_path}")
        count = process_directory(input_path, output_dir, convert_pdfs)
        print(f"Processed {count} files. Results stored in {output_dir}")

# Add this function to use in the test script
def extract_invoice_data(text_content, filename):
    """
    Extract invoice data from text content.
    
    Args:
        text_content (str): Text content of the invoice
        filename (str): Name of the file
        
    Returns:
        dict: Extracted invoice data
    """
    document = {
        'text': text_content,
        'file_name': filename
    }
    
    extractor = SimpleInvoiceExtractor()
    extracted_info = extractor.extract(document)
    
    # Map the fields to match the test expectations
    result = {
        'invoice_number': extracted_info.get('invoice_number'),
        'date': extracted_info.get('invoice_date'),
        'due_date': extracted_info.get('due_date'),
        'total_amount': extracted_info.get('total_amount'),
        'vendor': extracted_info.get('issuer_name'),
        'file_type': 'text'
    }
    
    return result 