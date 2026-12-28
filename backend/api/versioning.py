from flask import Blueprint

def create_versioned_blueprint(name: str, version: str):
    return Blueprint(name, __name__, url_prefix=f'/api/v{version}/{name}')

v1_audio = create_versioned_blueprint('audio', '1')
v1_health = create_versioned_blueprint('health', '1')
