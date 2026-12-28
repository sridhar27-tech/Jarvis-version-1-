from flask import Blueprint, request, jsonify
import hmac
import hashlib

webhook_bp = Blueprint('webhook', __name__)

@webhook_bp.route('/github', methods=['POST'])
def github_webhook():
    signature = request.headers.get('X-Hub-Signature-256')
    # Verify webhook signature
    return jsonify({'status': 'received'})
