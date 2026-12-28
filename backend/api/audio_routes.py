from flask import Blueprint, request, jsonify
from backend.utils.logger import setup_logging

audio_bp = Blueprint('audio', __name__)
logger = setup_logging()

@audio_bp.route('/process', methods=['POST'])
def process_audio():
    try:
        if 'audio' not in request.files:
            logger.warning('Audio file missing in request')
            return jsonify({'error': 'No audio file provided'}), 400
        
        audio_file = request.files['audio']
        logger.info(f'Processing audio file: {audio_file.filename}')
        
        # Process audio here
        return jsonify({'status': 'success', 'message': 'Audio processed'})
    except Exception as e:
        logger.error(f'Error processing audio: {str(e)}')
        return jsonify({'error': 'Internal server error'}), 500

@audio_bp.route('/status', methods=['GET'])
def audio_status():
    return jsonify({'status': 'operational'})
