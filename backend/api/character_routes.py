from flask import Blueprint, request, jsonify
from backend.services.character_manager import CharacterManager
from backend.utils.logger import setup_logging

character_bp = Blueprint('character', __name__)
logger = setup_logging()
char_manager = CharacterManager()

@character_bp.route('/characters', methods=['GET'])
def list_characters():
    try:
        characters = char_manager.list_characters()
        char_data = [char_manager.get_character(c) for c in characters]
        return jsonify({'characters': char_data})
    except Exception as e:
        logger.error(f'Error listing characters: {str(e)}')
        return jsonify({'error': 'Failed to list characters'}), 500

@character_bp.route('/character/current', methods=['GET'])
def get_current():
    try:
        current = char_manager.get_current_character()
        return jsonify({'character': current})
    except Exception as e:
        logger.error(f'Error getting current character: {str(e)}')
        return jsonify({'error': 'Failed to get character'}), 500

@character_bp.route('/character/select', methods=['POST'])
def select_character():
    try:
        data = request.get_json()
        name = data.get('name')
        
        if not name:
            return jsonify({'error': 'Character name required'}), 400
        
        if char_manager.set_character(name):
            character = char_manager.get_current_character()
            logger.info(f'Character changed to: {name}')
            return jsonify({'success': True, 'character': character})
        else:
            return jsonify({'error': 'Invalid character name'}), 400
    except Exception as e:
        logger.error(f'Error selecting character: {str(e)}')
        return jsonify({'error': 'Failed to select character'}), 500
