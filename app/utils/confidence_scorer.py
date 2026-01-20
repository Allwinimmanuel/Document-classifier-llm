import re
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

class ConfidenceScorer:
    """Calculate confidence scores for document classification"""
    
    def __init__(self):
        # Define keywords for each document type
        self.document_keywords = {
            'INVOICE': [
                'invoice', 'bill', 'amount due', 'payment', 'invoice number',
                'billing', 'total amount', 'tax', 'subtotal', 'due date'
            ],
            'PURCHASE_ORDER': [
                'purchase order', 'po number', 'order', 'quantity', 'unit price',
                'delivery date', 'supplier', 'buyer', 'terms', 'ship to'
            ],
            'CONTRACT': [
                'agreement', 'contract', 'terms and conditions', 'party',
                'whereas', 'hereby', 'effective date', 'signature', 'witness',
                'obligations', 'liability', 'termination'
            ],
            'RECEIPT': [
                'receipt', 'payment received', 'transaction', 'paid',
                'receipt number', 'cashier', 'payment method', 'change'
            ],
            'QUOTATION': [
                'quotation', 'quote', 'estimate', 'proposal', 'pricing',
                'valid until', 'quoted price', 'terms', 'delivery'
            ],
            'DELIVERY_NOTE': [
                'delivery note', 'shipping', 'dispatch', 'consignment',
                'delivered to', 'received by', 'tracking', 'carrier'
            ],
            'CREDIT_NOTE': [
                'credit note', 'credit memo', 'refund', 'return',
                'adjustment', 'credit amount', 'original invoice'
            ],
            'STATEMENT': [
                'statement', 'account summary', 'balance', 'transactions',
                'opening balance', 'closing balance', 'period'
            ],
            'REPORT': [
                'report', 'analysis', 'summary', 'findings', 'conclusion',
                'executive summary', 'recommendations', 'data'
            ]
        }
        
        # Define structural patterns
        self.structural_patterns = {
            'INVOICE': [
                r'Invoice\s*#?\s*:?\s*\d+',
                r'Amount\s*Due\s*:?\s*[\$€£]?\s*[\d,]+\.?\d*',
                r'Due\s*Date\s*:?\s*\d{1,2}[/-]\d{1,2}[/-]\d{2,4}'
            ],
            'PURCHASE_ORDER': [
                r'PO\s*#?\s*:?\s*\d+',
                r'Order\s*#?\s*:?\s*\d+',
                r'Quantity\s*:?\s*\d+'
            ],
            'CONTRACT': [
                r'AGREEMENT',
                r'WHEREAS',
                r'NOW\s*THEREFORE'
            ]
        }
    
    def calculate(self, classification: Dict[str, Any], text: str) -> Dict[str, Any]:
        """Calculate confidence score for the classification"""
        try:
            primary_category = classification.get('primary_category', 'OTHER')
            text_lower = text.lower()
            
            # Calculate keyword score
            keyword_score = self._calculate_keyword_score(primary_category, text_lower)
            
            # Calculate structural score
            structural_score = self._calculate_structural_score(primary_category, text)
            
            # Calculate entity score
            entity_score = self._calculate_entity_score(classification.get('key_entities', {}))
            
            # Calculate overall confidence
            overall_confidence = (keyword_score * 0.4 + 
                                 structural_score * 0.3 + 
                                 entity_score * 0.3)
            
            # Determine confidence level
            confidence_level = self._get_confidence_level(overall_confidence)
            
            return {
                'overall_score': round(overall_confidence, 2),
                'confidence_level': confidence_level,
                'keyword_score': round(keyword_score, 2),
                'structural_score': round(structural_score, 2),
                'entity_score': round(entity_score, 2),
                'recommendation': self._get_recommendation(overall_confidence, primary_category)
            }
            
        except Exception as e:
            logger.error(f"Confidence scoring error: {str(e)}")
            return {
                'overall_score': 0.5,
                'confidence_level': 'MEDIUM',
                'keyword_score': 0.5,
                'structural_score': 0.5,
                'entity_score': 0.5,
                'recommendation': 'Manual review recommended'
            }
    
    def _calculate_keyword_score(self, category: str, text: str) -> float:
        """Calculate score based on keyword matching"""
        if category not in self.document_keywords:
            return 0.5
        
        keywords = self.document_keywords[category]
        found_keywords = sum(1 for keyword in keywords if keyword in text)
        
        if len(keywords) == 0:
            return 0.5
        
        score = found_keywords / len(keywords)
        return min(score * 1.5, 1.0)
    
    def _calculate_structural_score(self, category: str, text: str) -> float:
        """Calculate score based on structural patterns"""
        if category not in self.structural_patterns:
            return 0.5
        
        patterns = self.structural_patterns[category]
        found_patterns = sum(1 for pattern in patterns if re.search(pattern, text, re.IGNORECASE))
        
        if len(patterns) == 0:
            return 0.5
        
        score = found_patterns / len(patterns)
        return min(score * 1.2, 1.0)
    
    def _calculate_entity_score(self, entities: Dict[str, Any]) -> float:
        """Calculate score based on extracted entities"""
        if not entities:
            return 0.3
        
        # Count non-empty entities
        filled_entities = sum(1 for value in entities.values() if value and str(value).strip())
        total_entities = len(entities)
        
        if total_entities == 0:
            return 0.3
        
        return filled_entities / total_entities
    
    def _get_confidence_level(self, score: float) -> str:
        """Convert numerical score to confidence level"""
        if score >= 0.8:
            return 'HIGH'
        elif score >= 0.6:
            return 'MEDIUM-HIGH'
        elif score >= 0.4:
            return 'MEDIUM'
        elif score >= 0.2:
            return 'LOW-MEDIUM'
        else:
            return 'LOW'
    
    def _get_recommendation(self, score: float, category: str) -> str:
        """Generate recommendation based on confidence score"""
        if score >= 0.8:
            return f"High confidence. Document can be auto-routed as {category}."
        elif score >= 0.6:
            return f"Good confidence. Recommend quick review before routing as {category}."
        elif score >= 0.4:
            return f"Medium confidence. Manual review recommended for {category} classification."
        else:
            return f"Low confidence. Thorough manual review required. Tentatively classified as {category}."