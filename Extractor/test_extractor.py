#!/usr/bin/env python3
"""
Test script for the invoice extractor.
This script demonstrates how to use the invoice extraction functionality
with a sample invoice.
"""

import os
import json
from invoice_extractor import extract_invoice_data

def test_with_sample_file():
    """Test the invoice extractor with a sample text invoice."""
    # Get the absolute path to the sample invoice file
    current_dir = os.path.dirname(os.path.abspath(__file__))
    sample_file = os.path.join(current_dir, 'samples', 'sample_text_invoice.txt')
    
    # Ensure the sample file exists
    if not os.path.exists(sample_file):
        print(f"Error: Sample file not found at {sample_file}")
        return False
    
    print(f"Testing invoice extraction with sample file: {sample_file}")
    
    # Read the sample file
    with open(sample_file, 'r', encoding='utf-8') as f:
        text_content = f.read()
    
    # Extract invoice data
    invoice_data = extract_invoice_data(text_content, os.path.basename(sample_file))
    
    # Print the extracted information
    print("\nExtracted Invoice Data:")
    print(json.dumps(invoice_data, indent=2))
    
    # Verify key fields
    expected_fields = [
        "invoice_number",
        "date", 
        "due_date",
        "total_amount",
        "vendor"
    ]
    
    missing_fields = [field for field in expected_fields if field not in invoice_data]
    
    if missing_fields:
        print(f"\nWarning: The following expected fields are missing: {', '.join(missing_fields)}")
        return False
    
    print("\nAll expected fields were successfully extracted!")
    
    # Verify the invoice number specifically
    if invoice_data.get("invoice_number") == "INV-2023-04251":
        print("✓ Invoice number matched exactly!")
    else:
        print(f"✗ Invoice number mismatch. Expected: INV-2023-04251, Got: {invoice_data.get('invoice_number')}")
    
    return True

if __name__ == "__main__":
    print("=== Invoice Extractor Test ===\n")
    
    success = test_with_sample_file()
    
    if success:
        print("\nTest completed successfully!")
    else:
        print("\nTest completed with some issues.")
    
    print("\nYou can now try using the invoice_extractor.py script with your own invoice files.")
    print("Place your files in the 'input/' directory and run: python invoice_extractor.py") 