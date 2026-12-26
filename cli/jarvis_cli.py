"""
JARVIS CLI - Command Line Interface
Interactive terminal interface for JARVIS AI Assistant.
"""

import click
import requests
from typing import Optional
import json
import sys

# Backend configuration
BACKEND_URL = "http://127.0.0.1:8000"

def print_colored(text: str, color: str = "cyan"):
    """Print colored text to terminal"""
    colors = {
        "cyan": "\033[96m",
        "green": "\033[92m",
        "yellow": "\033[93m",
        "red": "\033[91m",
        "blue": "\033[94m",
        "reset": "\033[0m"
    }
    print(f"{colors.get(color, '')}{text}{colors['reset']}")

def print_jarvis_header():
    """Print JARVIS CLI header"""
    header = """
    ╔═══════════════════════════════════════════════╗
    ║                                               ║
    ║          J.A.R.V.I.S  CLI v2.2.0            ║
    ║     Just A Rather Very Intelligent System     ║
    ║                                               ║
    ╚═══════════════════════════════════════════════╝
    """
    print_colored(header, "cyan")

def check_backend() -> bool:
    """Check if backend server is running"""
    try:
        response = requests.get(f"{BACKEND_URL}/status", timeout=5)
        return response.status_code == 200
    except:
        return False

@click.group()
def cli():
    """JARVIS AI Assistant - Command Line Interface"""
    pass

@cli.command()
def chat():
    """Start interactive chat session with JARVIS"""
    print_jarvis_header()
    
    if not check_backend():
        print_colored("Error: Backend server is not running!", "red")
        print_colored("Please start the backend server first:", "yellow")
        print_colored("  cd backend && python main.py", "yellow")
        return
    
    print_colored("Connected to JARVIS backend", "green")
    print_colored("Type 'exit' or 'quit' to end the session\n", "yellow")
    
    while True:
        try:
            # Get user input
            user_input = input("\033[96mYou: \033[0m")
            
            if user_input.lower() in ['exit', 'quit', 'bye']:
                print_colored("JARVIS: Goodbye! Have a great day.", "cyan")
                break
            
            if not user_input.strip():
                continue
            
            # Send to backend
            response = requests.post(
                f"{BACKEND_URL}/chat",
                json={"message": user_input, "conversation_id": "cli-user"},
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                print_colored(f"JARVIS: {data['response']}\n", "cyan")
            else:
                print_colored(f"Error: {response.status_code}", "red")
                
        except KeyboardInterrupt:
            print_colored("\n\nJARVIS: Session interrupted. Goodbye!", "yellow")
            break
        except requests.exceptions.Timeout:
            print_colored("Error: Request timed out. Please try again.", "red")
        except Exception as e:
            print_colored(f"Error: {str(e)}", "red")

@cli.command()
@click.argument('question')
def ask(question: str):
    """Ask JARVIS a single question"""
    if not check_backend():
        print_colored("Error: Backend server is not running!", "red")
        return
    
    try:
        response = requests.post(
            f"{BACKEND_URL}/chat",
            json={"message": question, "conversation_id": "cli-user"},
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            print_colored(f"\nJARVIS: {data['response']}\n", "cyan")
        else:
            print_colored(f"Error: {response.status_code}", "red")
            
    except Exception as e:
        print_colored(f"Error: {str(e)}", "red")

@cli.command()
def voice():
    """Start voice interaction with JARVIS"""
    print_jarvis_header()
    
    if not check_backend():
        print_colored("Error: Backend server is not running!", "red")
        return
    
    print_colored("Voice Mode Activated", "green")
    print_colored("Press Enter to start speaking, or type 'exit' to quit\n", "yellow")
    
    while True:
        try:
            command = input("\033[96mPress Enter to speak (or 'exit'): \033[0m")
            
            if command.lower() in ['exit', 'quit']:
                print_colored("JARVIS: Voice mode deactivated.", "cyan")
                break
            
            print_colored("Listening... Speak now.", "yellow")
            
            # Send voice request to backend
            response = requests.post(
                f"{BACKEND_URL}/voice",
                json={"use_microphone": True, "speak_response": True},
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                
                if data['success']:
                    print_colored(f"You said: {data['transcribed_text']}", "green")
                    print_colored(f"JARVIS: {data['response']}\n", "cyan")
                else:
                    print_colored("Could not understand audio. Please try again.", "red")
            else:
                print_colored(f"Error: {response.status_code}", "red")
                
        except KeyboardInterrupt:
            print_colored("\n\nVoice mode deactivated.", "yellow")
            break
        except Exception as e:
            print_colored(f"Error: {str(e)}", "red")

@cli.command()
@click.option('--limit', '-l', default=10, help='Number of messages to show')
def history(limit: int):
    """View conversation history"""
    if not check_backend():
        print_colored("Error: Backend server is not running!", "red")
        return
    
    try:
        response = requests.get(f"{BACKEND_URL}/history?limit={limit}", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            messages = data['messages']
            
            if not messages:
                print_colored("No conversation history found.", "yellow")
                return
            
            print_colored(f"\n=== Conversation History ({data['total_messages']} messages) ===\n", "cyan")
            
            for msg in messages:
                role = "You" if msg['role'] == 'user' else "JARVIS"
                color = "green" if msg['role'] == 'user' else "cyan"
                timestamp = msg['timestamp'][:19].replace('T', ' ')
                
                print_colored(f"[{timestamp}] {role}:", color)
                print(f"  {msg['content']}\n")
        else:
            print_colored(f"Error: {response.status_code}", "red")
            
    except Exception as e:
        print_colored(f"Error: {str(e)}", "red")

@cli.command()
@click.confirmation_option(prompt='Are you sure you want to clear the conversation history?')
def clear():
    """Clear conversation history"""
    if not check_backend():
        print_colored("Error: Backend server is not running!", "red")
        return
    
    try:
        response = requests.delete(f"{BACKEND_URL}/history", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print_colored(f"✓ {data['message']}", "green")
            print_colored(f"  Cleared {data['cleared_count']} messages", "yellow")
        else:
            print_colored(f"Error: {response.status_code}", "red")
            
    except Exception as e:
        print_colored(f"Error: {str(e)}", "red")

@cli.command()
def status():
    """Check JARVIS system status"""
    print_jarvis_header()
    
    try:
        response = requests.get(f"{BACKEND_URL}/status", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            
            print_colored("=== System Status ===\n", "cyan")
            print_colored(f"Status:          {data['status'].upper()}", "green")
            print_colored(f"Version:         {data['version']}", "cyan")
            print_colored(f"AI Model:        {data['model_available']}", "cyan")
            print_colored(f"Ollama:          {'Connected ✓' if data['ollama_connected'] else 'Disconnected ✗'}", 
                         "green" if data['ollama_connected'] else "red")
            print_colored(f"Memory Size:     {data['memory_size']} messages", "cyan")
            print_colored(f"Uptime:          {data['uptime']}", "cyan")
            print()
        else:
            print_colored("Backend is not responding properly", "red")
            
    except Exception as e:
        print_colored("Backend server is not running", "red")
        print_colored(f"Error: {str(e)}", "yellow")
        print_colored("\nTo start the backend:", "cyan")
        print_colored("  cd backend && python main.py", "yellow")

@cli.command()
def models():
    """List available AI models from the backend registry"""
    if not check_backend():
        print_colored("Error: Backend server is not running!", "red")
        return
    try:
        response = requests.get(f"{BACKEND_URL}/api/models", timeout=10)
        if response.status_code == 200:
            print_colored(json.dumps(response.json(), indent=2), "cyan")
        else:
            print_colored(f"Error: {response.status_code}", "red")
    except Exception as e:
        print_colored(f"Error: {str(e)}", "red")

@cli.command(name="rag-ask")
@click.argument("question")
def rag_ask(question: str):
    """Query JARVIS with RAG knowledge-base context injection"""
    if not check_backend():
        print_colored("Error: Backend server is not running!", "red")
        return
    try:
        response = requests.post(
            f"{BACKEND_URL}/chat/rag",
            json={"message": question, "conversation_id": "cli-rag"},
            timeout=30,
        )
        if response.status_code == 200:
            print_colored(f"JARVIS: {response.json().get('response')}", "cyan")
        else:
            print_colored(f"Error: {response.status_code}", "red")
    except Exception as e:
        print_colored(f"Error: {str(e)}", "red")

@cli.command(name="cache-stats")
def cache_stats():
    """Display JARVIS cache backend and hit-rate statistics"""
    if not check_backend():
        print_colored("Error: Backend server is not running!", "red")
        return
    try:
        response = requests.get(f"{BACKEND_URL}/api/cache/stats", timeout=10)
        if response.status_code == 200:
            print_colored(json.dumps(response.json(), indent=2), "green")
        else:
            print_colored(f"Error: {response.status_code}", "red")
    except Exception as e:
        print_colored(f"Error: {str(e)}", "red")

@cli.command()
def plugins():
    """List installed JARVIS plugins"""
    if not check_backend():
        print_colored("Error: Backend server is not running!", "red")
        return
    resp = requests.get(f"{BACKEND_URL}/api/plugins", timeout=10)
    print_colored(json.dumps(resp.json(), indent=2), "cyan")

@cli.command()
def metrics():
    """Display JARVIS observability metrics"""
    if not check_backend():
        print_colored("Error: Backend server is not running!", "red")
        return
    resp = requests.get(f"{BACKEND_URL}/api/metrics", timeout=10)
    print_colored(json.dumps(resp.json(), indent=2), "green")

@cli.command()
def prompts():
    """List saved prompt templates"""
    if not check_backend():
        print_colored("Error: Backend server is not running!", "red")
        return
    resp = requests.get(f"{BACKEND_URL}/api/prompts", timeout=10)
    print_colored(json.dumps(resp.json(), indent=2), "cyan")

@cli.command(name="export-chat")
@click.option("--format", "fmt", default="markdown", type=click.Choice(["json", "markdown"]))
def export_chat(fmt: str):
    """Export conversation history as JSON or Markdown"""
    if not check_backend():
        print_colored("Error: Backend server is not running!", "red")
        return
    resp = requests.get(f"{BACKEND_URL}/api/export/history", params={"format": fmt}, timeout=10)
    print(resp.text)

@cli.command(name="stream-ask")
@click.argument("question")
def stream_ask(question: str):
    """Stream JARVIS response via Server-Sent Events (/chat/stream)"""
    if not check_backend():
        print_colored("Error: Backend server is not running!", "red")
        return
    with requests.post(
        f"{BACKEND_URL}/chat/stream",
        json={"message": question, "conversation_id": "cli-stream"},
        stream=True,
        timeout=60,
    ) as resp:
        for line in resp.iter_lines(decode_unicode=True):
            if line and line.startswith("data: "):
                payload = json.loads(line[6:])
                if "delta" in payload:
                    print(payload["delta"], end="", flush=True)
        print()

@cli.command()
def flags():
    """List JARVIS feature flags"""
    if not check_backend():
        print_colored("Error: Backend server is not running!", "red")
        return
    resp = requests.get(f"{BACKEND_URL}/api/flags", timeout=10)
    print_colored(json.dumps(resp.json(), indent=2), "cyan")

@cli.command()
def analytics():
    """Display JARVIS usage analytics summary"""
    if not check_backend():
        print_colored("Error: Backend server is not running!", "red")
        return
    resp = requests.get(f"{BACKEND_URL}/api/analytics/summary", timeout=10)
    print_colored(json.dumps(resp.json(), indent=2), "green")

@cli.command()
def notifications():
    """List JARVIS notifications"""
    if not check_backend():
        print_colored("Error: Backend server is not running!", "red")
        return
    resp = requests.get(f"{BACKEND_URL}/api/notifications", timeout=10)
    print_colored(json.dumps(resp.json(), indent=2), "yellow")

if __name__ == '__main__':
    cli()
