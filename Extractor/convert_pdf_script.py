#!/usr/bin/env python3
"""
Standalone script to convert PDF invoices to structured text format.

While PDF conversion now happens automatically when using invoice_extractor.py,
this script provides a way to just convert a PDF without running the full extraction.
It's useful for debugging or when you want to examine/edit the structured text
before processing it.

Usage:
  python convert_pdf_script.py input.pdf [output.txt]
"""

import os
import sys
from invoice_extractor import convert_pdf_to_structured_text, process_file

def print_usage():
    """Print usage instructions."""
    print("Usage:")
    print("  python convert_pdf_script.py input.pdf [output.txt]")
    print("")
    print("If output.txt is not provided, the structured text will be saved to")
    print("'input_structured.txt' in the same directory as the input file.")

def main():
    """Main function."""
    if len(sys.argv) < 2:
        print("Error: No input PDF file specified.")
        print_usage()
        return 1
    
    input_file = sys.argv[1]
    
    # Check if input file exists
    if not os.path.isfile(input_file):
        print(f"Error: Input file '{input_file}' does not exist.")
        return 1
    
    # Check if input file is a PDF
    if not input_file.lower().endswith('.pdf'):
        print(f"Error: Input file '{input_file}' is not a PDF file.")
        return 1
    
    # Determine output file path
    if len(sys.argv) > 2:
        output_file = sys.argv[2]
    else:
        base_name = os.path.splitext(os.path.basename(input_file))[0]
        output_dir = os.path.dirname(os.path.abspath(input_file))
        output_file = os.path.join(output_dir, f"{base_name}_structured.txt")
    
    print(f"Converting PDF '{input_file}' to structured text format...")
    
    try:
        # Convert PDF to structured text
        result_path = convert_pdf_to_structured_text(input_file, output_file)
        
        if result_path:
            print(f"Structured text saved to '{result_path}'")
            
            # Now extract information from the structured text
            output_dir = os.path.dirname(os.path.abspath(output_file))
            result = process_file(output_file, output_dir)
            
            if result:
                print("\nExtracted information:")
                for key, value in result.items():
                    print(f"  {key}: {value}")
                
                json_path = os.path.join(output_dir, f"{os.path.splitext(os.path.basename(output_file))[0]}_extracted.json")
                print(f"\nFull extraction results saved to '{json_path}'")
            else:
                print("Failed to extract information from the structured text.")
            
            return 0
        else:
            print("Failed to convert PDF to structured text.")
            return 1
    except Exception as e:
        print(f"Error: {str(e)}")
        return 1

if __name__ == "__main__":
    sys.exit(main()) 