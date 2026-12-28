from flask import Blueprint, request, jsonify, send_file
import json
from backend.services.character_state_persistence import CharacterStatePersistence

export_bp = Blueprint('export', __name__)
persistence = CharacterStatePersistence()

@export_bp.route('/character/export/<character_name>', methods=['GET'])
def export_character(character_name):
    try:
        state = persistence.load_state(character_name)
        
        if not state:
            return jsonify({'error': 'No state found for character'}), 404
        
        # Create export data
        export_data = {
            'character': character_name,
            'state': state,
            'version': '1.0'
        }
        
        return jsonify(export_data)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@export_bp.route('/character/import', methods=['POST'])
def import_character():
    try:
        data = request.get_json()
        
        if not data or 'character' not in data or 'state' not in data:
            return jsonify({'error': 'Invalid import data'}), 400
        
        character = data['character']
        state = data['state']
        
        success = persistence.save_state(character, state)
        
        if success:
            return jsonify({'success': True, 'message': 'Character imported successfully'})
        else:
            return jsonify({'error': 'Failed to import character'}), 500
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@export_bp.route('/character/export/all', methods=['GET'])
def export_all_characters():
    try:
        all_states = persistence.load_all_states()
        
        export_data = {
            'characters': all_states,
            'version': '1.0'
        }
        
        return jsonify(export_data)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500
