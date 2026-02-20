"""
Conversation Manager for Peruquois Support Bot
Handles persistent conversation storage and management

VERSION: 2025-08-14-v2 - Added date_filter support for statistics
UPDATED: Force deployment to fix /stats commands
"""

import json
import logging
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
import logging

logger = logging.getLogger(__name__)

@dataclass
class PersistentConversation:
    """Enhanced conversation with persistence"""
    user_id: int
    username: str
    first_name: str
    language: str
    messages: List[Dict]
    status: str  # 'active', 'escalated', 'resolved'
    assigned_operator: Optional[int] = None
    escalation_requests_count: int = 0  # Track how many times user requested human help
    last_bot_message_id: Optional[int] = None  # ID of last bot message for editing
    created_at: str = None
    updated_at: str = None
    last_user_message: str = ""
    last_bot_response: str = ""
    needs_response: bool = True
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now().isoformat()
        self.updated_at = datetime.now().isoformat()

class ConversationManager:
    """Manages persistent conversation storage"""
    
    def __init__(self, storage_file: str = "data/conversations.json"):
        self.storage_file = storage_file
        self.conversations: Dict[int, PersistentConversation] = {}
        self.ensure_data_dir()
        self.load_conversations()
    
    def ensure_data_dir(self):
        """Create data directory if not exists"""
        os.makedirs(os.path.dirname(self.storage_file), exist_ok=True)
    
    def load_conversations(self):
        """Load conversations from JSON file"""
        try:
            if os.path.exists(self.storage_file):
                with open(self.storage_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    
                for user_id_str, conv_data in data.items():
                    user_id = int(user_id_str)
                    self.conversations[user_id] = PersistentConversation(**conv_data)
                    
                logger.info(f"✅ Loaded {len(self.conversations)} conversations from storage")
            else:
                logger.info("📝 No existing conversations file, starting fresh")
                
        except Exception as e:
            logger.error(f"❌ Error loading conversations: {e}")
            self.conversations = {}
    
    def save_conversations(self):
        """Save conversations to JSON file"""
        try:
            # Convert to serializable format
            data = {}
            for user_id, conv in self.conversations.items():
                data[str(user_id)] = asdict(conv)
            
            with open(self.storage_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                
            logger.debug(f"💾 Saved {len(self.conversations)} conversations to storage")
            
        except Exception as e:
            logger.error(f"❌ Error saving conversations: {e}")
    
    def get_or_create_conversation(self, user_id: int, username: str = "", 
                                 first_name: str = "", language: str = "en") -> PersistentConversation:
        """Get existing conversation or create new one"""
        if user_id not in self.conversations:
            self.conversations[user_id] = PersistentConversation(
                user_id=user_id,
                username=username,
                first_name=first_name,
                language=language,
                messages=[],
                status='active'
            )
            logger.info(f"📝 Created new conversation for user {user_id} (@{username})")
            self.save_conversations()
        
        return self.conversations[user_id]
    
    def update_conversation(self, user_id: int, **kwargs):
        """Update conversation and save"""
        if user_id in self.conversations:
            conv = self.conversations[user_id]
            for key, value in kwargs.items():
                if hasattr(conv, key):
                    setattr(conv, key, value)
            conv.updated_at = datetime.now().isoformat()
            self.save_conversations()
    
    def add_message(self, user_id: int, message_type: str, content: str, **extra_data):
        """Add message to conversation with AI metadata support"""
        if user_id in self.conversations:
            conv = self.conversations[user_id]
            
            message = {
                "type": message_type,
                "content": content,
                "timestamp": datetime.now().isoformat(),
                **extra_data  # Include AI metadata like model_used, tokens_used, cost_estimate, etc.
            }
            
            conv.messages.append(message)
            conv.updated_at = datetime.now().isoformat()
            
            # Update last user message for quick access
            if message_type == "user":
                conv.last_user_message = content
            
            self.save_conversations()
            logger.debug(f"💬 Added {message_type} message to conversation {user_id}")
    
    def get_open_conversations(self) -> List[PersistentConversation]:
        """Get all conversations that need response (active or escalated with needs_response=True)"""
        open_conversations = []
        
        for conv in self.conversations.values():
            if conv.status in ['active', 'escalated'] and conv.needs_response:
                open_conversations.append(conv)
        
        # Sort by updated_at (oldest first for priority)
        open_conversations.sort(key=lambda x: x.updated_at)
        return open_conversations
    
    def escalate_conversation(self, user_id: int):
        """Mark conversation as escalated"""
        if user_id in self.conversations:
            conv = self.conversations[user_id]
            conv.status = 'escalated'
            conv.needs_response = True
            conv.updated_at = datetime.now().isoformat()
            self.save_conversations()
            logger.info(f"🚨 Escalated conversation for user {user_id}")
    
    def take_conversation(self, user_id: int, operator_id: int):
        """Assign conversation to operator"""
        if user_id in self.conversations:
            conv = self.conversations[user_id]
            conv.assigned_operator = operator_id
            conv.status = 'active'  # Change from escalated to active
            conv.updated_at = datetime.now().isoformat()
            self.save_conversations()
            logger.info(f"👤 Conversation {user_id} taken by operator {operator_id}")
    
    def get_escalated_conversations(self) -> List[PersistentConversation]:
        """Get conversations escalated to support team"""
        escalated = []
        for conv in self.conversations.values():
            if conv.status == 'escalated':
                escalated.append(conv)
        
        escalated.sort(key=lambda x: x.updated_at)
        return escalated
    
    def mark_resolved(self, user_id: int, operator_id: int = None):
        """Mark conversation as resolved"""
        if user_id in self.conversations:
            conv = self.conversations[user_id]
            conv.status = 'resolved'
            conv.needs_response = False
            conv.updated_at = datetime.now().isoformat()
            if operator_id:
                conv.assigned_operator = operator_id
            self.save_conversations()
            logger.info(f"✅ Marked conversation resolved for user {user_id}")
    
    def update_last_bot_message_id(self, user_id: int, message_id: int):
        """Update the ID of the last bot message for editing purposes"""
        if user_id in self.conversations:
            conv = self.conversations[user_id]
            conv.last_bot_message_id = message_id
            conv.updated_at = datetime.now().isoformat()
            self.save_conversations()
            logger.debug(f"📝 Updated last bot message ID for user {user_id}: {message_id}")
    
    def cleanup_old_conversations(self, days: int = 30):
        """Remove resolved conversations older than specified days
        
        DISABLED: 2025-08-14 - Keep all conversations for long-term analytics and AI training
        """
        # DISABLED: Keep all conversations for business analytics and AI training
        logger.info(f"🚫 Cleanup disabled - keeping all conversations for analytics")
        return
        
        # OLD CODE (commented out):
        # cutoff_date = datetime.now() - timedelta(days=days)
        # 
        # to_remove = []
        # for user_id, conv in self.conversations.items():
        #     if conv.status == 'resolved':
        #         updated_at = datetime.fromisoformat(conv.updated_at)
        #         if updated_at < cutoff_date:
        #             to_remove.append(user_id)
        # 
        # for user_id in to_remove:
        #     del self.conversations[user_id]
        # 
        # if to_remove:
        #     self.save_conversations()
        #     logger.info(f"🧹 Cleaned up {len(to_remove)} old resolved conversations")
    
    def get_stats(self, date_filter: str = None) -> Dict:
        """Get conversation statistics with optional date filtering
        
        UPDATED: 2025-08-14 - Added date_filter support for /stats today/week/month
        """
        from datetime import datetime, timedelta
        
        # Filter conversations by date if specified
        conversations_to_count = self.conversations.values()
        
        if date_filter:
            now = datetime.now()
            
            if date_filter == 'today':
                start_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
            elif date_filter == 'week':
                # Start of current week (Monday)
                days_since_monday = now.weekday()
                start_date = (now - timedelta(days=days_since_monday)).replace(hour=0, minute=0, second=0, microsecond=0)
            elif date_filter == 'month':
                # Start of current month
                start_date = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            else:
                start_date = None
            
            if start_date:
                conversations_to_count = [
                    c for c in self.conversations.values()
                    if datetime.fromisoformat(c.created_at) >= start_date
                ]
        
        total = len(conversations_to_count)
        active = len([c for c in conversations_to_count if c.status == 'active'])
        escalated = len([c for c in conversations_to_count if c.status == 'escalated'])
        resolved = len([c for c in conversations_to_count if c.status == 'resolved'])
        needs_response = len([c for c in conversations_to_count if c.needs_response])
        
        return {
            'total': total,
            'active': active,
            'escalated': escalated,
            'resolved': resolved,
            'needs_response': needs_response
        }
    
    def get_conversation_summary(self, user_id: int) -> str:
        """Get formatted conversation summary for support team"""
        if user_id not in self.conversations:
            return "❌ Conversation not found"
        
        conv = self.conversations[user_id]
        
        # Smart username display
        if conv.username and conv.username != "unknown":
            user_display = f"@{conv.username}"
        else:
            user_display = f"User {conv.user_id}"
        
        # Format time
        created = datetime.fromisoformat(conv.created_at)
        updated = datetime.fromisoformat(conv.updated_at)
        
        summary = f"""
👤 User: {user_display} ({conv.first_name})
🆔 User ID: {conv.user_id}
🌐 Language: {conv.language}
📊 Status: {conv.status.upper()}
⏰ Created: {created.strftime('%Y-%m-%d %H:%M')}
🔄 Updated: {updated.strftime('%Y-%m-%d %H:%M')}
💬 Messages: {len(conv.messages)}
❓ Needs Response: {'Yes' if conv.needs_response else 'No'}
"""
        
        if conv.assigned_operator:
            summary += f"👨‍💼 Assigned: Operator {conv.assigned_operator}\n"
        
        if conv.last_user_message:
            summary += f"\n📝 Last User Message:\n{conv.last_user_message[:200]}...\n"
        
        return summary.strip()

