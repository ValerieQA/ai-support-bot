"""
Advanced AI Engine for Peruquois Support Bot
Provides RAG, context management, style control, and smart model selection

Features:
- RAG (Retrieval Augmented Generation) with knowledge base + conversation history
- Context management with conversation memory
- Style control with brand-specific prompts
- Smart model selection (GPT-4 vs GPT-3.5) based on complexity and budget
- Budget monitoring and cost optimization
- Automatic escalation for non-support topics
"""

import logging
import re
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass

from openai import OpenAI
# import tiktoken  # Временно отключено - проблемы с установкой на Render

logger = logging.getLogger(__name__)

@dataclass
class AIResponse:
    """AI response with metadata"""
    content: str
    model_used: str
    tokens_used: int
    cost_estimate: float
    confidence: float
    sources: List[str]
    should_escalate: bool
    escalation_reason: Optional[str] = None

@dataclass
class ConversationContext:
    """Conversation context for AI"""
    user_id: int
    recent_messages: List[Dict]
    user_profile: Dict
    conversation_summary: str
    topics_discussed: List[str]

class AdvancedAIEngine:
    """Advanced AI engine with RAG, context, and style control"""
    
    def __init__(self, openai_client: OpenAI, knowledge_base, conversation_manager, config=None):
        self.openai_client = openai_client
        self.knowledge_base = knowledge_base
        self.conversation_manager = conversation_manager
        
        # Import config if not provided
        if config is None:
            from config.settings import config as bot_config
            self.config = bot_config
        else:
            self.config = config
        
        # Token counting (временно отключено)
        # self.encoding = tiktoken.encoding_for_model("gpt-3.5-turbo")  # Проблемы с установкой на Render
        
        # Cost tracking (per 1K tokens)
        self.model_costs = {
            "gpt-4-turbo-preview": {"input": 0.01, "output": 0.03},
            "gpt-3.5-turbo": {"input": 0.001, "output": 0.002}
        }
        
        # Monthly budget tracking
        self.monthly_budget = self.config.AI_MONTHLY_BUDGET
        self.current_month_spending = 0.0
        
        # Style and brand configuration from config
        self.brand_style = {
            "tone": self.config.BRAND_TONE,
            "personality": self.config.BRAND_PERSONALITY,
            "language_style": "clear and concise",
            "brand_values": self.config.BRAND_VALUES
        }
        
        # Topics that should be escalated immediately (from config or defaults)
        self.escalation_topics = [
            # Business & Partnership
            "sales", "partnership", "business development", "advertising", "collaboration",
            "partner", "become partner", "business opportunity", "cooperation", "affiliate",
            "sponsor", "sponsorship", "marketing", "promotion", "business proposal",
            
            # Jobs & HR
            "hr", "hiring", "job application", "resume", "career", "employment",
            "job", "work", "position", "vacancy", "recruit", "interview",
            "cv", "curriculum vitae", "apply for job", "looking for job",
            
            # Legal & Compliance
            "legal", "lawsuit", "compliance", "regulation", "attorney", "lawyer",
            "court", "sue", "legal action", "terms of service", "privacy policy",
            
            # Executive & Management
            "executive", "ceo", "management", "leadership", "director", "manager",
            "complaint", "escalate", "speak to manager", "supervisor",
            
            # Financial & Billing
            "refund", "billing dispute", "payment issue", "chargeback", "dispute",
            "money back", "cancel subscription", "billing problem", "payment error",
            
            # Technical Integration
            "technical integration", "api development", "custom solution", "enterprise",
            "integration", "webhook", "api", "development", "custom development"
        ]
        
        logger.info("🧠 Advanced AI Engine initialized with configuration")
    
    def count_tokens(self, text: str) -> int:
        """Count tokens in text (approximate method without tiktoken)"""
        # Приблизительный подсчет: ~1.3 токена на слово для английского текста
        # Это не точно, но достаточно для бюджет-контроля
        words = len(text.split())
        return int(words * 1.3)
        
        # Оригинальный код с tiktoken (временно отключен):
        # return len(self.encoding.encode(text))
    
    def estimate_cost(self, model: str, input_tokens: int, output_tokens: int) -> float:
        """Estimate cost for API call"""
        costs = self.model_costs.get(model, self.model_costs["gpt-3.5-turbo"])
        input_cost = (input_tokens / 1000) * costs["input"]
        output_cost = (output_tokens / 1000) * costs["output"]
        return input_cost + output_cost
    
    def should_use_gpt4(self, query: str, context: ConversationContext) -> bool:
        """Determine if GPT-4 should be used based on complexity"""
        # Budget check
        if self.current_month_spending >= self.monthly_budget * 0.9:  # 90% of budget
            logger.warning(f"💰 Near budget limit, using GPT-3.5: ${self.current_month_spending:.2f}")
            return False
        
        # Complexity indicators for GPT-4
        gpt4_indicators = [
            len(query.split()) > 50,  # Long queries
            len(context.recent_messages) > 5,  # Complex conversation
            any(word in query.lower() for word in [
                "complex", "detailed", "explain", "analyze", "compare",
                "technical", "integration", "configuration", "setup"
            ]),
            context.conversation_summary and "escalated" in context.conversation_summary.lower()
        ]
        
        return sum(gpt4_indicators) >= 2
    
    def detect_escalation_topics(self, query: str) -> Tuple[bool, Optional[str]]:
        """Detect if query should be escalated based on topic"""
        query_lower = query.lower()
        
        for topic in self.escalation_topics:
            if topic in query_lower:
                return True, f"Topic detected: {topic}"
        
        # Pattern-based detection
        escalation_patterns = [
            # Management & Escalation
            r"want to speak to.*manager",
            r"speak to.*human",
            r"talk to.*person",
            r"connect.*with.*team",
            r"escalate.*to.*human",
            r"need.*human.*help",
            
            # Legal & Complaints
            r"file.*complaint",
            r"legal.*action",
            r"sue.*company",
            r"lawyer.*attorney",
            
            # Business & Partnership
            r"partnership.*opportunity",
            r"business.*proposal",
            r"become.*partner",
            r"business.*development",
            r"investment.*opportunity",
            r"collaboration.*opportunity",
            
            # Jobs & HR
            r"job.*application",
            r"resume.*review",
            r"apply.*for.*job",
            r"looking.*for.*work",
            r"career.*opportunity",
            r"hiring.*process",
            
            # Financial
            r"want.*refund",
            r"money.*back",
            r"billing.*dispute",
            r"payment.*issue",
            r"cancel.*subscription"
        ]
        
        for pattern in escalation_patterns:
            if re.search(pattern, query_lower):
                return True, f"Pattern detected: {pattern}"
        
        return False, None
    
    def build_conversation_context(self, user_id: int) -> ConversationContext:
        """Build conversation context from history"""
        conversation = self.conversation_manager.conversations.get(user_id)
        
        if not conversation:
            return ConversationContext(
                user_id=user_id,
                recent_messages=[],
                user_profile={},
                conversation_summary="",
                topics_discussed=[]
            )
        
        # Get recent messages (last 10)
        recent_messages = conversation.messages[-10:] if conversation.messages else []
        
        # Build user profile
        user_profile = {
            "username": conversation.username,
            "first_name": conversation.first_name,
            "language": conversation.language,
            "total_messages": len(conversation.messages),
            "status": conversation.status,
            "created_at": conversation.created_at
        }
        
        # Create conversation summary
        if recent_messages:
            last_user_messages = [msg for msg in recent_messages if msg.get("type") == "user"]
            conversation_summary = f"User has sent {len(last_user_messages)} messages. "
            if conversation.status == "escalated":
                conversation_summary += "Conversation was escalated to human support. "
        else:
            conversation_summary = "New conversation."
        
        # Extract topics discussed
        topics_discussed = []
        for msg in recent_messages:
            if msg.get("type") == "user":
                content = msg.get("content", "").lower()
                for topic in ["billing", "account", "technical", "password", "login", "payment"]:
                    if topic in content and topic not in topics_discussed:
                        topics_discussed.append(topic)
        
        return ConversationContext(
            user_id=user_id,
            recent_messages=recent_messages,
            user_profile=user_profile,
            conversation_summary=conversation_summary,
            topics_discussed=topics_discussed
        )
    
    def build_rag_context(self, query: str, user_id: int) -> Tuple[List[Dict], List[str]]:
        """Build RAG context from knowledge base and conversation history"""
        sources = []
        rag_context = []
        
        # 1. Search knowledge base
        kb_results = self.knowledge_base.search(query, max_results=3)
        for result in kb_results:
            if result.confidence > 0.3:  # Lower threshold for RAG
                rag_context.append({
                    "type": "knowledge_base",
                    "content": result.content,
                    "source": result.source,
                    "confidence": result.confidence
                })
                sources.append(f"KB: {result.source}")
        
        # 2. Search similar conversations from history
        similar_conversations = self.find_similar_conversations(query, user_id)
        for conv in similar_conversations:
            rag_context.append({
                "type": "conversation_history",
                "content": conv["content"],
                "source": f"Similar conversation with user {conv['user_id']}",
                "confidence": conv["similarity"]
            })
            sources.append(f"History: User {conv['user_id']}")
        
        return rag_context, sources
    
    def find_similar_conversations(self, query: str, current_user_id: int, max_results: int = 2) -> List[Dict]:
        """Find similar conversations from history for RAG"""
        similar_conversations = []
        query_words = set(query.lower().split())
        
        for user_id, conversation in self.conversation_manager.conversations.items():
            if user_id == current_user_id:
                continue  # Skip current user
            
            # Look for resolved conversations with operator responses
            if conversation.status != "resolved":
                continue
            
            for message in conversation.messages:
                if message.get("type") == "operator" and message.get("content"):
                    content = message.get("content", "")
                    content_words = set(content.lower().split())
                    
                    # Simple similarity based on word overlap
                    overlap = len(query_words.intersection(content_words))
                    if overlap >= 2:  # At least 2 common words
                        similarity = overlap / len(query_words.union(content_words))
                        
                        similar_conversations.append({
                            "user_id": user_id,
                            "content": content,
                            "similarity": similarity
                        })
        
        # Sort by similarity and return top results
        similar_conversations.sort(key=lambda x: x["similarity"], reverse=True)
        return similar_conversations[:max_results]
    
    def create_system_prompt(self, context: ConversationContext, rag_context: List[Dict]) -> str:
        """Create system prompt with style, context, and RAG"""
        
        # Base system prompt with brand style
        system_prompt = f"""You are a customer support AI for Peruquois, a company that values {self.brand_style['brand_values']}.

Your personality: {self.brand_style['personality']}
Your tone: {self.brand_style['tone']}
Your communication style: {self.brand_style['language_style']}

🚨 CRITICAL ANTI-HALLUCINATION RULES:
1. NEVER mention ANY websites, pages, or links (partnership page, careers page, etc.)
2. NEVER invent information about partnerships, careers, jobs, hiring, or business opportunities
3. NEVER mention "our website", "our partnership page", "our careers section" - THESE DO NOT EXIST
4. If you don't have specific information, say "I don't have that information in my knowledge base"
5. ONLY use information explicitly provided in the knowledge base below
6. If asked about partnerships/jobs/refunds/business opportunities - IMMEDIATELY escalate to human support
7. FORBIDDEN PHRASES: "partnership page", "careers page", "website", "apply on our site", "visit our"
8. When in doubt - escalate to human support rather than guess or invent information

IMPORTANT GUIDELINES:
1. Always be helpful and solution-oriented
2. If you cannot fully resolve an issue, offer to escalate to human support
3. Use ONLY the provided knowledge base and conversation history
4. Keep responses concise but complete
5. Always end with asking if there's anything else you can help with

"""
        
        # Add conversation context
        if context.recent_messages:
            system_prompt += f"\nCONVERSATION CONTEXT:\n"
            system_prompt += f"User: {context.user_profile.get('first_name', 'Customer')} (@{context.user_profile.get('username', 'unknown')})\n"
            system_prompt += f"Conversation status: {context.user_profile.get('status', 'active')}\n"
            system_prompt += f"Summary: {context.conversation_summary}\n"
            
            if context.topics_discussed:
                system_prompt += f"Topics discussed: {', '.join(context.topics_discussed)}\n"
            
            # Add recent message history
            system_prompt += "\nRECENT CONVERSATION:\n"
            for msg in context.recent_messages[-5:]:  # Last 5 messages
                msg_type = msg.get("type", "unknown")
                content = msg.get("content", "")[:200]  # Truncate long messages
                timestamp = msg.get("timestamp", "")
                
                if msg_type == "user":
                    system_prompt += f"User: {content}\n"
                elif msg_type == "bot":
                    system_prompt += f"AI: {content}\n"
                elif msg_type == "operator":
                    operator_name = msg.get("operator_name", "Support")
                    system_prompt += f"{operator_name}: {content}\n"
        
        # Add RAG context
        if rag_context:
            system_prompt += "\nRELEVANT INFORMATION:\n"
            for item in rag_context:
                if item["type"] == "knowledge_base":
                    system_prompt += f"From knowledge base ({item['source']}):\n{item['content']}\n\n"
                elif item["type"] == "conversation_history":
                    system_prompt += f"From similar conversation:\n{item['content']}\n\n"
        
        system_prompt += "\nRemember: Be helpful, professional, and friendly. If you cannot resolve the issue completely, offer to connect them with human support."
        
        return system_prompt
    
    async def generate_response(self, query: str, user_id: int) -> AIResponse:
        """Generate AI response with full RAG, context, and style control"""
        try:
            # Check for immediate escalation topics
            should_escalate, escalation_reason = self.detect_escalation_topics(query)
            if should_escalate:
                return AIResponse(
                    content="I understand you're looking for assistance with this matter. Let me connect you with our human support team who can better help you with this specific request.",
                    model_used="escalation",
                    tokens_used=0,
                    cost_estimate=0.0,
                    confidence=1.0,
                    sources=["escalation_logic"],
                    should_escalate=True,
                    escalation_reason=escalation_reason
                )
            
            # Build conversation context
            context = self.build_conversation_context(user_id)
            
            # Build RAG context
            rag_context, sources = self.build_rag_context(query, user_id)
            
            # Create system prompt
            system_prompt = self.create_system_prompt(context, rag_context)
            
            # Determine model to use
            model = "gpt-4-turbo-preview" if self.should_use_gpt4(query, context) else "gpt-3.5-turbo"
            
            # Count input tokens
            input_tokens = self.count_tokens(system_prompt + query)
            
            # Generate response
            response = self.openai_client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": query}
                ],
                max_tokens=500,  # Limit response length
                temperature=0.7,
                presence_penalty=0.1,
                frequency_penalty=0.1
            )
            
            content = response.choices[0].message.content
            output_tokens = self.count_tokens(content)
            cost = self.estimate_cost(model, input_tokens, output_tokens)
            
            # Update spending tracking
            self.current_month_spending += cost
            
            # Calculate confidence based on RAG sources
            confidence = 0.8 if rag_context else 0.6
            if any(item["confidence"] > 0.7 for item in rag_context):
                confidence = 0.9
            
            logger.info(f"🧠 AI Response generated: {model}, tokens: {input_tokens + output_tokens}, cost: ${cost:.4f}")
            
            return AIResponse(
                content=content,
                model_used=model,
                tokens_used=input_tokens + output_tokens,
                cost_estimate=cost,
                confidence=confidence,
                sources=sources,
                should_escalate=False
            )
            
        except Exception as e:
            logger.error(f"❌ Error generating AI response: {e}")
            
            # Fallback response
            return AIResponse(
                content="I apologize, but I'm having trouble processing your request right now. Let me connect you with our human support team who can assist you better.",
                model_used="fallback",
                tokens_used=0,
                cost_estimate=0.0,
                confidence=0.0,
                sources=["error_fallback"],
                should_escalate=True,
                escalation_reason="AI processing error"
            )
    
    def get_monthly_spending_report(self) -> Dict:
        """Get monthly spending report"""
        return {
            "current_spending": self.current_month_spending,
            "budget_limit": self.monthly_budget,
            "budget_used_percent": (self.current_month_spending / self.monthly_budget) * 100,
            "remaining_budget": self.monthly_budget - self.current_month_spending,
            "estimated_requests_remaining": int((self.monthly_budget - self.current_month_spending) / 0.05)  # Rough estimate
        }
    
    def reset_monthly_spending(self):
        """Reset monthly spending counter (call at start of each month)"""
        self.current_month_spending = 0.0
        logger.info("💰 Monthly AI spending counter reset")

