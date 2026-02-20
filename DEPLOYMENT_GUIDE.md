# Peruquois Support Bot - Deployment Guide

## 🚀 Render Deployment (Recommended)

### Step 1: Prepare Repository
1. Upload bot files to GitHub repository
2. Ensure all files are committed and pushed

### Step 2: Create Render Service
1. Go to [Render Dashboard](https://dashboard.render.com)
2. Click "New +" → "Web Service"
3. Connect your GitHub repository
4. Configure service:
   - **Name**: `peruquois-support-bot`
   - **Environment**: `Python 3`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `python main.py`

### Step 3: Set Environment Variables
In Render dashboard, add these environment variables:

```
TELEGRAM_BOT_TOKEN=your_bot_token_here
SUPPORT_GROUP_ID=your_support_group_id_here
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4
CONFIDENCE_THRESHOLD=0.7
AUTO_ESCALATE_THRESHOLD=0.5
MAX_MESSAGES_PER_MINUTE=10
MAX_MESSAGES_PER_HOUR=50
LOG_LEVEL=INFO
KNOWLEDGE_BASE_PATH=data/unified_english_knowledge_base.json
```

### Step 4: Deploy
1. Click "Create Web Service"
2. Wait for deployment to complete
3. Check logs for successful startup

## 🔧 Getting Required Credentials

### 1. Telegram Bot Token
1. Message @BotFather on Telegram
2. Send `/newbot`
3. Follow instructions to create bot
4. Copy the token (format: `1234567890:ABCdefGHIjklMNOpqrsTUVwxyz`)

### 2. Support Group ID
1. Create a private Telegram group for your support team
2. Add your bot to the group as admin
3. Add @userinfobot to the group temporarily
4. Send any message - the bot will show the group ID
5. Remove @userinfobot
6. Use the group ID (negative number like `-1001234567890`)

### 3. OpenAI API Key
1. Go to [OpenAI Platform](https://platform.openai.com)
2. Sign up/login to your account
3. Go to API Keys section
4. Create new secret key
5. Copy the key (format: `sk-...`)

## 🧪 Testing Before Deployment

### Local Testing:
```bash
# Install dependencies
pip install -r requirements.txt

# Set up environment
cp .env.example .env
# Edit .env with your credentials

# Test knowledge base
python src/knowledge_base.py

# Run bot locally
python main.py
```

### Test Scenarios:
1. **Start conversation**: Send `/start` to bot
2. **Test auto-response**: Send "I can't access my course"
3. **Test escalation**: Send complex question
4. **Test operator commands**: Use `/reply` in support group
5. **Test multi-language**: Send message in Russian

## 📊 Monitoring

### Health Checks:
- Bot responds to `/start` command
- Knowledge base loads successfully
- Support group receives escalations
- Operator commands work

### Log Monitoring:
```bash
# View recent logs
tail -f logs/bot.log

# Search for errors
grep "ERROR" logs/bot.log

# Monitor escalations
grep "ESCALATED" logs/bot.log
```

### Performance Metrics:
- Response time < 2 seconds
- Automation rate > 60%
- Error rate < 1%
- Uptime > 99%

## 🔄 Updates and Maintenance

### Updating Knowledge Base:
1. Edit `data/unified_english_knowledge_base.json`
2. Commit and push changes
3. Render will auto-deploy

### Adding New Features:
1. Modify code locally
2. Test thoroughly
3. Commit and push
4. Monitor deployment logs

### Backup Strategy:
- **Code**: Stored in Git repository
- **Conversations**: Logged in files
- **Configuration**: Environment variables in Render

## 🚨 Troubleshooting

### Common Deployment Issues:

**Build Fails:**
```bash
# Check requirements.txt format
pip install -r requirements.txt

# Verify Python version compatibility
python --version
```

**Bot Not Starting:**
```bash
# Check environment variables
echo $TELEGRAM_BOT_TOKEN

# Verify file permissions
ls -la main.py

# Check logs for errors
tail logs/bot.log
```

**API Errors:**
```bash
# Test OpenAI connection
curl -H "Authorization: Bearer $OPENAI_API_KEY" \
     https://api.openai.com/v1/models

# Test Telegram bot
curl https://api.telegram.org/bot$TELEGRAM_BOT_TOKEN/getMe
```

### Emergency Procedures:

**Bot Down:**
1. Check Render service status
2. Review deployment logs
3. Verify environment variables
4. Restart service if needed

**High Error Rate:**
1. Check OpenAI API quota
2. Monitor rate limits
3. Review recent code changes
4. Scale resources if needed

**Support Group Issues:**
1. Verify bot admin permissions
2. Check group ID configuration
3. Test message forwarding
4. Re-add bot if necessary

## 💰 Cost Estimation

### Render Hosting:
- **Free Tier**: $0/month (sleeps after 15min inactivity)
- **Starter Plan**: $7/month (always on)
- **Professional**: $25/month (more resources)

### OpenAI API:
- **GPT-4**: ~$0.03 per 1K tokens
- **Estimated**: $10-50/month depending on usage
- **Optimization**: Use GPT-3.5-turbo for lower costs

### Total Monthly Cost:
- **Development**: $0-10/month (free Render + minimal OpenAI)
- **Production**: $17-75/month (paid Render + OpenAI usage)

## 📈 Scaling Considerations

### Traffic Growth:
- Monitor response times
- Scale Render plan if needed
- Implement caching for knowledge base
- Consider multiple bot instances

### Team Growth:
- Add more operators to support group
- Implement shift management
- Create operator training materials
- Add performance metrics

### Feature Expansion:
- Add more languages
- Integrate with CRM systems
- Implement advanced analytics
- Add voice message support

## ✅ Go-Live Checklist

### Pre-Launch:
- [ ] Bot token configured
- [ ] Support group set up
- [ ] OpenAI API key added
- [ ] Knowledge base loaded
- [ ] Environment variables set
- [ ] Local testing completed
- [ ] Deployment successful
- [ ] Health checks passing

### Launch:
- [ ] Announce to support team
- [ ] Update website/documentation
- [ ] Monitor initial conversations
- [ ] Collect feedback
- [ ] Document any issues

### Post-Launch:
- [ ] Monitor performance metrics
- [ ] Review conversation logs
- [ ] Update knowledge base
- [ ] Train support team
- [ ] Plan improvements

---

**Ready to deploy your Peruquois Support Bot!** 🚀🌹

