"""
JSON to SQLite Migration Utility
Migrates data from v1.0 JSON storage to v2.0 SQLite database
"""

import json
from pathlib import Path
from sqlalchemy.orm import Session
from datetime import datetime
from typing import Dict, List
import uuid

from . import crud, SessionLocal
from auth import hash_password


def migrate_conversations_from_json(json_path: Path, default_user_id: str, db: Session):
    """
    Migrate conversations from JSON file to database
    
    Args:
        json_path: Path to conversations.json
        default_user_id: User ID to assign conversations to
        db: Database session
    """
    if not json_path.exists():
        print(f"No JSON file found at {json_path}")
        return 0
    
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        messages_data = data.get("messages", [])
        migrated_count = 0
        
        # Create a single conversation for the migration
        conversation = crud.create_conversation(
            db,
            user_id=default_user_id,
            title="Migrated from v1.0"
        )
        
        # Migrate each message
        for msg in messages_data:
            crud.create_message(
                db,
                conversation_id=conversation.id,
                role=msg.get("role", "user"),
                content=msg.get("content", ""),
                metadata=msg.get("metadata", {})
            )
            migrated_count += 1
        
        print(f"✅ Migrated {migrated_count} messages to conversation {conversation.id}")
        return migrated_count
        
    except Exception as e:
        print(f"❌ Error migrating conversations: {e}")
        return 0


def create_default_user(db: Session, username: str = "admin", email: str = "admin@jarvis.ai", password: str = "jarvis2024") -> str:
    """
    Create a default user for migration
    
    Returns:
        str: User ID
    """
    # Check if user exists
    existing_user = crud.get_user_by_username(db, username)
    if existing_user:
        print(f"User '{username}' already exists")
        return existing_user.id
    
    # Create new user
    password_hash = hash_password(password)
    user = crud.create_user(
        db,
        username=username,
        email=email,
        password_hash=password_hash,
        full_name="Administrator"
    )
    
    print(f"✅ Created default user: {username}")
    print(f"   Email: {email}")
    print(f"   Password: {password}")
    print(f"   User ID: {user.id}")
    
    return user.id


def run_migration(conversations_json_path: str = None):
    """
    Run the complete migration from JSON to SQLite
    
    Args:
        conversations_json_path: Optional path to conversations.json
    """
    print("=" * 60)
    print("🔄 Starting Migration: JSON → SQLite")
    print("=" * 60)
    
    db = SessionLocal()
    
    try:
        # Step 1: Create default user
        print("\n📝 Step 1: Creating default user...")
        user_id = create_default_user(db)
        
        # Step 2: Migrate conversations
        if conversations_json_path:
            json_path = Path(conversations_json_path)
        else:
            # Try default location
            json_path = Path(__file__).parent.parent.parent / "data" / "conversations.json"
        
        print(f"\n📝 Step 2: Migrating conversations from {json_path}...")
        message_count = migrate_conversations_from_json(json_path, user_id, db)
        
        # Step 3: Show statistics
        print("\n📊 Migration Statistics:")
        stats = crud.get_user_stats(db, user_id)
        print(f"   Total Conversations: {stats['total_conversations']}")
        print(f"   Total Messages: {stats['total_messages']}")
        
        print("\n" + "=" * 60)
        print("✅ Migration Complete!")
        print("=" * 60)
        
        return True
        
    except Exception as e:
        print(f"\n❌ Migration failed: {e}")
        return False
        
    finally:
        db.close()


if __name__ == "__main__":
    import sys
    
    json_path = sys.argv[1] if len(sys.argv) > 1 else None
    run_migration(json_path)
