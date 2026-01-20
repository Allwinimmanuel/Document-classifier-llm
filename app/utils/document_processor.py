import os
import PyPDF2
import docx
from PIL import Image
import pytesseract
import logging

logger = logging.getLogger(__name__)

class DocumentProcessor:
    """Process various document types and extract text"""
    
    def extract_text(self, filepath):
        """Extract text from different file types"""
        try:
            if not os.path.exists(filepath):
                logger.error(f"File not found: {filepath}")
                return None

            file_extension = filepath.split('.')[-1].lower()
            
            if file_extension == 'pdf':
                text = self._extract_pdf_text(filepath)
            elif file_extension == 'txt':
                text = self._extract_txt_text(filepath)
            elif file_extension == 'docx':
                text = self._extract_docx_text(filepath)
            elif file_extension in ['png', 'jpg', 'jpeg']:
                text = self._extract_image_text(filepath)
            else:
                logger.error(f"Unsupported file type: {file_extension}")
                return None

            # Post-process extracted text
            if text:
                # Remove excessive whitespace
                text = ' '.join(text.split())
                # Ensure minimum content length
                if len(text.strip()) < 10:  # arbitrary minimum length
                    logger.warning(f"Extracted text too short from {filepath}")
                    return None
                return text
            return None
                
        except Exception as e:
            logger.error(f"Error extracting text from {filepath}: {str(e)}")
            return None
    
    def _extract_pdf_text(self, filepath):
        """Extract text from PDF files"""
        text = ""
        try:
            with open(filepath, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                num_pages = len(pdf_reader.pages)
                
                for page_num in range(num_pages):
                    page = pdf_reader.pages[page_num]
                    text += page.extract_text() + "\n"
                    
            return text.strip()
        except Exception as e:
            logger.error(f"Error reading PDF: {str(e)}")
            return None
    
    def _extract_txt_text(self, filepath):
        """Extract text from TXT files"""
        try:
            with open(filepath, 'r', encoding='utf-8') as file:
                return file.read()
        except Exception as e:
            logger.error(f"Error reading TXT: {str(e)}")
            return None
    
    def _extract_docx_text(self, filepath):
        """Extract text from DOCX files"""
        try:
            doc = docx.Document(filepath)
            text = []
            for paragraph in doc.paragraphs:
                text.append(paragraph.text)
            return '\n'.join(text)
        except Exception as e:
            logger.error(f"Error reading DOCX: {str(e)}")
            return None
    
    def _extract_image_text(self, filepath):
        """Extract text from images using OCR"""
        try:
            image = Image.open(filepath)
            text = pytesseract.image_to_string(image)
            return text
        except Exception as e:
            logger.error(f"Error performing OCR: {str(e)}")
            return None