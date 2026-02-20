#!/usr/bin/env python3
"""
Configuration settings for Peruquois Support Bot
"""

import os
from typing import List, Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class BotConfig:
    """Bot configuration settings"""
    
    # Telegram Bot Settings
    BOT_TOKEN: str = os.getenv('TELEGRAM_BOT_TOKEN', '')
    SUPPORT_GROUP_ID: str = os.getenv('SUPPORT_GROUP_ID', '')
    ADMIN_USER_IDS: List[int] = [
        int(uid) for uid in os.getenv('ADMIN_USER_IDS', '').split(',') if uid.strip()
    ]
    
    # OpenAI Settings
    OPENAI_API_KEY: str = os.getenv('OPENAI_API_KEY', '')
    OPENAI_MODEL: str = os.getenv('OPENAI_MODEL', 'gpt-4')
    MAX_TOKENS: int = int(os.getenv('MAX_TOKENS', '1000'))
    
    # Advanced AI Configuration
    AI_MONTHLY_BUDGET: float = float(os.getenv('AI_MONTHLY_BUDGET', '500.0'))  # $500/month
    AI_CONFIDENCE_THRESHOLD: float = float(os.getenv('AI_CONFIDENCE_THRESHOLD', '0.7'))
    AI_MAX_TOKENS: int = int(os.getenv('AI_MAX_TOKENS', '500'))
    AI_TEMPERATURE: float = float(os.getenv('AI_TEMPERATURE', '0.7'))
    
    # Model Selection
    GPT4_COMPLEXITY_THRESHOLD: int = int(os.getenv('GPT4_COMPLEXITY_THRESHOLD', '2'))
    GPT4_BUDGET_THRESHOLD: float = float(os.getenv('GPT4_BUDGET_THRESHOLD', '0.9'))
    
    # RAG Configuration
    RAG_KB_RESULTS: int = int(os.getenv('RAG_KB_RESULTS', '3'))
    RAG_HISTORY_RESULTS: int = int(os.getenv('RAG_HISTORY_RESULTS', '2'))
    RAG_MIN_CONFIDENCE: float = float(os.getenv('RAG_MIN_CONFIDENCE', '0.3'))
    
    # Context Configuration
    CONTEXT_MAX_MESSAGES: int = int(os.getenv('CONTEXT_MAX_MESSAGES', '10'))
    CONTEXT_SUMMARY_LENGTH: int = int(os.getenv('CONTEXT_SUMMARY_LENGTH', '200'))
    
    # Brand Style
    BRAND_TONE: str = os.getenv('BRAND_TONE', 'friendly and professional')
    BRAND_PERSONALITY: str = os.getenv('BRAND_PERSONALITY', 'helpful, knowledgeable, and empathetic')
    BRAND_VALUES: str = os.getenv('BRAND_VALUES', 'customer-first, solution-oriented, supportive')
    
    # Knowledge Base Settings
    KNOWLEDGE_BASE_PATH: str = os.getenv('KNOWLEDGE_BASE_PATH', '/home/ubuntu/unified_english_knowledge_base.json')
    
    # Response Settings
    CONFIDENCE_THRESHOLD: float = float(os.getenv('CONFIDENCE_THRESHOLD', '0.7'))
    AUTO_ESCALATE_THRESHOLD: float = float(os.getenv('AUTO_ESCALATE_THRESHOLD', '0.5'))
    MAX_RESPONSE_LENGTH: int = int(os.getenv('MAX_RESPONSE_LENGTH', '4000'))
    
    # Language Settings
    DEFAULT_LANGUAGE: str = os.getenv('DEFAULT_LANGUAGE', 'en')
    SUPPORTED_LANGUAGES: List[str] = ['en', 'ru', 'es', 'fr', 'de']
    
    # Logging Settings
    LOG_LEVEL: str = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE: str = os.getenv('LOG_FILE', 'logs/bot.log')
    
    # Rate Limiting
    MAX_MESSAGES_PER_MINUTE: int = int(os.getenv('MAX_MESSAGES_PER_MINUTE', '10'))
    MAX_MESSAGES_PER_HOUR: int = int(os.getenv('MAX_MESSAGES_PER_HOUR', '50'))
    
    # Support Team Settings
    SUPPORT_TEAM_NAME: str = os.getenv('SUPPORT_TEAM_NAME', 'Peruquois Support Team')
    ESCALATION_MESSAGE: str = os.getenv('ESCALATION_MESSAGE', 
        'I understand your question, but I need to connect you with our support team for the best assistance. Please wait while I forward your message to our team. 💜')
    
    # Business Hours (UTC)
    BUSINESS_HOURS_START: int = int(os.getenv('BUSINESS_HOURS_START', '8'))  # 8 AM UTC
    BUSINESS_HOURS_END: int = int(os.getenv('BUSINESS_HOURS_END', '20'))    # 8 PM UTC
    
    @classmethod
    def validate(cls) -> bool:
        """Validate required configuration"""
        required_fields = [
            'BOT_TOKEN',
            'OPENAI_API_KEY',
            'SUPPORT_GROUP_ID'
        ]
        
        missing_fields = []
        for field in required_fields:
            if not getattr(cls, field):
                missing_fields.append(field)
        
        if missing_fields:
            print(f"❌ Missing required configuration: {', '.join(missing_fields)}")
            return False
        
        print("✅ Configuration validated successfully")
        return True

# Create global config instance
config = BotConfig()

# Environment template for .env file
ENV_TEMPLATE = """
# Telegram Bot Configuration
TELEGRAM_BOT_TOKEN=your_bot_token_here
SUPPORT_GROUP_ID=your_support_group_id_here
ADMIN_USER_IDS=123456789,987654321

# OpenAI Configuration
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4
MAX_TOKENS=1000

# Knowledge Base
KNOWLEDGE_BASE_PATH=/home/ubuntu/unified_english_knowledge_base.json

# Response Settings
CONFIDENCE_THRESHOLD=0.7
AUTO_ESCALATE_THRESHOLD=0.5
MAX_RESPONSE_LENGTH=4000

# Language Settings
DEFAULT_LANGUAGE=en

# Logging
LOG_LEVEL=INFO
LOG_FILE=logs/bot.log

# Rate Limiting
MAX_MESSAGES_PER_MINUTE=10
MAX_MESSAGES_PER_HOUR=50

# Support Team
SUPPORT_TEAM_NAME=Peruquois Support Team
ESCALATION_MESSAGE=I understand your question, but I need to connect you with our support team for the best assistance. Please wait while I forward your message to our team. 💜

# Business Hours (UTC)
BUSINESS_HOURS_START=8
BUSINESS_HOURS_END=20
"""

