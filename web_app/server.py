"""
Web App Server for TheRedFlagApp native payments.
Serves the web app and handles payment API endpoints.
"""

import os
import sys
import json
from flask import Flask, render_template_string, jsonify, request, send_from_directory
from flask_cors import CORS

# Add bot directory to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from bot.handlers.webapp import web_app_payment_api
from bot.config import settings

app = Flask(__name__)
CORS(app)

# Get the directory where this script is located
WEBAPP_DIR = os.path.dirname(os.path.abspath(__file__))

@app.route('/')
@app.route('/webapp')
def webapp():
    """Serve the main web app page."""
    try:
        with open(os.path.join(WEBAPP_DIR, 'index.html'), 'r') as f:
            html_content = f.read()
        return html_content
    except FileNotFoundError:
        return "Web app files not found", 404

@app.route('/style.css')
def styles():
    """Serve CSS file."""
    return send_from_directory(WEBAPP_DIR, 'style.css', mimetype='text/css')

@app.route('/payment.js')
def scripts():
    """Serve JavaScript file."""
    return send_from_directory(WEBAPP_DIR, 'payment.js', mimetype='application/javascript')

@app.route('/api/process-payment', methods=['POST'])
async def process_payment():
    """Process native payment (Apple Pay, Google Pay, Credit Card)."""
    try:
        payment_data = request.get_json()

        if not payment_data:
            return jsonify({"success": False, "error": "No payment data provided"}), 400

        # Process the payment
        result = await web_app_payment_api.process_native_payment(payment_data)

        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 400

    except Exception as e:
        return jsonify({
            "success": False,
            "error": f"Payment processing failed: {str(e)}"
        }), 500

@app.route('/api/apple-pay/validate', methods=['POST'])
def validate_apple_pay_merchant():
    """Validate Apple Pay merchant session."""
    try:
        validation_data = request.get_json()
        validation_url = validation_data.get('validationURL')

        if not validation_url:
            return jsonify({"error": "Validation URL required"}), 400

        # In production, you would validate this with Apple's servers
        # For now, return a mock response
        return jsonify({
            "merchantSession": {
                "epochTimestamp": 1234567890,
                "expiresAt": 1234567890,
                "merchantSessionIdentifier": "SSH_SESSION_ID",
                "nonce": "nonce_value",
                "merchantIdentifier": "merchant.com.yourcompany.app",
                "domainName": "your-domain.com",
                "displayName": "TheRedFlagApp"
            }
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/pricing')
def get_pricing():
    """Get pricing information for the web app."""
    try:
        # In production, this would get pricing from your database
        # For now, return default pricing
        pricing = {
            "monthly": {
                "price": 9.99,
                "currency": "USD",
                "description": "Monthly Premium Subscription"
            },
            "single": {
                "price": 2.99,
                "currency": "USD",
                "description": "Single Analysis"
            }
        }

        return jsonify(pricing), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/health')
def health_check():
    """Health check endpoint."""
    return jsonify({
        "status": "healthy",
        "service": "TheRedFlagApp Web App",
        "version": "1.0.0"
    }), 200

@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Endpoint not found"}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Internal server error"}), 500

if __name__ == '__main__':
    # Configuration
    debug = os.getenv('FLASK_ENV') == 'development'
    port = int(os.getenv('PORT', 5000))
    host = os.getenv('HOST', '0.0.0.0')

    print(f"Starting TheRedFlagApp Web App server...")
    print(f"Server will run on http://{host}:{port}")
    print(f"Web App URL: http://{host}:{port}/webapp")
    print(f"Debug mode: {debug}")

    app.run(
        host=host,
        port=port,
        debug=debug,
        threaded=True
    )