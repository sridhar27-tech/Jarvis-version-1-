from flask import jsonify
from backend.utils.logger import setup_logging

logger = setup_logging()

def register_error_handlers(app):
    @app.errorhandler(404)
    def not_found(error):
        logger.warning(f'404 error: {error}')
        return jsonify({'error': 'Resource not found'}), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        logger.error(f'500 error: {error}')
        return jsonify({'error': 'Internal server error'}), 500
