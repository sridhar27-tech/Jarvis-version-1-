from flask import Blueprint, jsonify
analytics_bp = Blueprint('analytics', __name__)

@analytics_bp.route('/character/stats', methods=['GET'])
def character_stats():
    return jsonify({'stats': 'Character usage statistics'})
