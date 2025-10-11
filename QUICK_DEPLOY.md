# ⚡ Quick Deploy Reference Card

<div align="center">

# 🚀 **Deploy in 5 Minutes**

### TheRedFlagApp Bot → Heroku

</div>

---

## 🎯 Pre-Flight Checklist

```
□ Heroku Account        → signup.heroku.com
□ Telegram Bot Token    → @BotFather
□ OpenAI API Key       → platform.openai.com
□ Supabase Project     → supabase.com
□ Git Repository       → This repo cloned
```

---

## ⚡ Express Deployment

### 📋 **Copy-Paste Commands**

```bash
# 1️⃣ Login & Create App
heroku login
heroku create your-bot-name

# 2️⃣ Add Database
heroku addons:create heroku-postgresql:mini

# 3️⃣ Set Required Vars (Replace with your values)
heroku config:set \
  TELEGRAM_BOT_TOKEN="123456:ABC-DEF..." \
  OPENAI_API_KEY="sk-..." \
  SUPABASE_URL="https://xxx.supabase.co" \
  SUPABASE_KEY="eyJ..." \
  SECRET_KEY="$(openssl rand -hex 32)" \
  WEBHOOK_SECRET="$(openssl rand -hex 32)" \
  WEBHOOK_URL="https://your-bot-name.herokuapp.com" \
  ENVIRONMENT="production" \
  DEBUG="False"

# 4️⃣ Deploy
git push heroku master

# 5️⃣ Verify
heroku logs --tail
```

---

## 🔑 Environment Variables Quick Reference

### 🔴 **Required (Must Set)**

| Variable | Example | Get From |
|:---------|:--------|:---------|
| `TELEGRAM_BOT_TOKEN` | `123456:ABC...` | [@BotFather](https://t.me/botfather) |
| `OPENAI_API_KEY` | `sk-proj...` | [OpenAI](https://platform.openai.com) |
| `SUPABASE_URL` | `https://xxx.supabase.co` | Supabase Dashboard |
| `SUPABASE_KEY` | `eyJ...` | Supabase API Settings |
| `WEBHOOK_URL` | `https://app.herokuapp.com` | Your Heroku URL |
| `SECRET_KEY` | Random 32 chars | Generate: `openssl rand -hex 32` |
| `WEBHOOK_SECRET` | Random 32 chars | Generate: `openssl rand -hex 32` |

### 🟡 **Recommended**

```bash
ENVIRONMENT=production
DEBUG=False
LOG_LEVEL=INFO
RATE_LIMIT_PER_USER_DAILY=30
FREE_ANALYSES_DAILY=3
```

### 🟢 **Optional**

```bash
REDIS_URL=<auto-set if using redis addon>
SENTRY_DSN=<your-sentry-dsn>
PAYMENT_PROVIDER_TOKEN=<telegram-payments>
```

---

## 🚨 Troubleshooting Matrix

| 🔴 **Problem** | 🔍 **Check** | ✅ **Fix** |
|:---------------|:-------------|:-----------|
| **Bot not responding** | `heroku logs --tail` | `heroku restart` |
| **Webhook error** | `heroku run python -c "..."` | Clear webhook & reset |
| **Database error** | `heroku pg:info` | `heroku pg:reset` |
| **Import error** | Check opencv version | Ensure `opencv-python-headless` |
| **Memory error** | `heroku metrics` | Scale to larger dyno |
| **Rate limit** | Check logs for 429 | Adjust rate limits |

---

## 📊 Health Check Commands

```bash
# 🟢 App Status
heroku ps

# 📊 Metrics
heroku metrics

# 🗄️ Database
heroku pg:info

# 📝 Logs
heroku logs --tail -n 100

# 🔄 Restart
heroku restart

# 🔧 Config
heroku config
```

---

## 🎯 Deployment Status Indicators

| Status | Meaning | Action |
|:-------|:--------|:-------|
| 🟢 **up** | Running normally | Monitor logs |
| 🟡 **starting** | Booting up | Wait 30s |
| 🔴 **crashed** | App failed | Check logs |
| 🟣 **idle** | Sleeping (free tier) | Will wake on request |
| ⚫ **down** | Stopped | `heroku ps:scale web=1` |

---

## 📱 Test Your Bot

### ✅ **Verification Steps**

1. **Find Bot** → `@YourBotName` in Telegram
2. **Send** → `/start`
3. **Check** → Welcome message appears
4. **Test** → Send a photo
5. **Verify** → Analysis completes

### 🔍 **Check Webhook**

```python
# Run this to verify webhook
heroku run python -c "
import asyncio
from telegram import Bot
import os

async def check():
    bot = Bot(os.environ['TELEGRAM_BOT_TOKEN'])
    info = await bot.get_webhook_info()
    print(f'✅ URL: {info.url}')
    print(f'📊 Pending: {info.pending_update_count}')
    await bot.shutdown()

asyncio.run(check())
"
```

---

## 💰 Cost Optimization

| Tier | Cost | Specs | Good For |
|:-----|:-----|:------|:---------|
| **Free** | $0 | 550 hrs/mo, sleeps | Testing |
| **Hobby** | $7 | Always on | Small bots |
| **Standard-1X** | $25 | 512MB RAM | Production |
| **Standard-2X** | $50 | 1GB RAM | High traffic |

### 💡 **Save Money Tips**
- Start with PostgreSQL `mini` ($5)
- Skip Redis initially (use DB fallback)
- Use free Sentry tier
- Monitor with free New Relic

---

## 🔄 Common Tasks

### 📤 **Update Code**
```bash
git add .
git commit -m "Update"
git push heroku master
```

### 🔐 **Rotate Secrets**
```bash
heroku config:set SECRET_KEY="$(openssl rand -hex 32)"
heroku config:set WEBHOOK_SECRET="$(openssl rand -hex 32)"
```

### 📊 **Backup Database**
```bash
heroku pg:backups:capture
heroku pg:backups:download
```

### 🔍 **Debug Mode** (Temporary)
```bash
heroku config:set DEBUG=True LOG_LEVEL=DEBUG
# Fix issue, then:
heroku config:set DEBUG=False LOG_LEVEL=INFO
```

---

## 📞 Emergency Contacts

| Service | Link | Purpose |
|:--------|:-----|:--------|
| **Heroku Status** | [status.heroku.com](https://status.heroku.com) | Platform issues |
| **Telegram Status** | [@BotSupport](https://t.me/BotSupport) | Bot API issues |
| **OpenAI Status** | [status.openai.com](https://status.openai.com) | API availability |

---

<div align="center">

## ✨ **You're Ready!**

### Deploy Command:
```bash
git push heroku master
```

### Success = 🟢 Bot responds to `/start`

---

**Need help?** Check `HEROKU_DEPLOYMENT.md` for detailed guide

*Quick Deploy v1.0 | October 2024*

</div>