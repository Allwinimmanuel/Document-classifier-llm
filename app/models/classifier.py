import os
from openai import OpenAI
import json
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

class DocumentClassifier:
    """Classify documents using OpenAI GPT"""

    def __init__(self):
        # Initialize OpenAI if API key is present; otherwise fall back to rule-based classifier
        self.openai_api_key = os.getenv('OPENAI_API_KEY')
        if self.openai_api_key:
            self.client = OpenAI(api_key=self.openai_api_key)
            self.use_openai = True
            logger.info("OpenAI API key found, using AI classification")
        else:
            self.client = None
            self.use_openai = False
            logger.warning("No OpenAI API key found, falling back to rule-based classification")

        self.model = os.getenv('MODEL_NAME', 'gpt-3.5-turbo')
        self.temperature = float(os.getenv('TEMPERATURE', '0.3'))
        
        # Define document categories
        self.categories = {
            'INVOICE': 'Invoice or billing document',
            'PURCHASE_ORDER': 'Purchase order or procurement document',
            'CONTRACT': 'Legal contract or agreement',
            'RECEIPT': 'Payment receipt or confirmation',
            'QUOTATION': 'Price quotation or estimate',
            'DELIVERY_NOTE': 'Delivery or shipping note',
            'CREDIT_NOTE': 'Credit note or refund document',
            'STATEMENT': 'Account or financial statement',
            'REPORT': 'Business or analytical report',
            'OTHER': 'Other document type'
        }
    
    def classify(self, text: str) -> Dict[str, Any]:
        """Classify document based on its content"""
        try:
            if not text or len(text.strip()) == 0:
                logger.error("Empty text provided for classification")
                return self._get_default_classification("No text content provided")

            if self.use_openai:
                try:
                    # Prepare the prompt
                    prompt = self._create_classification_prompt(text)

                    # Call OpenAI API
                    response = self.client.chat.completions.create(
                        model=self.model,
                        messages=[
                            {"role": "system", "content": "You are an expert document classifier specializing in business documents."},
                            {"role": "user", "content": prompt}
                        ],
                        temperature=self.temperature,
                        max_tokens=500
                    )

                    # Parse the response
                    result = self._parse_classification_response(response.choices[0].message.content)

                    # Normalize types and validate result
                    if not result.get('primary_category') or result['primary_category'] == 'OTHER':
                        logger.warning("OpenAI classification failed or returned OTHER, falling back to rule-based")
                        return self._rule_based_classify(text)

                    return result
                except Exception as e:
                    logger.error(f"OpenAI classification failed: {str(e)}")
                    return self._rule_based_classify(text)
            else:
                # Fallback: simple rule-based classification (no external API required)
                return self._rule_based_classify(text)
            
        except Exception as e:
            logger.error(f"Classification error: {str(e)}")
            return {
                'primary_category': 'OTHER',
                'secondary_categories': [],
                'key_entities': [],
                'summary': 'Error during classification'
            }
    
    def _create_classification_prompt(self, text: str) -> str:
        """Create prompt for classification"""
        categories_str = '\n'.join([f"- {k}: {v}" for k, v in self.categories.items()])
        
        prompt = f"""
        Analyze the following document text and provide classification:
        
        Document Text:
        {text[:2000]}
        
        Available Categories:
        {categories_str}
        
        Please provide your analysis in the following JSON format:
        {{
            "primary_category": "CATEGORY_NAME",
            "secondary_categories": ["CATEGORY1", "CATEGORY2"],
            "key_entities": {{
                "vendor": "vendor name if found",
                "amount": "amount if found",
                "date": "date if found",
                "reference_number": "reference number if found"
            }},
            "summary": "Brief summary of the document",
            "keywords": ["keyword1", "keyword2", "keyword3"]
        }}
        
        Respond only with the JSON object.
        """
        
        return prompt
    
    def _get_default_classification(self, reason: str = "Classification failed") -> Dict[str, Any]:
        """Return a default classification structure with a failure reason"""
        return {
            'primary_category': 'OTHER',
            'secondary_categories': [],
            'key_entities': {},
            'summary': reason,
            'keywords': []
        }

    def _parse_classification_response(self, response: str) -> Dict[str, Any]:
        """Parse the classification response"""
        try:
            # Clean the response
            response = response.strip()
            if response.startswith('```json'):
                response = response[7:]
            if response.endswith('```'):
                response = response[:-3]
            
            # Attempt to extract JSON object from the response even if wrapped in text
            if not response.startswith('{'):
                first = response.find('{')
                last = response.rfind('}')
                if first != -1 and last != -1 and last > first:
                    response = response[first:last+1]

            # Parse JSON
            result = json.loads(response)
            
            # Validate and normalize the response
            if not isinstance(result, dict):
                return self._get_default_classification("Invalid classification format")
            
            # Ensure all required fields are present
            result.setdefault('primary_category', 'OTHER')
            result.setdefault('secondary_categories', [])
            result.setdefault('key_entities', {})
            result.setdefault('summary', '')
            result.setdefault('keywords', [])
            
            # Validate and clean result
            if 'primary_category' not in result:
                result['primary_category'] = 'OTHER'
            
            if result['primary_category'] not in self.categories:
                result['primary_category'] = 'OTHER'
            
            return result
        except json.JSONDecodeError:
            logger.error("Failed to parse classification response")
            return {
                'primary_category': 'OTHER',
                'secondary_categories': [],
                'key_entities': {},
                'summary': 'Unable to parse classification'
            }

    def _rule_based_classify(self, text: str) -> Dict[str, Any]:
        """Lightweight rule-based classifier and entity extractor (used when OpenAI key is missing)"""
        t = text.lower()
        primary = 'OTHER'

        # Enhanced keyword heuristics with weighted scoring
        scores = {
            'INVOICE': 0,
            'PURCHASE_ORDER': 0,
            'CONTRACT': 0,
            'RECEIPT': 0,
            'QUOTATION': 0,
            'DELIVERY_NOTE': 0
        }

        # Define keywords with weights for each category
        keywords = {
            'INVOICE': [
                ('invoice', 5), ('amount due', 4), ('invoice number', 5), 
                ('bill to', 3), ('total due', 4), ('payment terms', 2),
                ('subtotal', 2), ('tax', 1), ('total amount', 3)
            ],
            'PURCHASE_ORDER': [
                ('purchase order', 5), ('po number', 5), ('order number', 4),
                ('supplier', 2), ('deliver to', 3), ('quantity', 2),
                ('unit price', 2), ('requisition', 3)
            ],
            'CONTRACT': [
                ('agreement', 4), ('contract', 5), ('whereas', 4), ('hereby', 4),
                ('terms and conditions', 3), ('parties', 3), ('obligations', 2),
                ('signed', 2), ('effective date', 3)
            ],
            'RECEIPT': [
                ('receipt', 5), ('payment received', 5), ('transaction', 3),
                ('paid', 4), ('change', 2), ('payment method', 3),
                ('cashier', 3), ('terminal', 2)
            ],
            'QUOTATION': [
                ('quotation', 5), ('quote', 5), ('estimate', 4),
                ('valid until', 3), ('proposal', 3), ('quoted price', 4),
                ('enquiry', 2), ('price list', 2)
            ],
            'DELIVERY_NOTE': [
                ('delivery note', 5), ('delivered to', 4), ('tracking', 3),
                ('shipment', 3), ('dispatch', 3), ('carrier', 2),
                ('goods received', 4), ('shipping details', 3)
            ]
        }

        # Calculate scores for each category
        for category, keyword_list in keywords.items():
            for keyword, weight in keyword_list:
                if keyword in t:
                    scores[category] += weight

        # Get the category with the highest score
        max_score = max(scores.values())
        if max_score > 0:
            primary = max(scores.items(), key=lambda x: x[1])[0]

        # basic entity extraction
        entities: Dict[str, Any] = {}

        # vendor / payee: look for 'bill to' or 'vendor' lines
        vendor = ''
        for marker in ['bill to:', 'bill to', 'vendor:', 'supplier:']:
            idx = t.find(marker)
            if idx != -1:
                # grab upto next newline
                snippet = text[idx + len(marker):].strip()
                vendor_line = snippet.split('\n')[0].strip()
                if vendor_line:
                    vendor = vendor_line
                    break

        entities['vendor'] = vendor

        # amount: look for dollar or number patterns
        import re
        amount_match = re.search(r'([\$€£]\s?[\d,]+\.?\d*)', text)
        if amount_match:
            entities['amount'] = amount_match.group(1)
        else:
            # fallback: any number with comma or dot and at least 3 digits
            num_match = re.search(r'(\d{1,3}[,\d]{0,})(\.\d{2})?', text)
            entities['amount'] = num_match.group(0) if num_match else ''

        # date: simple date patterns
        date_match = re.search(r'\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\b\w+ \d{1,2}, \d{4})\b', text)
        entities['date'] = date_match.group(0) if date_match else ''

        # reference number
        ref_match = re.search(r'(invoice number|inv\.?\-?\s*#?|po number|order number)[:#\s]*([A-Za-z0-9\-_/]+)', text, re.IGNORECASE)
        entities['reference_number'] = ref_match.group(2) if ref_match else ''

        summary = f"Lightweight classification: {primary}." 

        return {
            'primary_category': primary,
            'secondary_categories': [],
            'key_entities': entities,
            'summary': summary,
            'keywords': []
        }