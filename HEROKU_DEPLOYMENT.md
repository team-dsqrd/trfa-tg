# 🚀 TheRedFlagApp Bot - Heroku Production Deployment Guide

## 📋 Table of Contents
- [✅ Security Checklist](#-security-checklist)
- [📦 Package Overview](#-package-overview)
- [🔧 Prerequisites](#-prerequisites)
- [⚙️ Deployment Steps](#️-deployment-steps)
- [🔐 Environment Variables](#-environment-variables)
- [✨ Post-Deployment](#-post-deployment)
- [🔍 Monitoring & Maintenance](#-monitoring--maintenance)
- [⚠️ Troubleshooting](#️-troubleshooting)

---

## ✅ Security Checklist

### 🛡️ Critical Security Issues Fixed

| Issue | Status | Solution |
|-------|--------|----------|
| **Exposed Credentials** | ✅ Fixed | `.env` files removed from tracking |
| **Git History** | ✅ Secured | Updated `.gitignore` with comprehensive patterns |
| **Sensitive Data** | ✅ Protected | All secrets managed via Heroku Config Vars |
| **OpenCV Dependencies** | ✅ Optimized | Switched to `opencv-python-headless` |
| **Redis Fallback** | ✅ Implemented | Graceful fallback to database if Redis unavailable |

### 🔒 Security Best Practices
- ✅ Never commit `.env` files
- ✅ Use Heroku Config Vars for all secrets
- ✅ Enable webhook verification with secret token
- ✅ Run in production mode with `DEBUG=False`
- ✅ Use HTTPS-only webhook URLs

---

## 📦 Package Overview

### 🎯 Files Created for Heroku

| File | Purpose |
|------|---------|
| **`Procfile`** | Defines process types and commands |
| **`runtime.txt`** | Specifies Python version (3.11.10) |
| **`app.json`** | App manifest for Heroku Button deployment |
| **`bot/heroku_config.py`** | Handles Heroku-specific configurations |
| **`.gitignore`** | Prevents sensitive files from being committed |

### 📝 Modified Files

| File | Changes |
|------|---------|
| **`requirements.txt`** | • `opencv-python-headless` for Heroku<br>• Added `gunicorn` for production<br>• Added `dj-database-url` for DB parsing |
| **`bot/main.py`** | • Auto-detect Heroku environment<br>• Dynamic PORT binding<br>• Heroku config import |

---

## 🔧 Prerequisites

### 📌 Required Accounts
- ✅ **Heroku Account** - [Sign up free](https://signup.heroku.com/)
- ✅ **Telegram Bot Token** - Get from [@BotFather](https://t.me/botfather)
- ✅ **OpenAI API Key** - [Get API key](https://platform.openai.com/api-keys)
- ✅ **Supabase Project** - [Create project](https://supabase.com)

### 🛠️ Required Tools
```bash
# Install Heroku CLI
curl https://cli-assets.heroku.com/install.sh | sh

# Verify installation
heroku --version

# Login to Heroku
heroku login
```

---

## ⚙️ Deployment Steps

### 1️⃣ **Prepare Your Repository**

```bash
# Remove sensitive files from git history (if needed)
git rm --cached .env .env.bak
git commit -m "🔒 Remove sensitive files from tracking"

# Ensure all changes are committed
git add .
git commit -m "🚀 Prepare for Heroku deployment"
```

### 2️⃣ **Create Heroku App**

```bash
# Create new Heroku app
heroku create your-app-name

# Or use existing app
heroku git:remote -a your-app-name
```

### 3️⃣ **Add Required Addons**

```bash
# Add PostgreSQL database (required for Supabase fallback)
heroku addons:create heroku-postgresql:mini

# Add Redis for caching (optional but recommended)
heroku addons:create heroku-redis:mini

# Verify addons
heroku addons
```

### 4️⃣ **Configure Environment Variables**

#### 🔑 Core Settings (Required)
```bash
# Bot credentials
heroku config:set TELEGRAM_BOT_TOKEN="your_bot_token_from_botfather"
heroku config:set OPENAI_API_KEY="your_openai_api_key"

# Supabase configuration
heroku config:set SUPABASE_URL="https://your-project.supabase.co"
heroku config:set SUPABASE_KEY="your_anon_public_key"
heroku config:set SUPABASE_SERVICE_KEY="your_service_role_key"

# Security
heroku config:set SECRET_KEY="$(openssl rand -hex 32)"
heroku config:set WEBHOOK_SECRET="$(openssl rand -hex 32)"

# Set webhook URL (replace with your app name)
heroku config:set WEBHOOK_URL="https://your-app-name.herokuapp.com"

# Production settings
heroku config:set ENVIRONMENT="production"
heroku config:set DEBUG="False"
heroku config:set LOG_LEVEL="INFO"
```

#### ⚙️ Optional Settings
```bash
# Rate limiting
heroku config:set RATE_LIMIT_PER_USER_DAILY="30"
heroku config:set FREE_ANALYSES_DAILY="3"

# Payment (if using Telegram payments)
heroku config:set PAYMENT_PROVIDER_TOKEN="your_payment_token"

# Monitoring (optional)
heroku config:set SENTRY_DSN="your_sentry_dsn"
heroku config:set SENTRY_ENVIRONMENT="production"
```

### 5️⃣ **Deploy the Application**

```bash
# Push to Heroku
git push heroku master

# Or if using a different branch
git push heroku your-branch:master

# Watch the build logs
heroku logs --tail
```

### 6️⃣ **Run Database Migrations**

```bash
# Run migrations (automatic with release phase)
heroku run python apply_migrations.py

# Verify database
heroku pg:info
```

---

## 🔐 Environment Variables

### 📊 Complete Configuration Reference

| Variable | Required | Description | Example |
|----------|----------|-------------|---------|
| **Core Settings** | | | |
| `TELEGRAM_BOT_TOKEN` | ✅ | Bot token from @BotFather | `123456:ABC-DEF...` |
| `OPENAI_API_KEY` | ✅ | OpenAI API key | `sk-...` |
| `WEBHOOK_URL` | ✅ | Your Heroku app URL | `https://app.herokuapp.com` |
| `WEBHOOK_SECRET` | ✅ | Random webhook secret | Generate with `openssl` |
| **Database** | | | |
| `DATABASE_URL` | 🔄 | Auto-provided by Heroku | `postgresql://...` |
| `SUPABASE_URL` | ✅ | Supabase project URL | `https://xxx.supabase.co` |
| `SUPABASE_KEY` | ✅ | Supabase anon key | `eyJ...` |
| **Security** | | | |
| `SECRET_KEY` | ✅ | App secret key | Generate random |
| `ENVIRONMENT` | ✅ | Set to `production` | `production` |
| `DEBUG` | ✅ | Set to `False` | `False` |
| **Optional** | | | |
| `REDIS_URL` | 🔄 | Auto-provided if using Redis | `redis://...` |
| `SENTRY_DSN` | ⭕ | Error tracking | `https://...` |
| `PAYMENT_PROVIDER_TOKEN` | ⭕ | For payments | Token from provider |

---

## ✨ Post-Deployment

### 🎯 Verification Steps

#### 1. **Check Application Status**
```bash
# Check if app is running
heroku ps

# Check recent logs
heroku logs --tail -n 100

# Open app in browser
heroku open
```

#### 2. **Test Bot Webhook**
```bash
# Get webhook info (run this)
heroku run python -c "
import asyncio
from telegram import Bot
import os

async def check():
    bot = Bot(os.environ['TELEGRAM_BOT_TOKEN'])
    info = await bot.get_webhook_info()
    print(f'URL: {info.url}')
    print(f'Has custom cert: {info.has_custom_certificate}')
    print(f'Pending updates: {info.pending_update_count}')
    print(f'Last error: {info.last_error_message}')
    await bot.shutdown()

asyncio.run(check())
"
```

#### 3. **Test Bot Commands**
1. Open Telegram
2. Find your bot: `@YourBotName`
3. Send `/start` - Should see welcome message
4. Send `/help` - Should see help text
5. Send a photo - Should trigger analysis

### 📈 Enable Monitoring

```bash
# Enable Heroku metrics
heroku labs:enable log-runtime-metrics

# View metrics
heroku metrics

# Set up alerts
heroku alerts:add \
  --name "High Response Time" \
  --metric response_time \
  --threshold 1000 \
  --frequency 5
```

---

## 🔍 Monitoring & Maintenance

### 📊 Key Metrics to Monitor

| Metric | Target | Alert Threshold |
|--------|--------|-----------------|
| **Response Time** | < 500ms | > 1000ms |
| **Memory Usage** | < 400MB | > 450MB |
| **Error Rate** | < 0.1% | > 1% |
| **Dyno Load** | < 0.8 | > 0.9 |

### 🔧 Maintenance Commands

```bash
# View application metrics
heroku metrics

# Check dyno status
heroku ps

# Restart application
heroku restart

# Scale dynos (if needed)
heroku ps:scale web=1

# View configuration
heroku config

# Database maintenance
heroku pg:maintenance:info
heroku pg:backups
```

### 📅 Regular Tasks

| Task | Frequency | Command |
|------|-----------|---------|
| **Check Logs** | Daily | `heroku logs --tail` |
| **Database Backup** | Weekly | `heroku pg:backups:capture` |
| **Review Metrics** | Weekly | `heroku metrics` |
| **Update Dependencies** | Monthly | Update `requirements.txt` |
| **Security Audit** | Monthly | Review access logs |

---

## ⚠️ Troubleshooting

### 🐛 Common Issues & Solutions

#### 1. **Bot Not Responding**
```bash
# Check webhook status
heroku logs --tail | grep webhook

# Restart dynos
heroku restart

# Clear webhook and reset
heroku run python -c "
import asyncio
from telegram import Bot
import os

async def reset():
    bot = Bot(os.environ['TELEGRAM_BOT_TOKEN'])
    await bot.delete_webhook(drop_pending_updates=True)
    await bot.shutdown()

asyncio.run(reset())
"
```

#### 2. **Database Connection Issues**
```bash
# Check database status
heroku pg:info

# Reset database connections
heroku pg:killall

# View connection stats
heroku pg:connections
```

#### 3. **Memory Issues**
```bash
# Check memory usage
heroku metrics --app your-app-name

# View dyno size
heroku ps:type

# Upgrade dyno if needed
heroku ps:type standard-1x
```

#### 4. **OpenCV Import Errors**
- ✅ Ensure using `opencv-python-headless` not `opencv-python`
- ✅ Clear build cache: `heroku builds:cache:purge`
- ✅ Rebuild: `git commit --allow-empty -m "Rebuild" && git push heroku`

### 🆘 Debug Mode

```bash
# Temporarily enable debug mode
heroku config:set DEBUG="True"
heroku config:set LOG_LEVEL="DEBUG"

# Watch detailed logs
heroku logs --tail

# Remember to disable after debugging!
heroku config:set DEBUG="False"
heroku config:set LOG_LEVEL="INFO"
```

---

## 🎉 Success Checklist

### ✅ Deployment Complete When:

- [ ] 🟢 App shows as "up" in `heroku ps`
- [ ] 🟢 No errors in `heroku logs --tail`
- [ ] 🟢 Bot responds to `/start` command
- [ ] 🟢 Photo analysis works correctly
- [ ] 🟢 Webhook URL is set and verified
- [ ] 🟢 Database migrations completed
- [ ] 🟢 All environment variables configured
- [ ] 🟢 Monitoring alerts configured
- [ ] 🟢 Backup strategy in place

---

## 📞 Support & Resources

### 📚 Documentation
- [Heroku Python Guide](https://devcenter.heroku.com/articles/getting-started-with-python)
- [Telegram Bot API](https://core.telegram.org/bots/api)
- [python-telegram-bot Docs](https://python-telegram-bot.readthedocs.io/)

### 🔗 Useful Links
- [Heroku Status](https://status.heroku.com/)
- [Heroku CLI Commands](https://devcenter.heroku.com/articles/heroku-cli-commands)
- [Telegram Bot Support](https://t.me/BotSupport)

### 💡 Pro Tips
- 🚀 Use GitHub integration for auto-deploy
- 📊 Set up Datadog or New Relic for advanced monitoring
- 🔒 Rotate API keys regularly
- 📈 Monitor costs with `heroku addons:info`
- 🎯 Use review apps for testing changes

---

## 🚨 Emergency Procedures

### 🔴 If Bot Is Down
1. Check Heroku status page
2. Review recent deployments
3. Check error logs: `heroku logs --tail -n 500`
4. Rollback if needed: `heroku releases:rollback`

### 🔴 If Under Attack
1. Enable maintenance mode: `heroku maintenance:on`
2. Review access logs
3. Update rate limits
4. Block suspicious IPs
5. Re-enable: `heroku maintenance:off`

---

*Last updated: October 2024*
*Version: 1.0.0*