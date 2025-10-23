// Global variables for storing current file and classification data
let currentFile = null;
let currentFileId = null;
let currentFileName = null;

// DOM elements
const dropArea = document.getElementById('drop-area');
const fileInput = document.getElementById('fileInput');
const fileInfo = document.getElementById('file-info');
const selectedFilename = document.getElementById('selected-filename');
const uploadBtn = document.getElementById('upload-btn');
const loadingSection = document.getElementById('loading-section');
const uploadSection = document.getElementById('upload-section');
const resultSection = document.getElementById('result-section');
const documentType = document.getElementById('document-type');
const invoiceOption = document.getElementById('invoice-option');
const nonInvoiceMessage = document.getElementById('nonInvoiceMessage');
const extractBtn = document.getElementById('extract-btn');
const newDocumentBtn = document.getElementById('new-document-btn');
const extractionSection = document.getElementById('extraction-section');
const extractedData = document.getElementById('extracted-data');
const downloadLink = document.getElementById('download-link');
const backToResultBtn = document.getElementById('back-to-result-btn');

// Initialize: disable upload button
uploadBtn.disabled = true;

// Prevent default behavior for drag events
['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
    dropArea.addEventListener(eventName, preventDefaults, false);
});

function preventDefaults(e) {
    e.preventDefault();
    e.stopPropagation();
}

// Highlight drop area when dragging over it
['dragenter', 'dragover'].forEach(eventName => {
    dropArea.addEventListener(eventName, highlight, false);
});

['dragleave', 'drop'].forEach(eventName => {
    dropArea.addEventListener(eventName, unhighlight, false);
});

function highlight() {
    dropArea.classList.add('highlight');
}

function unhighlight() {
    dropArea.classList.remove('highlight');
}

// Handle dropped files
dropArea.addEventListener('drop', handleDrop, false);

function handleDrop(e) {
    const dt = e.dataTransfer;
    const files = dt.files;
    
    if (files.length > 0) {
        handleFiles(files);
    }
}

// Handle file selection via input
fileInput.addEventListener('change', function() {
    if (this.files.length > 0) {
        handleFiles(this.files);
    }
});

// Make the entire drop area clickable to trigger file input
document.querySelector('.browse-btn').addEventListener('click', function() {
    fileInput.click();
});

// Process the selected file
function handleFiles(files) {
    if (files.length === 0) return;
    
    const file = files[0];
    
    // Check if it's a PDF
    if (file.type !== 'application/pdf') {
        alert('Please select a PDF file.');
        return;
    }
    
    // Update UI
    currentFile = file;
    selectedFilename.textContent = file.name;
    fileInfo.style.display = 'block';
    uploadBtn.disabled = false;
}

// Handle the upload button click
uploadBtn.addEventListener('click', function() {
    if (!currentFile) {
        alert('Please select a file first.');
        return;
    }
    
    // Show loading spinner
    uploadSection.classList.add('hidden');
    loadingSection.classList.remove('hidden');
    
    // Create form data and upload
    const formData = new FormData();
    formData.append('file', currentFile);
    
    // Send the file to the server for classification
    fetch('/classify', {
        method: 'POST',
        body: formData
    })
    .then(response => response.json())
    .then(data => {
        // Hide loading spinner
        loadingSection.classList.add('hidden');
        
        if (data.success) {
            // Show result section
            resultSection.classList.remove('hidden');
            
            // Update the document type
            documentType.textContent = data.document_type;
            
            // Store the file ID for later use in extraction
            currentFileId = data.file_id;
            currentFileName = data.filename;
            
            // If it's an invoice, show the extract option, otherwise show non-invoice message
            if (data.document_type.toLowerCase() === 'invoice') {
                invoiceOption.classList.remove('hidden');
                nonInvoiceMessage.classList.add('hidden');
            } else {
                invoiceOption.classList.add('hidden');
                nonInvoiceMessage.classList.remove('hidden');
            }
        } else {
            // Show an error message
            alert(data.error || 'An error occurred during classification.');
            uploadSection.classList.remove('hidden');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        alert('An error occurred during classification.');
        loadingSection.classList.add('hidden');
        uploadSection.classList.remove('hidden');
    });
});

// Handle the extract button click
extractBtn.addEventListener('click', function() {
    if (!currentFileId || !currentFileName) {
        alert('No file selected for extraction.');
        return;
    }
    
    // Show loading spinner
    resultSection.classList.add('hidden');
    loadingSection.classList.remove('hidden');
    
    // Send the request to extract data
    fetch('/extract', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            file_id: currentFileId,
            filename: currentFileName
        })
    })
    .then(response => response.json())
    .then(data => {
        // Hide loading spinner
        loadingSection.classList.add('hidden');
        
        if (data.success) {
            // Show extraction section
            extractionSection.classList.remove('hidden');
            
            // Format and display the extracted data
            formatExtractedData(data.data);
            
            // Set up the download link if available
            if (data.output_file) {
                downloadLink.href = `/download/${data.output_file}`;
                downloadLink.style.display = 'inline-flex';
            } else {
                downloadLink.style.display = 'none';
            }
        } else {
            // Show an error message
            alert(data.error || 'An error occurred during extraction.');
            resultSection.classList.remove('hidden');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        alert('An error occurred during extraction.');
        loadingSection.classList.add('hidden');
        resultSection.classList.remove('hidden');
    });
});

// Format the extracted data for display
function formatExtractedData(data) {
    // Clear previous data
    extractedData.innerHTML = '';
    
    // Check if data exists
    if (!data || Object.keys(data).length === 0) {
        extractedData.innerHTML = '<div class="extracted-field"><p>No data could be extracted from this invoice.</p></div>';
        return;
    }
    
    // Create HTML for extracted data
    const html = [];
    
    // Add each field
    for (const [key, value] of Object.entries(data)) {
        if (key === 'text' || key === 'raw_text') continue; // Skip raw text
        
        const formattedKey = key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
        
        html.push(`
            <div class="extracted-field">
                <div class="field-name">${formattedKey}:</div>
                <div class="field-value">${value || 'Not found'}</div>
            </div>
        `);
    }
    
    extractedData.innerHTML = html.join('');
}

// Handle the new document button click
newDocumentBtn.addEventListener('click', function() {
    // Reset everything and return to the upload section
    resetForm();
    resultSection.classList.add('hidden');
    uploadSection.classList.remove('hidden');
});

// Handle the back to result button click
backToResultBtn.addEventListener('click', function() {
    extractionSection.classList.add('hidden');
    resultSection.classList.remove('hidden');
});

// Reset the form
function resetForm() {
    currentFile = null;
    currentFileId = null;
    currentFileName = null;
    fileInput.value = '';
    selectedFilename.textContent = '';
    fileInfo.style.display = 'none';
    invoiceOption.classList.add('hidden');
    nonInvoiceMessage.classList.add('hidden');
    extractedData.innerHTML = '';
    uploadBtn.disabled = true;
}

// Add functionality to sidebar buttons (for UI demonstration)
document.querySelectorAll('.sidebar-btn').forEach(btn => {
    btn.addEventListener('click', function() {
        // Remove active class from all buttons
        document.querySelectorAll('.sidebar-btn').forEach(b => {
            b.classList.remove('active');
        });
        
        // Add active class to clicked button
        this.classList.add('active');
    });
}); 