#!/usr/bin/env python3
"""
Peruquois Support Bot - Advanced AI Integration
Telegram bot for customer support with advanced AI features including:
- RAG (Retrieval Augmented Generation)
- Context management with conversation memory
- Style control with brand-specific prompts
- Smart model selection (GPT-4 vs GPT-3.5)
- Budget monitoring and optimization
"""

import logging
import asyncio
from datetime import datetime, timedelta
import re
from typing import Dict, List, Optional, Any
from dataclasses import dataclass

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ForceReply
from telegram.ext import (
    Application, CommandHandler, MessageHandler, 
    filters, ContextTypes, CallbackQueryHandler
)
from telegram.constants import ParseMode
from openai import OpenAI

# Import our modules
from config.settings import config
from src.knowledge_base import KnowledgeBase
from src.conversation_manager import ConversationManager
from src.advanced_ai_engine import AdvancedAIEngine
# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=getattr(logging, config.LOG_LEVEL),
    handlers=[
        logging.FileHandler(config.LOG_FILE),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class Conversation:
    """Conversation tracking"""
    user_id: int
    username: str
    first_name: str
    language: str
    messages: List[Dict[str, Any]]
    status: str  # 'active', 'escalated', 'resolved'
    assigned_operator: Optional[int] = None
    escalation_requests_count: int = 0  # Track how many times user requested human help
    created_at: datetime = None
    updated_at: datetime = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()
        self.updated_at = datetime.now()

class PeruquoisSupportBot:
    """Main support bot class"""
    
    def __init__(self):
        """Initialize the bot"""
        self.knowledge_base = KnowledgeBase(config.KNOWLEDGE_BASE_PATH)
        self.conversation_manager = ConversationManager("data/conversations.json")
        self.rate_limits: Dict[int, List[datetime]] = {}
        
        # Track pending force replies: {message_id: user_id_to_reply_to}
        self.pending_force_replies: Dict[int, int] = {}
        
        # OpenAI client
        self.openai_client = OpenAI(api_key=config.OPENAI_API_KEY)
        
        # Initialize advanced AI engine
        self.ai_engine = AdvancedAIEngine(
            openai_client=self.openai_client,
            knowledge_base=self.knowledge_base,
            conversation_manager=self.conversation_manager
        )
        
        logger.info("🤖 Peruquois Support Bot initialized with Advanced AI")
        logger.info(f"💾 Loaded conversations: {self.conversation_manager.get_stats()}")
        logger.info("🧠 Advanced AI Engine ready with RAG, context, and style control")
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        user = update.effective_user
        
        # Create or update conversation using manager
        conversation = self.conversation_manager.get_or_create_conversation(
            user_id=user.id,
            username=user.username or "",
            first_name=user.first_name or "",
            language=self._detect_language("Hello")
        )
        
        welcome_message = (
            "🌹 Welcome to Peruquois Support! 🌹\n\n"
            "I'm here to help you with:\n"
            "• Course access and login issues\n"
            "• Payment and billing questions\n"
            "• Technical support\n"
            "• General inquiries about our services\n\n"
            "Just send me your question and I'll do my best to help! 💜\n\n"
            "---\n"
            "🌹 Добро пожаловать в поддержку Peruquois! 🌹\n\n"
            "Я помогу вам с:\n"
            "• Доступом к курсам и входом в систему\n"
            "• Вопросами по оплате\n"
            "• Технической поддержкой\n"
            "• Общими вопросами о наших услугах\n\n"
            "Просто напишите ваш вопрос, и я постараюсь помочь! 💜"
        )
        
        await update.message.reply_text(welcome_message)
        
        # Log message to conversation
        self.conversation_manager.add_message(
            user.id, 'bot', welcome_message, 
            message_type='welcome'
        )
        
        # Log to support group
        await self._log_to_support_group(
            f"🆕 New user started conversation: @{user.username or 'unknown'} ({user.first_name})"
        )
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command - comprehensive operator manual"""
        # Check if it's from support group (operator manual) or user (customer help)
        if update.effective_chat.id == int(config.SUPPORT_GROUP_ID):
            # OPERATOR MANUAL
            help_message = """
📖 **PERUQUOIS SUPPORT BOT - OPERATOR MANUAL**

🤖 **BOT OVERVIEW:**
This bot handles customer support for Peruquois courses. It provides AI-powered responses and escalates complex issues to human operators.

📋 **AVAILABLE COMMANDS:**

🔍 **MONITORING COMMANDS:**
• `/stats` - Show all-time conversation statistics
• `/stats today` - Show today's statistics
• `/stats week` - Show this week's statistics  
• `/stats month` - Show this month's statistics
• `/open` - List all open conversations requiring response

👨‍💼 **OPERATOR COMMANDS:**
• `/reply USER_ID message` - Send response to user
• `/take USER_ID` - Take conversation ownership
• `/resolve USER_ID` - Mark conversation as resolved
• `/help` - Show this manual

🔘 **INLINE BUTTONS:**
When a conversation is escalated, you'll see these buttons:

• **✋ Take Case** - Assign conversation to yourself
• **📝 Reply** - Show reply instructions (removes this button only)
• **✅ Mark Resolved** - Close the conversation

⚠️ **IMPORTANT NOTES:**

🎯 **Reply Button Behavior:**
- Only works if conversation needs response
- Removes Reply button but keeps Take Case and Mark Resolved
- Shows: "Reply to @username: /reply USER_ID your_message"
- Checks conversation status before showing instructions

📊 **Conversation Statuses:**
- **ACTIVE** - User started conversation
- **ESCALATED** - Needs human response
- **RESOLVED** - Conversation closed

🔄 **Auto-Reopening:**
- Resolved conversations reopen if user writes again
- "Needs Response" flag tracks response requirements

💡 **BEST PRACTICES:**

1. **Use /open regularly** to see pending conversations
2. **Take cases** to avoid duplicate responses
3. **Mark resolved** when issue is fully addressed
4. **Check username display** - shows @username or User ID
5. **Use date filters** in /stats for reporting

🚨 **TROUBLESHOOTING:**

❌ **"Invalid user ID"** - Use numeric ID, not username
❌ **"Conversation not found"** - User may not have active conversation
❌ **"Doesn't need response"** - Already answered or resolved

📈 **MONITORING QUALITY:**
- All bot responses are logged with "🤖 BOT HANDLED"
- Silent notifications don't require action
- Monitor for escalation patterns

🎯 **WORKFLOW EXAMPLE:**
1. User writes → Bot responds or escalates
2. Check /open for pending conversations
3. Use Reply button or /reply command
4. Mark resolved when complete
5. Monitor /stats for performance

---
💜 **Questions? Contact the development team!**
            """
        else:
            # CUSTOMER HELP
            help_message = (
                "🆘 **Peruquois Support Help** 🆘\n\n"
                "**For Customers:**\n"
                "• Just send your question in any language\n"
                "• I'll try to help automatically\n"
                "• If needed, I'll connect you with our team\n\n"
                "**Common Issues:**\n"
                "• `I can't access my course`\n"
                "• `Payment not working`\n"
                "• `Facebook login issues`\n"
                "• `How to download materials`\n\n"
                "**Support Team:** @peruquoissuport\n"
                "**Website:** https://www.peruquois.com\n\n"
                "---\n\n"
                "🆘 **Помощь поддержки Peruquois** 🆘\n\n"
                "**Для клиентов:**\n"
                "• Просто напишите ваш вопрос на любом языке\n"
                "• Я постараюсь помочь автоматически\n"
                "• При необходимости подключу нашу команду\n\n"
                "**Частые вопросы:**\n"
                "• `Не могу получить доступ к курсу`\n"
                "• `Проблемы с оплатой`\n"
                "• `Проблемы с входом через Facebook`\n"
                "• `Как скачать материалы`"
            )
        
        await update.message.reply_text(help_message, parse_mode=ParseMode.MARKDOWN)
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle user messages"""
        user = update.effective_user
        message_text = update.message.text
        
        # Check if this is a reply to a force reply message in support group
        if (update.effective_chat.id == int(config.SUPPORT_GROUP_ID) and 
            update.message.reply_to_message and 
            update.message.reply_to_message.message_id in self.pending_force_replies):
            
            # This is a force reply response from an operator
            await self._handle_force_reply_response(update, context)
            return
        
        # Rate limiting
        if not self._check_rate_limit(user.id):
            await update.message.reply_text(
                "Please slow down. You're sending messages too quickly. 🙏\n"
                "Пожалуйста, помедленнее. Вы отправляете сообщения слишком быстро. 🙏"
            )
            return
        
        # Get or create conversation using manager
        detected_language = self._detect_language(message_text)
        conversation = self.conversation_manager.get_or_create_conversation(
            user_id=user.id,
            username=user.username or "",
            first_name=user.first_name or "",
            language=detected_language
        )
        
        # Add user message to conversation
        self.conversation_manager.add_message(
            user.id, 'user', message_text,
            message_id=update.message.message_id
        )
        
        # Update language if changed
        self.conversation_manager.update_conversation(
            user.id, language=detected_language
        )
        
        logger.info(f"📨 Message from @{user.username}: {message_text[:50]}...")
        
        # Check for escalation requests BEFORE AI processing
        escalation_requested = self._detect_escalation_request(message_text)
        if escalation_requested:
            # Increment escalation request counter
            conversation.escalation_requests_count += 1
            self.conversation_manager.update_conversation(
                user.id, escalation_requests_count=conversation.escalation_requests_count
            )
            
            logger.info(f"🔄 Escalation request #{conversation.escalation_requests_count} from user {user.id}")
            
            # Force escalation on 2nd request or if already escalated
            if conversation.escalation_requests_count >= 2 or conversation.status == 'escalated':
                logger.info(f"🚨 FORCE ESCALATION: User {user.id} requested human help {conversation.escalation_requests_count} times")
                await self._escalate_to_human(update, context, message_text)
                return
        
        # Show typing indicator
        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
        
        # Use advanced AI engine for response generation
        ai_response = await self.ai_engine.generate_response(message_text, user.id)
        
        if ai_response.should_escalate:
            # AI determined this should be escalated
            await self._escalate_conversation(update, context, ai_response.escalation_reason)
            return
        
        # Send AI response and save message ID for editing
        bot_message = await update.message.reply_text(ai_response.content)
        
        # Save the message ID for potential editing
        self.conversation_manager.update_last_bot_message_id(user.id, bot_message.message_id)
        
        # Log AI response to conversation
        self.conversation_manager.add_message(
            user.id, 'bot', ai_response.content,
            confidence=ai_response.confidence,
            model_used=ai_response.model_used,
            tokens_used=ai_response.tokens_used,
            cost_estimate=ai_response.cost_estimate,
            sources=", ".join(ai_response.sources) if ai_response.sources else None
        )
        
        # Silent monitoring for quality control
        await self._silent_monitor_bot_response(
            user.id, message_text, ai_response.content, 
            ai_response.confidence, f"AI ({ai_response.model_used})"
        )
    
    async def _escalate_conversation(self, update: Update, context: ContextTypes.DEFAULT_TYPE, reason: str = None):
        """Escalate conversation to human support"""
        user = update.effective_user
        message_text = update.message.text
        
        # Update conversation status
        self.conversation_manager.escalate_conversation(user.id)
        
        # Notify user
        escalation_message = (
            "I understand your question, but I need to connect you with our support team "
            "for the best assistance. 🌹\n\n"
            "Our team will review your message and respond as soon as possible.\n\n"
            "Thank you for your patience! 💜"
        )
        
        if reason:
            logger.info(f"🚨 Escalating conversation for user {user.id}: {reason}")
        
        await update.message.reply_text(escalation_message)
        
        # Send to support group using the proper escalation function
        await self._escalate_to_human(update, context, message_text)
    
    async def _handle_force_reply_response(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle response to Force Reply message"""
        try:
            # Check if this is a reply to our Force Reply message
            if not update.message.reply_to_message:
                return
            
            replied_message_id = update.message.reply_to_message.message_id
            
            # Check if this message ID is in our pending Force Replies
            if replied_message_id not in self.pending_force_replies:
                return
            
            # Get the target user ID or edit operation
            target_info = self.pending_force_replies[replied_message_id]
            operator_response = update.message.text
            operator = update.effective_user
            
            # Check if this is an edit operation
            if isinstance(target_info, str) and target_info.startswith("edit_"):
                # This is an edit operation
                target_user_id = int(target_info.split("_")[1])
                
                # Get the conversation to find the last bot message ID
                conversation = self.conversation_manager.get_conversation(target_user_id)
                if not conversation or not conversation.last_bot_message_id:
                    await update.message.reply_text("❌ Cannot find the original message to edit.")
                    del self.pending_force_replies[replied_message_id]
                    return
                
                try:
                    # Edit the original bot message
                    await context.bot.edit_message_text(
                        chat_id=target_user_id,
                        message_id=conversation.last_bot_message_id,
                        text=f"{operator_response}\n\n--\nSending Love,\nPeruquois&The Team 💜"
                    )
                    
                    # Log the edit operation
                    self.conversation_manager.add_message(
                        target_user_id, 'operator_edit', operator_response,
                        operator_id=operator.id,
                        operator_name=operator.first_name or operator.username or "Support"
                    )
                    
                    # Confirm to operator
                    await update.message.reply_text(
                        f"✅ Message edited for user {target_user_id}!\n\n"
                        f"The original AI response has been replaced with your correction."
                    )
                    
                    logger.info(f"✏️ Message edited by {operator.username} for user {target_user_id}")
                    
                except Exception as edit_error:
                    await update.message.reply_text(
                        f"❌ Failed to edit message: {edit_error}\n\n"
                        f"The message might be too old to edit. Sending as new message instead..."
                    )
                    
                    # Fallback: send as new message
                    await context.bot.send_message(
                        chat_id=target_user_id,
                        text=f"💬 **Corrected Response:**\n\n{operator_response}\n\n--\nSending Love,\nPeruquois&The Team 💜"
                    )
                    
                    logger.warning(f"⚠️ Fallback to new message for user {target_user_id}: {edit_error}")
                
            else:
                # This is a regular reply operation
                target_user_id = target_info
                
                # Send response to the target user
                await context.bot.send_message(
                    chat_id=target_user_id,
                    text=f"💬 **Support Team Response:**\n\n{operator_response}\n\n--\nSending Love,\nPeruquois&The Team 💜"
                )
                
                # Log the operator response
                self.conversation_manager.add_message(
                    target_user_id, 'operator', operator_response,
                    operator_id=operator.id,
                    operator_name=operator.first_name or operator.username or "Support"
                )
                
                # Confirm to operator
                await update.message.reply_text(
                    f"✅ Response sent to user {target_user_id}!\n\n"
                    f"Use /resolve {target_user_id} when the issue is fully resolved."
                )
                
                logger.info(f"📤 Force Reply response sent from {operator.username} to user {target_user_id}")
            
            # Update conversation status (for both edit and reply)
            if isinstance(target_info, str) and target_info.startswith("edit_"):
                target_user_id = int(target_info.split("_")[1])
            else:
                target_user_id = target_info
                
            self.conversation_manager.update_conversation(
                target_user_id, 
                needs_response=False,
                assigned_operator=operator.id
            )
            
            # Remove from pending Force Replies
            del self.pending_force_replies[replied_message_id]
            
        except Exception as e:
            await update.message.reply_text(f"❌ Error processing Force Reply: {e}")
            logger.error(f"Error in Force Reply handler: {e}")
    
    async def _escalate_to_human(self, update: Update, context: ContextTypes.DEFAULT_TYPE, message_text: str):
        """Escalate conversation to human support"""
        user = update.effective_user
        
        # Check if SUPPORT_GROUP_ID is configured
        if not config.SUPPORT_GROUP_ID:
            logger.error("❌ SUPPORT_GROUP_ID not configured - cannot escalate")
            await update.message.reply_text(
                "I understand you need human assistance. Our team has been notified and will contact you soon. 💜"
            )
            return
        
        # Mark conversation as escalated using manager
        self.conversation_manager.escalate_conversation(user.id)
        conversation = self.conversation_manager.conversations[user.id]
        
        # Send escalation message to user
        if conversation.language == 'ru':
            escalation_msg = ("Понимаю ваш вопрос, но мне нужно подключить нашу команду поддержки "
                            "для лучшей помощи. Пожалуйста, подождите, пока я передам ваше сообщение нашей команде. 💜")
        else:
            escalation_msg = config.ESCALATION_MESSAGE
        
        await update.message.reply_text(escalation_msg)
        
        # Log escalation message
        self.conversation_manager.add_message(
            user.id, 'escalation', escalation_msg
        )
        
        # Get conversation summary for support team
        summary = self.conversation_manager.get_conversation_summary(user.id)
        
        # Smart username display
        if user.username:
            user_display = f"@{user.username}"
        else:
            user_display = f"User {user.id}"
        
        # Forward to support group
        support_message = (
            f"🚨 ESCALATED CONVERSATION 🚨\n\n"
            f"{summary}\n\n"
            f"💬 Latest Message:\n{message_text}\n\n"
            f"Reply with: /reply {user.id} your_response_here"
        )
        
        # Create action buttons for operators
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("✋ Take Case", callback_data=f"take_{user.id}")],
            [InlineKeyboardButton("📝 Reply", callback_data=f"reply_{user.id}")],
            [InlineKeyboardButton("✅ Mark Resolved", callback_data=f"resolve_{user.id}")]
        ])
        
        # Send to support group with error handling
        try:
            logger.info(f"📤 Sending escalation to support group: {config.SUPPORT_GROUP_ID}")
            
            await context.bot.send_message(
                chat_id=config.SUPPORT_GROUP_ID,
                text=support_message,
                reply_markup=keyboard
            )
            
            logger.info(f"✅ Successfully escalated conversation from {user_display} to support team")
            
        except Exception as e:
            logger.error(f"❌ Failed to send escalation to support group {config.SUPPORT_GROUP_ID}: {e}")
            
            # Try to notify user about the issue
            try:
                await update.message.reply_text(
                    "I've noted your request for human assistance. Our team will be notified and will get back to you soon. 💜"
                )
            except Exception as notify_error:
                logger.error(f"❌ Failed to notify user about escalation issue: {notify_error}")
            
            # Log the escalation attempt for manual follow-up
            logger.error(f"🚨 MANUAL ESCALATION NEEDED: User {user_display} ({user.id}) - Message: {message_text[:100]}...")
            
            return  # Exit early if escalation failed
        
        logger.info(f"🚨 Escalated conversation from {user_display} to support team")
    
    async def _handle_force_reply_response(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle response to force reply message"""
        try:
            # Get the user ID to reply to
            replied_message_id = update.message.reply_to_message.message_id
            target = self.pending_force_replies[replied_message_id]
            
            # Get the response text
            response_text = update.message.text
            
            # Check if this is an edit operation
            if str(target).startswith("edit_"):
                user_id_to_edit = int(target.split("_")[1])
                
                logger.info(f"✏️ Edit operation from {update.effective_user.first_name} for user {user_id_to_edit}")
                
                # Send corrected response to user
                try:
                    await context.bot.send_message(
                        chat_id=user_id_to_edit, 
                        text=response_text
                    )
                    
                    # Log the corrected response
                    self.conversation_manager.add_message(
                        user_id_to_edit, 'operator', response_text,
                        operator_id=update.effective_user.id,
                        operator_name=update.effective_user.first_name,
                        note="Corrected bot response"
                    )
                    
                    # Confirm to support group
                    await update.message.reply_text(
                        f"✅ Corrected response sent to user {user_id_to_edit}\n"
                        f"👤 Operator: {update.effective_user.first_name}\n"
                        f"💬 Corrected message: {response_text[:100]}..."
                    )
                    
                    logger.info(f"✏️ Corrected response sent to user {user_id_to_edit}")
                    
                except Exception as send_error:
                    await update.message.reply_text(
                        f"❌ Failed to send corrected response to user {user_id_to_edit}\n"
                        f"Error: {send_error}"
                    )
                    
                # Clean up the pending force reply
                del self.pending_force_replies[replied_message_id]
                return
            
            # Regular reply operation
            user_id_to_reply = int(target)
            
            logger.info(f"📨 Force Reply response from {update.effective_user.first_name} to user {user_id_to_reply}")
            
            # Get or create conversation using manager
            conversation = self.conversation_manager.get_or_create_conversation(
                user_id=user_id_to_reply,
                username="unknown",
                first_name="unknown",
                language="en"
            )
            
            # Update conversation with operator info
            self.conversation_manager.update_conversation(
                user_id_to_reply,
                assigned_operator=update.effective_user.id,
                status='active'
            )
            
            # Send response to user
            try:
                await context.bot.send_message(chat_id=user_id_to_reply, text=response_text)
                logger.info(f"📤 Force Reply message sent to user {user_id_to_reply}")
                
                # Log operator response to conversation
                self.conversation_manager.add_message(
                    user_id_to_reply, 'operator', response_text,
                    operator_id=update.effective_user.id,
                    operator_name=update.effective_user.first_name
                )
                
                # Confirm to support group
                await update.message.reply_text(
                    f"✅ Force Reply sent to user {user_id_to_reply}\n"
                    f"👤 Operator: {update.effective_user.first_name}\n"
                    f"💬 Message: {response_text[:100]}..."
                )
                
                # Clean up the pending force reply
                del self.pending_force_replies[replied_message_id]
                
                logger.info(f"📤 Force Reply response sent to user {user_id_to_reply}")
                
            except Exception as send_error:
                await update.message.reply_text(
                    f"❌ Failed to send Force Reply to user {user_id_to_reply}\n"
                    f"Error: {send_error}\n"
                    f"User may have blocked the bot or deleted their account."
                )
                logger.error(f"Failed to send Force Reply to user {user_id_to_reply}: {send_error}")
                
                # Clean up the pending force reply even on error
                del self.pending_force_replies[replied_message_id]
            
        except Exception as e:
            await update.message.reply_text(f"❌ Error processing Force Reply: {e}")
            logger.error(f"Error in Force Reply handler: {e}")
    
    async def daily_reminder_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /daily_reminder command - send reminder about open conversations"""
        if update.effective_chat.id != int(config.SUPPORT_GROUP_ID):
            return
        
        await self._send_daily_reminder(context)
    
    async def _send_daily_reminder(self, context: ContextTypes.DEFAULT_TYPE):
        """Send daily reminder about open conversations to support group"""
        try:
            open_conversations = self.conversation_manager.get_open_conversations()
            
            if not open_conversations:
                await context.bot.send_message(
                    chat_id=config.SUPPORT_GROUP_ID,
                    text="🎉 **DAILY REMINDER**\n\n✅ No open conversations requiring response!\n\nGreat job team! 💜"
                )
                return
            
            # Build reminder message
            reminder_text = f"🔔 **DAILY REMINDER - {len(open_conversations)} Open Conversations**\n\n"
            
            for i, conv in enumerate(open_conversations[:10], 1):  # Show max 10
                updated = datetime.fromisoformat(conv.updated_at)
                time_ago = datetime.now() - updated
                
                if time_ago.days > 0:
                    time_str = f"{time_ago.days}d ago"
                elif time_ago.seconds > 3600:
                    time_str = f"{time_ago.seconds//3600}h ago"
                else:
                    time_str = f"{time_ago.seconds//60}m ago"
                
                # Smart username/ID display
                if conv.username and conv.username != "unknown":
                    user_display = f"@{conv.username}"
                else:
                    user_display = f"User {conv.user_id}"
                
                # Urgency indicator
                if time_ago.days >= 2:
                    urgency = "🚨 URGENT"
                elif time_ago.days >= 1:
                    urgency = "⚠️ OLD"
                elif time_ago.seconds >= 3600:
                    urgency = "⏰ WAITING"
                else:
                    urgency = "🆕 NEW"
                
                reminder_text += (
                    f"{i}. {urgency} {user_display} | {time_str}\n"
                    f"   Status: {conv.status.upper()}\n"
                    f"   Last: {conv.last_user_message[:40]}...\n"
                    f"   Quick reply: /r {conv.user_id} your_response\n\n"
                )
            
            if len(open_conversations) > 10:
                reminder_text += f"... and {len(open_conversations) - 10} more conversations\n\n"
            
            reminder_text += (
                "💡 **Quick Actions:**\n"
                "• `/open` - See all open conversations\n"
                "• `/r USER_ID message` - Quick reply\n"
                "• Use Force Reply button for native responses\n\n"
                "🎯 **Goal:** Respond to all conversations within 24 hours!"
            )
            
            await context.bot.send_message(
                chat_id=config.SUPPORT_GROUP_ID,
                text=reminder_text
            )
            
            logger.info(f"📅 Daily reminder sent: {len(open_conversations)} open conversations")
            
        except Exception as e:
            logger.error(f"❌ Error sending daily reminder: {e}")
            await context.bot.send_message(
                chat_id=config.SUPPORT_GROUP_ID,
                text=f"❌ Error sending daily reminder: {e}"
            )
    
    async def r_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /r command (short version of /reply)"""
        # Just call the reply_command with the same arguments
        await self.reply_command(update, context)
    
    async def reply_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /reply command from operators - ENHANCED VERSION"""
        if update.effective_chat.id != int(config.SUPPORT_GROUP_ID):
            return
        
        logger.info(f"📨 Reply command received from {update.effective_user.first_name}: {context.args}")
        
        if not context.args or len(context.args) < 2:
            await update.message.reply_text(
                "❌ Usage: `/reply user_id your_response_here`\n"
                "Example: `/reply 123456789 Hello! I can help you with that.`"
            )
            return
        
        try:
            user_id_str = context.args[0]
            logger.info(f"🔍 Parsing user ID: '{user_id_str}'")
            
            user_id = int(user_id_str)
            response_text = " ".join(context.args[1:])
            
            logger.info(f"✅ Parsed user ID: {user_id}, response: {response_text[:50]}...")
            
            # Get or create conversation using manager (this fixes the "not found" issue)
            conversation = self.conversation_manager.get_or_create_conversation(
                user_id=user_id,
                username="unknown",
                first_name="unknown",
                language="en"
            )
            
            logger.info(f"📝 Conversation found/created for user {user_id}")
            
            # Update conversation with operator info
            self.conversation_manager.update_conversation(
                user_id,
                assigned_operator=update.effective_user.id,
                status='active'
            )
            
            # Send response to user
            try:
                await context.bot.send_message(chat_id=user_id, text=response_text)
                logger.info(f"📤 Message sent to user {user_id}")
                
                # Log operator response to conversation
                self.conversation_manager.add_message(
                    user_id, 'operator', response_text,
                    operator_id=update.effective_user.id,
                    operator_name=update.effective_user.first_name
                )
                
                # Confirm to support group
                await update.message.reply_text(
                    f"✅ Response sent to user {user_id}\n"
                    f"👤 Operator: {update.effective_user.first_name}\n"
                    f"💬 Message: {response_text[:100]}..."
                )
                
                logger.info(f"📤 Operator response sent to user {user_id}")
                
            except Exception as send_error:
                await update.message.reply_text(
                    f"❌ Failed to send message to user {user_id}\n"
                    f"Error: {send_error}\n"
                    f"User may have blocked the bot or deleted their account."
                )
                logger.error(f"Failed to send message to user {user_id}: {send_error}")
            
        except ValueError:
            await update.message.reply_text("❌ Invalid user ID. Please use a numeric user ID.")
        except Exception as e:
            await update.message.reply_text(f"❌ Error sending reply: {e}")
            logger.error(f"Error in reply command: {e}")
    
    async def take_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /take command from operators"""
        if update.effective_chat.id != int(config.SUPPORT_GROUP_ID):
            return
        
        if not context.args:
            await update.message.reply_text("❌ Usage: `/take user_id`")
            return
        
        try:
            user_id = int(context.args[0])
            
            if user_id not in self.conversation_manager.conversations:
                await update.message.reply_text(f"❌ No conversation found for user {user_id}")
                return
            
            # Update conversation using manager
            self.conversation_manager.update_conversation(
                user_id,
                assigned_operator=update.effective_user.id,
                status='active'
            )
            
            conversation = self.conversation_manager.conversations[user_id]
            
            await update.message.reply_text(
                f"✅ Case taken by {update.effective_user.first_name}\n"
                f"👤 User: {conversation.username} ({conversation.first_name})\n"
                f"🆔 User ID: {user_id}"
            )
            
            logger.info(f"👋 Case {user_id} taken by operator {update.effective_user.id}")
            
        except ValueError:
            await update.message.reply_text("❌ Invalid user ID")
        except Exception as e:
            await update.message.reply_text(f"❌ Error taking case: {e}")
    
    async def stats_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /stats command - show conversation statistics with optional date filtering"""
        if update.effective_chat.id != int(config.SUPPORT_GROUP_ID):
            return
        
        # Parse date filter argument
        date_filter = None
        if context.args:
            filter_arg = context.args[0].lower()
            if filter_arg in ['today', 'week', 'month']:
                date_filter = filter_arg
            else:
                await update.message.reply_text(
                    "❌ Invalid filter. Use: /stats [today|week|month]\n"
                    "Examples:\n"
                    "• /stats - all time statistics\n"
                    "• /stats today - today's statistics\n"
                    "• /stats week - this week's statistics\n"
                    "• /stats month - this month's statistics"
                )
                return
        
        # Get conversation statistics with date filter
        conv_stats = self.conversation_manager.get_stats(date_filter)
        kb_stats = self.knowledge_base.get_stats()
        
        # Format period description
        if date_filter == 'today':
            period = "Today"
        elif date_filter == 'week':
            period = "This Week"
        elif date_filter == 'month':
            period = "This Month"
        else:
            period = "All Time"
        
        # Use plain text formatting to avoid Markdown errors
        stats_message = (
            f"📊 Peruquois Support Bot Statistics ({period})\n\n"
            f"Conversations:\n"
            f"• Total: {conv_stats['total']}\n"
            f"• Active: {conv_stats['active']}\n"
            f"• Escalated: {conv_stats['escalated']}\n"
            f"• Resolved: {conv_stats['resolved']}\n"
            f"• Need Response: {conv_stats['needs_response']}\n\n"
            f"Knowledge Base:\n"
            f"• Templates: {kb_stats['total_templates']}\n"
            f"• FAQ: {kb_stats['total_faq']}\n"
            f"• Q&A: {kb_stats['total_qa']}\n"
            f"• Total entries: {kb_stats['total_entries']}\n\n"
            f"Categories: {', '.join(kb_stats['categories'][:5])}...\n\n"
            f"⏰ Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        )
        
        await update.message.reply_text(stats_message)
    
    async def open_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /open command - show open conversations"""
        if update.effective_chat.id != int(config.SUPPORT_GROUP_ID):
            return
        
        open_conversations = self.conversation_manager.get_open_conversations()
        
        if not open_conversations:
            await update.message.reply_text("✅ No open conversations requiring response!")
            return
        
        message = f"📋 Open Conversations ({len(open_conversations)}):\n\n"
        
        for i, conv in enumerate(open_conversations[:10], 1):  # Show max 10
            updated = datetime.fromisoformat(conv.updated_at)
            time_ago = datetime.now() - updated
            
            if time_ago.days > 0:
                time_str = f"{time_ago.days}d ago"
            elif time_ago.seconds > 3600:
                time_str = f"{time_ago.seconds//3600}h ago"
            else:
                time_str = f"{time_ago.seconds//60}m ago"
            
            # Smart username/ID display
            if conv.username and conv.username != "unknown":
                user_display = f"@{conv.username}"
            else:
                user_display = f"User {conv.user_id}"
            
            message += (
                f"{i}. {user_display} ({conv.first_name})\n"
                f"   Status: {conv.status.upper()} | {time_str}\n"
                f"   Last: {conv.last_user_message[:50]}...\n"
                f"   /reply {conv.user_id} your_response\n\n"
            )
        
        if len(open_conversations) > 10:
            message += f"... and {len(open_conversations) - 10} more conversations"
        
        await update.message.reply_text(message)
    
    async def resolve_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /resolve command - mark conversation as resolved"""
        if update.effective_chat.id != int(config.SUPPORT_GROUP_ID):
            return
        
        if not context.args:
            await update.message.reply_text("❌ Usage: `/resolve user_id`")
            return
        
        try:
            user_id = int(context.args[0])
            
            # Mark as resolved
            self.conversation_manager.mark_resolved(user_id, update.effective_user.id)
            
            await update.message.reply_text(
                f"✅ Conversation with user {user_id} marked as resolved\n"
                f"👤 Resolved by: {update.effective_user.first_name}"
            )
            
            logger.info(f"✅ Conversation {user_id} resolved by {update.effective_user.first_name}")
            
        except ValueError:
            await update.message.reply_text("❌ Invalid user ID. Please use a numeric user ID.")
        except Exception as e:
            await update.message.reply_text(f"❌ Error resolving conversation: {e}")
            logger.error(f"Error in resolve command: {e}")
    
    async def button_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle button callbacks - IMPROVED VERSION with smart Reply button management"""
        try:
            query = update.callback_query
            await query.answer()
            
            data = query.data
            user_id = update.effective_user.id
            
            if data == "helpful":
                # User found the response helpful
                self.conversation_manager.mark_resolved(user_id, operator_id=None)
                
                await query.edit_message_text(
                    text=query.message.text + "\n\n✅ Glad I could help! 💜",
                    parse_mode=ParseMode.MARKDOWN
                )
                
                # Log to support group
                await self._log_to_support_group(
                    f"✅ User @{update.effective_user.username} marked response as helpful"
                )
                
            elif data == "escalate":
                # User needs more help
                await query.edit_message_text(
                    text=query.message.text + "\n\n🔄 Connecting you with our support team...",
                    parse_mode=ParseMode.MARKDOWN
                )
                
                # Escalate to human
                await self._escalate_to_human(update, context, "User requested human assistance")
                
            elif data.startswith("take_"):
                # Operator taking a case - IMPROVED: keep Mark Resolved button
                user_id_to_take = int(data.split("_")[1])
                self.conversation_manager.update_conversation(
                    user_id_to_take,
                    assigned_operator=update.effective_user.id,
                    status='active'
                )
                
                # SMART BUTTON MANAGEMENT: Keep Mark Resolved button after taking case
                new_keyboard = InlineKeyboardMarkup([
                    [InlineKeyboardButton("✅ Mark Resolved", callback_data=f"resolve_{user_id_to_take}")]
                ])
                
                await query.edit_message_text(
                    text=query.message.text + f"\n\n✋ Taken by: {update.effective_user.first_name}",
                    reply_markup=new_keyboard
                )
                
            elif data.startswith("reply_"):
                # FORCE REPLY: Operator wants to reply - use native Telegram reply mechanism
                user_id_to_reply = int(data.split("_")[1])
                
                # Check if conversation needs response
                conv = self.conversation_manager.conversations.get(user_id_to_reply)
                if not conv:
                    await query.edit_message_text(
                        text=query.message.text + f"\n\n❌ Conversation not found for user {user_id_to_reply}"
                    )
                    return
                
                if not conv.needs_response:
                    await query.edit_message_text(
                        text=query.message.text + f"\n\n⚠️ This conversation doesn't need a response (already answered)"
                    )
                    return
                
                # Get user display
                if conv.username and conv.username != "unknown":
                    user_display = f"@{conv.username}"
                else:
                    user_display = f"User {user_id_to_reply}"
                
                # FORCE REPLY: Send message that forces operator to reply
                force_reply_message = await context.bot.send_message(
                    chat_id=config.SUPPORT_GROUP_ID,
                    text=f"📝 Reply to this message to send response to {user_display}:",
                    reply_markup=ForceReply(selective=True)
                )
                
                # Track this force reply
                self.pending_force_replies[force_reply_message.message_id] = user_id_to_reply
                
                # SMART BUTTON MANAGEMENT: Create new keyboard WITHOUT Reply button but keep others
                new_keyboard = InlineKeyboardMarkup([
                    [InlineKeyboardButton("✋ Take Case", callback_data=f"take_{user_id_to_reply}")],
                    [InlineKeyboardButton("✅ Mark Resolved", callback_data=f"resolve_{user_id_to_reply}")]
                ])
                
                # Update original message to remove Reply button
                await query.edit_message_text(
                    text=query.message.text + f"\n\n📝 Force Reply sent for {user_display}",
                    reply_markup=new_keyboard
                )
                
            elif data.startswith("resolve_"):
                # Operator resolving a case
                user_id_to_resolve = int(data.split("_")[1])
                self.conversation_manager.mark_resolved(user_id_to_resolve, update.effective_user.id)
                
                await query.edit_message_text(
                    text=query.message.text + f"\n\n✅ Resolved by: {update.effective_user.first_name}"
                )
                
            elif data.startswith("edit_bot_"):
                # Operator wants to edit bot response
                user_id_to_edit = int(data.split("_")[2])
                
                # Send force reply for editing
                force_reply_message = await context.bot.send_message(
                    chat_id=config.SUPPORT_GROUP_ID,
                    text=f"✏️ Reply to this message with the corrected response for user {user_id_to_edit}:",
                    reply_markup=ForceReply(selective=True)
                )
                
                # Track this as an edit operation
                self.pending_force_replies[force_reply_message.message_id] = f"edit_{user_id_to_edit}"
                
                # SMART BUTTON MANAGEMENT: Keep all buttons but add status
                original_keyboard = query.message.reply_markup
                
                await query.edit_message_text(
                    text=query.message.text + f"\n\n✏️ Edit requested by: {update.effective_user.first_name}",
                    reply_markup=original_keyboard  # Keep original buttons
                )
                
            elif data.startswith("delete_bot_"):
                # Operator wants to delete bot response
                user_id_to_delete = int(data.split("_")[2])
                
                try:
                    # Send deletion message to user
                    await context.bot.send_message(
                        chat_id=user_id_to_delete,
                        text="I apologize, but my previous response was not accurate. Let me connect you with our support team for better assistance. 💜"
                    )
                    
                    # Escalate to human support
                    conv = self.conversation_manager.conversations.get(user_id_to_delete)
                    if conv:
                        self.conversation_manager.escalate_conversation(user_id_to_delete)
                    
                    # SMART BUTTON MANAGEMENT: Keep all buttons but add status
                    original_keyboard = query.message.reply_markup
                    
                    await query.edit_message_text(
                        text=query.message.text + f"\n\n🗑️ Response deleted and escalated by: {update.effective_user.first_name}",
                        reply_markup=original_keyboard  # Keep original buttons
                    )
                    
                    logger.info(f"🗑️ Bot response deleted for user {user_id_to_delete} by {update.effective_user.first_name}")
                    
                except Exception as delete_error:
                    # SMART BUTTON MANAGEMENT: Keep all buttons even on error
                    original_keyboard = query.message.reply_markup
                    
                    await query.edit_message_text(
                        text=query.message.text + f"\n\n❌ Failed to delete response: {delete_error}",
                        reply_markup=original_keyboard  # Keep original buttons
                    )
                    
            elif data.startswith("escalate_manual_"):
                # Manual escalation from monitoring
                user_id_to_escalate = int(data.split("_")[2])
                
                try:
                    # Escalate conversation
                    self.conversation_manager.escalate_conversation(user_id_to_escalate)
                    
                    # Notify user
                    await context.bot.send_message(
                        chat_id=user_id_to_escalate,
                        text="Our team is reviewing your conversation and will provide additional assistance shortly. 💜"
                    )
                    
                    # SMART BUTTON MANAGEMENT: Keep all buttons but add status
                    original_keyboard = query.message.reply_markup
                    
                    await query.edit_message_text(
                        text=query.message.text + f"\n\n🚨 Manually escalated by: {update.effective_user.first_name}",
                        reply_markup=original_keyboard  # Keep original buttons
                    )
                    
                    logger.info(f"🚨 Manual escalation for user {user_id_to_escalate} by {update.effective_user.first_name}")
                    
                except Exception as escalate_error:
                    # SMART BUTTON MANAGEMENT: Keep all buttons even on error
                    original_keyboard = query.message.reply_markup
                    
                    await query.edit_message_text(
                        text=query.message.text + f"\n\n❌ Failed to escalate: {escalate_error}",
                        reply_markup=original_keyboard  # Keep original buttons
                    )
                
        except Exception as e:
            logger.error(f"❌ Error in button callback: {e}")
            
            # Get user's language for error message
            user_language = 'en'  # default
            if update.effective_user:
                user_id = update.effective_user.id
                if user_id in self.conversation_manager.conversations:
                    user_language = self.conversation_manager.conversations[user_id].language
            
            # Send user-friendly error message in user's language
            if user_language == 'ru':
                error_msg = "❌ Что-то пошло не так. Попробуйте еще раз или обратитесь в поддержку напрямую."
            else:
                error_msg = "❌ Something went wrong. Please try again or contact support directly."
            
            try:
                await query.edit_message_text(
                    text=query.message.text + f"\n\n{error_msg}"
                )
            except:
                # If editing fails, send a new message
                await update.effective_chat.send_message(error_msg)
    
    def _detect_language(self, text: str) -> str:
        """Detect language of text"""
        try:
            detected = detect(text)
            return detected if detected in config.SUPPORTED_LANGUAGES else config.DEFAULT_LANGUAGE
        except:
            return config.DEFAULT_LANGUAGE
    
    def _check_rate_limit(self, user_id: int) -> bool:
        """Check if user is within rate limits"""
        now = datetime.now()
        
        if user_id not in self.rate_limits:
            self.rate_limits[user_id] = []
        
        # Clean old timestamps
        self.rate_limits[user_id] = [
            timestamp for timestamp in self.rate_limits[user_id]
            if now - timestamp < timedelta(hours=1)
        ]
        
        # Check limits
        recent_messages = [
            timestamp for timestamp in self.rate_limits[user_id]
            if now - timestamp < timedelta(minutes=1)
        ]
        
        if len(recent_messages) >= config.MAX_MESSAGES_PER_MINUTE:
            return False
        
        if len(self.rate_limits[user_id]) >= config.MAX_MESSAGES_PER_HOUR:
            return False
        
        # Add current timestamp
        self.rate_limits[user_id].append(now)
        return True
    
    async def _log_to_support_group(self, message: str):
        """Log message to support group"""
        try:
            await self.application.bot.send_message(
                chat_id=config.SUPPORT_GROUP_ID,
                text=f"📝 {message}",
                parse_mode=ParseMode.MARKDOWN
            )
        except Exception as e:
            logger.error(f"Failed to log to support group: {e}")
    
    async def _silent_monitor_bot_response(self, user_id: int, user_message: str, bot_response: str, confidence: float, response_type: str):
        """Send silent monitoring notification to support group for all bot responses"""
        try:
            user_info = self.conversation_manager.conversations.get(user_id)
            if not user_info:
                return
            
            # Create monitoring message
            monitor_message = (
                f"🤖 **BOT HANDLED** - Silent Monitor\n\n"
                f"👤 **User:** @{user_info.username or 'unknown'} ({user_info.first_name})\n"
                f"🆔 **User ID:** `{user_id}`\n"
                f"🌐 **Language:** {user_info.language}\n"
                f"📊 **Confidence:** {confidence:.1%}\n"
                f"🎯 **Type:** {response_type}\n"
                f"⏰ **Time:** {datetime.now().strftime('%H:%M:%S')}\n\n"
                f"❓ **User Question:**\n{user_message[:200]}{'...' if len(user_message) > 200 else ''}\n\n"
                f"🤖 **Bot Response:**\n{bot_response[:300]}{'...' if len(bot_response) > 300 else ''}\n\n"
                f"💡 *This is for quality monitoring. Use buttons below to edit/delete if needed.*"
            )
            
            # Add Edit/Delete buttons for operators
            keyboard = InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("✏️ Edit Response", callback_data=f"edit_bot_{user_id}"),
                    InlineKeyboardButton("🗑️ Delete Response", callback_data=f"delete_bot_{user_id}")
                ],
                [InlineKeyboardButton("🚨 Escalate to Human", callback_data=f"escalate_manual_{user_id}")]
            ])
            
            # Send silent notification with edit buttons
            await self.application.bot.send_message(
                chat_id=config.SUPPORT_GROUP_ID,
                text=monitor_message,
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=keyboard,
                disable_notification=True  # Silent notification
            )
            
            logger.info(f"📊 Silent monitor sent for user {user_id} (confidence: {confidence:.1%})")
            
        except Exception as e:
            logger.error(f"Failed to send silent monitor: {e}")
    
    def _detect_escalation_request(self, message_text: str) -> bool:
        """Detect if user is requesting to speak with human support"""
        message_lower = message_text.lower()
        
        # Direct escalation phrases
        escalation_phrases = [
            "speak to human", "talk to human", "human support", "real person",
            "connect me with", "transfer me to", "speak to agent", "talk to agent",
            "customer service", "support team", "representative", "operator",
            "speak to manager", "talk to manager", "escalate", "human help",
            "real support", "actual person", "live chat", "live support",
            "connect with team", "transfer to team", "speak with someone",
            "talk with someone", "need human", "want human", "human assistance"
        ]
        
        # Check for direct phrases
        for phrase in escalation_phrases:
            if phrase in message_lower:
                return True
        
        # Pattern-based detection
        escalation_patterns = [
            r"can i speak to.*",
            r"i want to talk to.*",
            r"connect me with.*",
            r"transfer me to.*",
            r"i need to speak.*",
            r"put me through to.*",
            r"get me.*human",
            r"talk.*real person",
            r"speak.*actual person"
        ]
        
        import re
        for pattern in escalation_patterns:
            if re.search(pattern, message_lower):
                return True
        
        return False
    
    async def error_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle errors"""
        logger.error(f"❌ Error occurred: {context.error}")
        
        if update and update.effective_message:
            # Try to get user's language from conversation
            user_language = 'en'  # default
            if update.effective_user:
                user_id = update.effective_user.id
                if user_id in self.conversation_manager.conversations:
                    user_language = self.conversation_manager.conversations[user_id].language
            
            # Send error message in user's language
            if user_language == 'ru':
                error_msg = "Извините, что-то пошло не так. Попробуйте еще раз или обратитесь в нашу поддержку. 💜"
            else:
                error_msg = "Sorry, something went wrong. Please try again or contact our support team. 💜"
            
            await update.effective_message.reply_text(error_msg)
    
    def run(self):
        """Run the bot"""
        logger.info("🚀 Starting Peruquois Support Bot...")
        
        # Validate configuration
        if not config.validate():
            logger.error("❌ Configuration validation failed")
            return
        
        # Create application
        self.application = Application.builder().token(config.BOT_TOKEN).build()
        
        # Add handlers
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("reply", self.reply_command))
        self.application.add_handler(CommandHandler("r", self.r_command))  # Short version of reply
        self.application.add_handler(CommandHandler("take", self.take_command))
        self.application.add_handler(CommandHandler("resolve", self.resolve_command))
        self.application.add_handler(CommandHandler("stats", self.stats_command))
        self.application.add_handler(CommandHandler("open", self.open_command))
        self.application.add_handler(CommandHandler("daily_reminder", self.daily_reminder_command))
        self.application.add_handler(CallbackQueryHandler(self.button_callback))
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
        
        # Add error handler
        self.application.add_error_handler(self.error_handler)
        
        logger.info("✅ Bot handlers configured")
        logger.info(f"📊 Knowledge base loaded: {self.knowledge_base.get_stats()['total_entries']} entries")
        logger.info("🎯 Bot is ready to serve customers!")
        
        # Run the bot
        self.application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    bot = PeruquoisSupportBot()
    bot.run()

