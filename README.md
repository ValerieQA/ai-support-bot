# Peruquois Support Bot

Complete Telegram support bot with AI-powered responses, knowledge base integration, and team escalation features.

## 🎯 Features

### For Customers:
- **Multi-language support** (English, Russian, Spanish, French, German)
- **AI-powered responses** using OpenAI GPT-4
- **Instant answers** from knowledge base of 535+ entries
- **Smart escalation** to human operators when needed
- **Rate limiting** to prevent spam

### For Support Team:
- **Private group integration** - all conversations forwarded to team
- **Operator commands** - `/reply`, `/take`, `/stats`
- **Case management** - assign, track, resolve conversations
- **Real-time notifications** for new escalations
- **Conversation history** tracking

### Technical:
- **535+ knowledge base entries** (35 email templates + 500 Q&A pairs)
- **Confidence-based responses** with automatic escalation
- **Template system** with variable substitution
- **Comprehensive logging** and error handling
- **Production-ready** with rate limiting and monitoring

## 🚀 Quick Start

### 1. Prerequisites
- Python 3.8+
- Telegram Bot Token (from @BotFather)
- OpenAI API Key
- Private Telegram group for support team

### 2. Installation

```bash
# Clone or extract the bot files
cd peruquois_support_bot

# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env

# Edit .env with your credentials
nano .env
```

### 3. Configuration

Edit `.env` file with your settings:

```env
# Required Settings
TELEGRAM_BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyz
SUPPORT_GROUP_ID=-1001234567890
OPENAI_API_KEY=sk-...

# Optional Settings (defaults provided)
CONFIDENCE_THRESHOLD=0.7
MAX_MESSAGES_PER_MINUTE=10
LOG_LEVEL=INFO
```

### 4. Setup Support Group

1. Create a private Telegram group for your support team
2. Add your bot to the group as admin
3. Get the group ID (use @userinfobot or check logs)
4. Add the group ID to `SUPPORT_GROUP_ID` in `.env`

### 5. Run the Bot

```bash
python main.py
```

## 📋 Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `TELEGRAM_BOT_TOKEN` | ✅ | - | Bot token from @BotFather |
| `SUPPORT_GROUP_ID` | ✅ | - | Private group ID for support team |
| `OPENAI_API_KEY` | ✅ | - | OpenAI API key |
| `ADMIN_USER_IDS` | ❌ | - | Comma-separated admin user IDs |
| `OPENAI_MODEL` | ❌ | gpt-4 | OpenAI model to use |
| `CONFIDENCE_THRESHOLD` | ❌ | 0.7 | Auto-response confidence threshold |
| `AUTO_ESCALATE_THRESHOLD` | ❌ | 0.5 | Auto-escalation threshold |
| `MAX_MESSAGES_PER_MINUTE` | ❌ | 10 | Rate limit per minute |
| `MAX_MESSAGES_PER_HOUR` | ❌ | 50 | Rate limit per hour |
| `LOG_LEVEL` | ❌ | INFO | Logging level |

## 🎛️ Operator Commands

### In Support Group:

- **`/reply user_id message`** - Reply to a specific user
  ```
  /reply 123456789 Hello! I can help you with that issue.
  ```

- **`/take user_id`** - Assign a case to yourself
  ```
  /take 123456789
  ```

- **`/stats`** - View bot statistics
  ```
  /stats
  ```

### Customer Commands:

- **`/start`** - Start conversation with the bot
- **`/help`** - Show help information

## 🧠 Knowledge Base

The bot uses a unified English knowledge base with:

- **35 Email Templates** - Ready-to-use responses for common issues
- **500 Support Q&A** - Real customer interactions from support history
- **18 Categories** - Billing, technical support, course management, etc.

### Template Categories:
- **Billing** - Payment issues, refunds, installments
- **Technical Support** - Login, authorization, video issues  
- **Account Management** - Account access, order management
- **Course Management** - Course access, certificates, materials
- **Sales** - Recommendations, previews, discounts

### Response Priority:
1. **Email Templates** (confidence > 0.9) - Instant response
2. **Support Q&A** (confidence > 0.7) - Automatic response
3. **Medium confidence** (0.5-0.7) - Response with escalation option
4. **Low confidence** (< 0.5) - Immediate escalation to humans

## 🌐 Multi-Language Support

The bot automatically:
1. **Detects** user's language from their message
2. **Responds** in the same language using OpenAI translation
3. **Maintains** all knowledge base in English for consistency
4. **Supports** English, Russian, Spanish, French, German

## 📊 Monitoring & Logging

### Log Files:
- **`logs/bot.log`** - Main bot activity log
- **Console output** - Real-time monitoring

### Statistics Available:
- Total conversations
- Active/escalated/resolved cases
- Knowledge base usage
- Response confidence scores
- Operator activity

## 🚀 Deployment

### Local Development:
```bash
python main.py
```

### Production (Render):
1. Upload bot files to your repository
2. Create new Web Service on Render
3. Set environment variables in Render dashboard
4. Deploy with start command: `python main.py`

### Docker (Optional):
```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["python", "main.py"]
```

## 🔧 Customization

### Adding New Templates:
1. Edit `data/unified_english_knowledge_base.json`
2. Add new template to `email_templates.templates` array
3. Restart the bot

### Modifying Responses:
- Edit system prompts in `main.py` → `_generate_ai_response()`
- Adjust confidence thresholds in `.env`
- Customize escalation messages

### Adding New Commands:
1. Create handler function in `PeruquoisSupportBot` class
2. Add handler in `run()` method
3. Update help text

## 🐛 Troubleshooting

### Common Issues:

**Bot not responding:**
- Check `TELEGRAM_BOT_TOKEN` is correct
- Verify bot is not already running elsewhere
- Check internet connection and firewall

**OpenAI errors:**
- Verify `OPENAI_API_KEY` is valid
- Check API quota and billing
- Monitor rate limits

**Support group not working:**
- Ensure bot is admin in the group
- Verify `SUPPORT_GROUP_ID` is correct (negative number)
- Check group privacy settings

**Knowledge base not loading:**
- Verify `data/unified_english_knowledge_base.json` exists
- Check file permissions
- Validate JSON format

### Debug Mode:
Set `LOG_LEVEL=DEBUG` in `.env` for detailed logging.

## 📈 Performance

### Expected Performance:
- **60-80%** automation rate for common questions
- **<1 second** response time for automatic answers
- **<5 minutes** response time for human escalation
- **1000+** messages per hour capacity

### Resource Usage:
- **Memory**: ~100-200MB
- **CPU**: Low (mostly I/O bound)
- **Network**: Moderate (API calls)

## 🔒 Security

- **Rate limiting** prevents spam and abuse
- **Input validation** for all user inputs
- **Error handling** prevents information leakage
- **Logging** for audit trails
- **Environment variables** for sensitive data

## 📞 Support

For technical support with this bot:
- **Email**: support@peruquois.ru
- **Telegram**: @peruquoissuport
- **Documentation**: This README file

## 📄 License

This bot is proprietary software for Peruquois. All rights reserved.

---

**Built with ❤️ for the Peruquois community** 🌹💜

