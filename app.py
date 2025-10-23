import os
import json
import uuid
from flask import Flask, request, render_template, jsonify, send_from_directory
from werkzeug.utils import secure_filename

# Import from Classifier and Extractor modules
import sys
sys.path.append(os.path.abspath("."))
from Classifier.ClassifyPDF import extract_text_from_pdf
from Extractor.invoice_extractor import process_file
from setfit import SetFitModel

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['OUTPUT_FOLDER'] = 'output'
app.config['ALLOWED_EXTENSIONS'] = {'pdf'}

# Ensure upload and output directories exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['OUTPUT_FOLDER'], exist_ok=True)

# Load the document classifier model
print("Loading document classifier model...")
model = SetFitModel.from_pretrained("./Classifier/docs_classifier_model")

# Define labels for document classification
label2id = {"Contract": 0, "Email": 1, "Invoice": 2, "Resume": 3}
id2label = {v: k for k, v in label2id.items()}

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def classify_document(file_path):
    """
    Classify a document using the trained model.
    
    Args:
        file_path (str): Path to the document file
        
    Returns:
        str: The classification label or None if classification failed
    """
    if not os.path.exists(file_path):
        return None
    
    # Extract text from PDF
    extracted_text = extract_text_from_pdf(file_path)
    
    if not extracted_text.strip():
        return None
    
    # Classify the document
    prediction = model([extracted_text])
    
    if prediction is not None:
        result_label = id2label[int(prediction[0])]
        return result_label
    
    return None

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/classify', methods=['POST'])
def classify():
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
    
    if file and allowed_file(file.filename):
        # Generate a unique filename to avoid conflicts
        filename = secure_filename(file.filename)
        unique_id = str(uuid.uuid4())
        unique_filename = f"{unique_id}_{filename}"
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        
        # Save the uploaded file
        file.save(file_path)
        
        # Classify the document
        document_type = classify_document(file_path)
        
        if document_type:
            return jsonify({
                'success': True,
                'document_type': document_type,
                'file_id': unique_id,
                'filename': filename
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Could not classify document. It may not contain extractable text.'
            }), 400
    
    return jsonify({'error': 'File type not allowed. Please upload a PDF file.'}), 400

@app.route('/extract', methods=['POST'])
def extract():
    data = request.json
    
    if not data or 'file_id' not in data or 'filename' not in data:
        return jsonify({'error': 'Invalid request data'}), 400
    
    file_id = data['file_id']
    filename = secure_filename(data['filename'])
    unique_filename = f"{file_id}_{filename}"
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
    
    if not os.path.exists(file_path):
        return jsonify({'error': 'File not found'}), 404
    
    try:
        # Process the invoice
        result = process_file(file_path, app.config['OUTPUT_FOLDER'])
        
        if result:
            output_file = os.path.join(
                app.config['OUTPUT_FOLDER'], 
                f"{os.path.splitext(filename)[0]}_extracted.json"
            )
            
            # Check if the output file exists
            if os.path.exists(output_file):
                with open(output_file, 'r') as f:
                    extracted_data = json.load(f)
                
                return jsonify({
                    'success': True, 
                    'data': extracted_data,
                    'output_file': os.path.basename(output_file)
                })
            else:
                return jsonify({
                    'success': True,
                    'data': result,
                    'message': 'Data extracted but output file not found'
                })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to extract data from the invoice'
            }), 400
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error extracting data: {str(e)}'
        }), 500

@app.route('/download/<filename>')
def download_file(filename):
    return send_from_directory(app.config['OUTPUT_FOLDER'], filename, as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True) 