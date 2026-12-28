from flask import Blueprint, jsonify

docs_bp = Blueprint('docs', __name__)

@docs_bp.route('/api/docs', methods=['GET'])
def api_documentation():
    docs = {
        'endpoints': [
            {
                'path': '/audio/process',
                'method': 'POST',
                'description': 'Process audio file'
            },
            {
                'path': '/health',
                'method': 'GET',
                'description': 'Check system health'
            }
        ]
    }
    return jsonify(docs)
