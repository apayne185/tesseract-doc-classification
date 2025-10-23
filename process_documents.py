#!/usr/bin/env python3
import os
import sys
import argparse
from PyPDF2 import PdfReader
from setfit import SetFitModel

# Import from Classifier and Extractor modules
sys.path.append(os.path.abspath("."))
from Classifier.ClassifyPDF import extract_text_from_pdf
from Extractor.invoice_extractor import process_file, InvoiceExtractor

def classify_document(file_path, model, id2label):
    """
    Classify a document using the trained model.
    
    Args:
        file_path (str): Path to the document file
        model: The pre-trained SetFitModel
        id2label (dict): Dictionary mapping class IDs to human-readable labels
        
    Returns:
        str: The classification label or None if classification failed
    """
    if not os.path.exists(file_path):
        print(f"File not found: {file_path}")
        return None
    
    # Only process PDF files for now
    if not file_path.lower().endswith('.pdf'):
        print(f"Skipping non-PDF file: {file_path}")
        return None
    
    # Extract text from PDF
    extracted_text = extract_text_from_pdf(file_path)
    
    if not extracted_text.strip():
        print(f"No text found in the document: {file_path}")
        return None
    
    # Classify the document
    prediction = model([extracted_text])
    
    if prediction is not None:
        result_label = id2label[int(prediction[0])]
        return result_label
    
    return None

def process_folder(input_folder, output_folder):
    """
    Process all documents in a folder, classify them, and extract invoice data when applicable.
    
    Args:
        input_folder (str): Path to the folder containing documents
        output_folder (str): Path to save extraction results
        
    Returns:
        dict: Summary of processed files
    """
    # Ensure output folder exists
    os.makedirs(output_folder, exist_ok=True)
    
    # Load the document classifier model
    print(f"Loading document classifier model...")
    model = SetFitModel.from_pretrained("./Classifier/docs_classifier_model")
    
    # Define labels for document classification
    label2id = {"Contract": 0, "Email": 1, "Invoice": 2, "Resume": 3}
    id2label = {v: k for k, v in label2id.items()}
    
    # Get all PDF files in the directory
    files = [f for f in os.listdir(input_folder) if os.path.isfile(os.path.join(input_folder, f))]
    pdf_files = [f for f in files if f.lower().endswith('.pdf')]
    
    if not pdf_files:
        print(f"No PDF files found in {input_folder}")
        return {"processed": 0, "invoices": 0, "extracted": 0}
    
    # Process each file
    stats = {"processed": 0, "invoices": 0, "extracted": 0}
    invoice_files = []
    
    print(f"\nClassifying {len(pdf_files)} documents...")
    
    # First, classify all documents
    for pdf_file in pdf_files:
        file_path = os.path.join(input_folder, pdf_file)
        print(f"\nProcessing: {pdf_file}")
        
        document_type = classify_document(file_path, model, id2label)
        stats["processed"] += 1
        
        if document_type:
            print(f"Classification: {document_type}")
            
            # Identify invoices
            if document_type.lower() == "invoice":
                stats["invoices"] += 1
                invoice_files.append(file_path)
                print(f"Added to invoice processing queue.")
            
    # Now process invoices if any were found
    if invoice_files:
        print(f"\nFound {len(invoice_files)} invoice(s). Do you want to extract data from them? (y/n)")
        choice = input().strip().lower()
        
        if choice == 'y':
            print(f"\nExtracting data from {len(invoice_files)} invoice(s)...")
            
            # Process each invoice
            for invoice_path in invoice_files:
                print(f"\nExtracting data from: {os.path.basename(invoice_path)}")
                try:
                    result = process_file(invoice_path, output_folder)
                    if result:
                        stats["extracted"] += 1
                        print(f"Successfully extracted data. Output saved to: {output_folder}")
                except Exception as e:
                    print(f"Error extracting data from {invoice_path}: {str(e)}")
    
    return stats

def main():
    parser = argparse.ArgumentParser(description='Classify documents and extract invoice data')
    parser.add_argument('--input', '-i', required=False, help='Input folder containing documents')
    parser.add_argument('--output', '-o', required=False, help='Output folder for extraction results')
    
    args = parser.parse_args()
    
    # Default folders if not specified
    input_folder = args.input if args.input else os.path.join(os.getcwd(), 'input')
    output_folder = args.output if args.output else os.path.join(os.getcwd(), 'output')
    
    # Create folders if they don't exist
    os.makedirs(input_folder, exist_ok=True)
    os.makedirs(output_folder, exist_ok=True)
    
    print(f"Input folder: {input_folder}")
    print(f"Output folder: {output_folder}")
    
    # Check if input folder is empty
    if not os.listdir(input_folder):
        print(f"Input folder is empty. Please add documents to {input_folder}")
        return
    
    # Process the folder
    stats = process_folder(input_folder, output_folder)
    
    # Print summary
    print("\n===== Summary =====")
    print(f"Documents processed: {stats['processed']}")
    print(f"Invoices identified: {stats['invoices']}")
    print(f"Data extracted from: {stats['extracted']} invoice(s)")
    
    if stats['extracted'] > 0:
        print(f"\nExtraction results saved to: {output_folder}")

if __name__ == "__main__":
    main() 