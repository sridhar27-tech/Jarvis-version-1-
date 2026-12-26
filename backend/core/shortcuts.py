"""
Keyboard Shortcuts Registry for JARVIS v2.2
Shared reference mapping for desktop and CLI clients.
"""

DEFAULT_SHORTCUTS = [
    {"id": "command_palette", "keys": "Ctrl+K", "description": "Toggle Command Palette"},
    {"id": "send_message", "keys": "Enter", "description": "Send chat message"},
    {"id": "newline", "keys": "Shift+Enter", "description": "Insert newline in chat input"},
    {"id": "voice_toggle", "keys": "Ctrl+Shift+V", "description": "Start/stop voice input"},
    {"id": "settings", "keys": "Ctrl+,", "description": "Open Settings panel"},
]


def get_shortcuts():
    return list(DEFAULT_SHORTCUTS)
