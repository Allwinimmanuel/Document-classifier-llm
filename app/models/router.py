import logging
from typing import Dict, List, Any

logger = logging.getLogger(__name__)

class DocumentRouter:
    """Route documents to appropriate departments"""
    
    def __init__(self):
        # Define routing rules
        self.routing_rules = {
            'INVOICE': {
                'primary_department': 'Accounts Payable',
                'secondary_departments': ['Finance', 'Procurement'],
                'priority': 'HIGH',
                'sla_hours': 24
            },
            'PURCHASE_ORDER': {
                'primary_department': 'Procurement',
                'secondary_departments': ['Warehouse', 'Finance'],
                'priority': 'HIGH',
                'sla_hours': 12
            },
            'CONTRACT': {
                'primary_department': 'Legal',
                'secondary_departments': ['Management', 'Compliance'],
                'priority': 'CRITICAL',
                'sla_hours': 48
            },
            'RECEIPT': {
                'primary_department': 'Accounts Receivable',
                'secondary_departments': ['Finance'],
                'priority': 'MEDIUM',
                'sla_hours': 48
            },
            'QUOTATION': {
                'primary_department': 'Sales',
                'secondary_departments': ['Procurement', 'Finance'],
                'priority': 'MEDIUM',
                'sla_hours': 24
            },
            'DELIVERY_NOTE': {
                'primary_department': 'Warehouse',
                'secondary_departments': ['Logistics', 'Customer Service'],
                'priority': 'HIGH',
                'sla_hours': 12
            },
            'CREDIT_NOTE': {
                'primary_department': 'Accounts Receivable',
                'secondary_departments': ['Customer Service', 'Finance'],
                'priority': 'HIGH',
                'sla_hours': 24
            },
            'STATEMENT': {
                'primary_department': 'Finance',
                'secondary_departments': ['Accounting'],
                'priority': 'MEDIUM',
                'sla_hours': 72
            },
            'REPORT': {
                'primary_department': 'Management',
                'secondary_departments': ['Analytics', 'Strategy'],
                'priority': 'LOW',
                'sla_hours': 96
            },
            'OTHER': {
                'primary_department': 'General Administration',
                'secondary_departments': ['Document Management'],
                'priority': 'LOW',
                'sla_hours': 96
            }
        }
        
        # Department contact information
        self.department_contacts = {
            'Accounts Payable': {
                'email': 'ap@company.com',
                'slack': '#accounts-payable',
                'manager': 'John Smith'
            },
            'Procurement': {
                'email': 'procurement@company.com',
                'slack': '#procurement',
                'manager': 'Jane Doe'
            },
            'Legal': {
                'email': 'legal@company.com',
                'slack': '#legal',
                'manager': 'Robert Johnson'
            },
            'Finance': {
                'email': 'finance@company.com',
                'slack': '#finance',
                'manager': 'Sarah Williams'
            },
            'Warehouse': {
                'email': 'warehouse@company.com',
                'slack': '#warehouse',
                'manager': 'Mike Brown'
            },
            'Sales': {
                'email': 'sales@company.com',
                'slack': '#sales',
                'manager': 'Emily Davis'
            },
            'Accounts Receivable': {
                'email': 'ar@company.com',
                'slack': '#accounts-receivable',
                'manager': 'Tom Wilson'
            },
            'Customer Service': {
                'email': 'support@company.com',
                'slack': '#customer-service',
                'manager': 'David Wilson'
            },
            'General Administration': {
                'email': 'admin@company.com',
                'slack': '#general',
                'manager': 'Lisa Anderson'
            }
        }
    
    def route(self, classification: Dict[str, Any]) -> Dict[str, Any]:
        """Route document based on classification"""
        try:
            primary_category = classification.get('primary_category', 'OTHER')
            
            # Get routing information
            routing_info = self.routing_rules.get(primary_category, self.routing_rules['OTHER'])
            
            # Get primary department details
            primary_dept = routing_info['primary_department']
            primary_contact = self.department_contacts.get(
                primary_dept, 
                self.department_contacts['General Administration']
            )
            
            # Prepare routing result
            result = {
                'primary_department': primary_dept,
                'secondary_departments': routing_info['secondary_departments'],
                'priority': routing_info['priority'],
                'sla_hours': routing_info['sla_hours'],
                'contact_details': primary_contact,
                'routing_reason': self._get_routing_reason(primary_category, classification),
                'auto_forward': self._should_auto_forward(primary_category, classification),
                'requires_approval': self._requires_approval(primary_category, classification)
            }
            
            return result
            
        except Exception as e:
            logger.error(f"Routing error: {str(e)}")
            return {
                'primary_department': 'General Administration',
                'secondary_departments': [],
                'priority': 'LOW',
                'sla_hours': 96,
                'contact_details': self.department_contacts['General Administration'],
                'routing_reason': 'Default routing due to error',
                'auto_forward': False,
                'requires_approval': False
            }
    
    def _get_routing_reason(self, category: str, classification: Dict[str, Any]) -> str:
        """Generate routing reason"""
        reasons = {
            'INVOICE': 'Invoice requires payment processing',
            'PURCHASE_ORDER': 'Purchase order needs procurement review',
            'CONTRACT': 'Contract requires legal review and approval',
            'RECEIPT': 'Receipt needs to be recorded in accounts',
            'QUOTATION': 'Quotation requires sales team evaluation',
            'DELIVERY_NOTE': 'Delivery note needs warehouse confirmation',
            'CREDIT_NOTE': 'Credit note requires financial adjustment',
            'STATEMENT': 'Statement needs financial reconciliation',
            'REPORT': 'Report requires management review',
            'OTHER': 'Document requires general processing'
        }
        
        return reasons.get(category, 'Document requires processing')
    
    def _should_auto_forward(self, category: str, classification: Dict[str, Any]) -> bool:
        """Determine if document should be auto-forwarded"""
        auto_forward_categories = ['INVOICE', 'PURCHASE_ORDER', 'DELIVERY_NOTE']
        return category in auto_forward_categories
    
    def _requires_approval(self, category: str, classification: Dict[str, Any]) -> bool:
        """Determine if document requires approval"""
        approval_categories = ['CONTRACT', 'PURCHASE_ORDER', 'QUOTATION']
        
        # Check for high-value transactions
        key_entities = classification.get('key_entities', {})
        amount = key_entities.get('amount', '')
        
        # If amount is mentioned and seems high, require approval
        if amount and any(indicator in str(amount).lower() for indicator in ['thousand', 'million', 'k', 'm']):
            return True
        
        return category in approval_categories