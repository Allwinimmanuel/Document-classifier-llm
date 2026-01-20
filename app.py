import os
import json
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from werkzeug.utils import secure_filename
from datetime import datetime
from dotenv import load_dotenv
import logging

# Load environment variables
load_dotenv()

# Import our custom modules
from app.models.classifier import DocumentClassifier
from app.models.router import DocumentRouter
from app.utils.document_processor import DocumentProcessor
from app.utils.confidence_scorer import ConfidenceScorer

# Initialize Flask app
app = Flask(__name__, 
            static_folder='app/static',
            template_folder='app/templates')
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY')
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10MB max file size

CORS(app)

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Allowed file extensions
ALLOWED_EXTENSIONS = {'pdf', 'txt', 'docx', 'png', 'jpg', 'jpeg'}

# Create upload folder if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Initialize components
document_processor = DocumentProcessor()
document_classifier = DocumentClassifier()
document_router = DocumentRouter()
confidence_scorer = ConfidenceScorer()

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    """Render the main page"""
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_document():
    """Handle document upload and classification"""
    try:
        # Check if file is present
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if file and allowed_file(file.filename):
            # Secure the filename
            filename = secure_filename(file.filename)
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{timestamp}_{filename}"
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            
            # Save the file
            file.save(filepath)
            logger.info(f"File saved: {filepath}")
            
            # Process the document
            extracted_text = document_processor.extract_text(filepath)

            if not extracted_text:
                os.remove(filepath)  # Clean up the uploaded file
                return jsonify({
                    'success': False, 
                    'error': 'Could not extract text from document. Please ensure the file contains readable text and is not corrupted.'
                }), 400

            # Log successful text extraction
            logger.info(f"Successfully extracted text from {filename} (length: {len(extracted_text)})")

            # Classify the document
            classification_result = document_classifier.classify(extracted_text)

            # Ensure classification_result has expected shape
            if not isinstance(classification_result, dict):
                classification_result = {
                    'primary_category': 'OTHER',
                    'secondary_categories': [],
                    'key_entities': {},
                    'summary': 'Classification failed'
                }

            classification_result.setdefault('primary_category', 'OTHER')
            classification_result.setdefault('secondary_categories', [])
            classification_result.setdefault('key_entities', {})
            classification_result.setdefault('summary', '')

            # Get routing recommendation
            routing_result = document_router.route(classification_result)

            # Calculate confidence score
            confidence = confidence_scorer.calculate(classification_result, extracted_text)
            
            # Prepare response
            response = {
                'success': True,
                'filename': filename,
                'classification': classification_result,
                'routing': routing_result,
                'confidence_score': confidence,
                'extracted_text_preview': extracted_text[:500] + '...' if len(extracted_text) > 500 else extracted_text
            }
            
            return jsonify(response)
        
        return jsonify({'error': 'Invalid file type'}), 400
        
    except Exception as e:
        logger.exception("Error processing document")
        # Return a sanitized error message to the client
        return jsonify({'success': False, 'error': 'Internal server error while processing document. Please try again or contact the administrator.'}), 500

@app.route('/classify-text', methods=['POST'])
def classify_text():
    """Classify text directly without file upload"""
    try:
        data = request.json
        text = data.get('text', '')
        
        if not text:
            return jsonify({'error': 'No text provided'}), 400
        
        # Classify the text
        classification_result = document_classifier.classify(text)
        
        # Get routing recommendation
        routing_result = document_router.route(classification_result)
        
        # Calculate confidence score
        confidence = confidence_scorer.calculate(classification_result, text)
        
        response = {
            'success': True,
            'classification': classification_result,
            'routing': routing_result,
            'confidence_score': confidence
        }
        
        return jsonify(response)
        
    except Exception as e:
        logger.error(f"Error classifying text: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'timestamp': datetime.now().isoformat()})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)