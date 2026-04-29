import razorpay
from flask import current_app

class PaymentHelper:
    def __init__(self):
        self.configured = False
        self.client = None
        self.key_id = None
    
    def init_app(self, app):
        """Initialize with Flask app context"""
        try:
            import razorpay
            key_id = app.config.get('RAZORPAY_KEY_ID', '')
            key_secret = app.config.get('RAZORPAY_KEY_SECRET', '')
            
            if key_id and key_id != 'your-razorpay-key':
                self.client = razorpay.Client(auth=(key_id, key_secret))
                self.key_id = key_id
                self.configured = True
                print("Payment Service: Configured with Razorpay")
            else:
                print("Payment Service: Running in mock mode")
        except ImportError:
            print("Payment Service: Razorpay not installed, running in mock mode")
        except Exception as e:
            print(f"Payment Service: Error - {e}, running in mock mode")
    
    def create_order(self, amount, receipt_number):
        if not self.configured or not self.client:
            # Mock order
            import uuid
            mock_order_id = f"order_mock_{uuid.uuid4().hex[:10]}"
            print(f"[PAYMENT MOCK] Created order: {mock_order_id} for Rs.{amount}")
            return {
                'order_id': mock_order_id,
                'amount': int(amount * 100),
                'key_id': 'mock_key',
                'currency': 'INR'
            }, None
        
        try:
            amount_in_paise = int(amount * 100)
            order = self.client.order.create({
                'amount': amount_in_paise,
                'currency': 'INR',
                'receipt': receipt_number,
                'payment_capture': 1
            })
            return {
                'order_id': order['id'],
                'amount': amount_in_paise,
                'key_id': self.key_id,
                'currency': 'INR'
            }, None
        except Exception as e:
            return None, str(e)
    
    def verify_payment(self, payment_id, order_id, signature):
        if not self.configured:
            return True  # Auto-verify in mock mode
        
        try:
            self.client.utility.verify_payment_signature({
                'razorpay_order_id': order_id,
                'razorpay_payment_id': payment_id,
                'razorpay_signature': signature
            })
            return True
        except:
            return False

# Create instance but DON'T initialize yet
payment_helper = PaymentHelper()