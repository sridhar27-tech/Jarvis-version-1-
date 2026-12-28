from flask_socketio import SocketIO, emit
from typing import Dict

class WebSocketHandler:
    def __init__(self, app=None):
        self.socketio = SocketIO(app) if app else SocketIO()
        self.clients = {}
    
    def register_events(self):
        @self.socketio.on('connect')
        def handle_connect():
            emit('connected', {'status': 'Connection established'})
        
        @self.socketio.on('disconnect')
        def handle_disconnect():
            emit('disconnected', {'status': 'Connection closed'})
        
        @self.socketio.on('message')
        def handle_message(data):
            emit('message', {'data': data}, broadcast=True)
