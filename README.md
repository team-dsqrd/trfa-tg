# TheRedFlagApp Telegram Bot

A dating safety tool that analyzes facial features to identify potential behavioral red flags in romantic prospects using GPT-4 Vision.

## Features

- 🔍 **Facial Analysis**: Advanced analysis using GPT-4 Vision API
- 🎯 **Risk Assessment**: 6-point behavioral risk framework
- 🛡️ **Safety First**: Dating safety tips and resources
- 💎 **Premium Features**: Unlimited analyses for subscribers
- 🔒 **Privacy Focused**: GDPR compliant, auto-delete photos
- 📊 **Analysis History**: Track and review past analyses

## Quick Start

### Prerequisites

- Python 3.11+
- Supabase account (free tier available)
- Redis (optional, for local caching)
- Telegram Bot Token (from @BotFather)
- OpenAI API Key (with GPT-4V access)

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/yourusername/trfa-tg.git
cd trfa-tg
```

2. **Set up virtual environment**
```bash
python3.11 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

3. **Set up Supabase**
   - Create a project at [supabase.com](https://supabase.com)
   - Run migration from `supabase/migrations/001_initial_schema.sql`
   - See [Supabase Setup Guide](docs/supabase-setup.md) for detailed instructions

4. **Configure environment**
```bash
cp .env.example .env
# Edit .env with your Supabase credentials and bot tokens
```

5. **Run the bot**
```bash
python -m bot.main
```

### Docker Deployment

```bash
# Build and run with Docker Compose
docker-compose up -d

# View logs
docker-compose logs -f bot

# Stop the bot
docker-compose down
```

## Configuration

Key environment variables:

- `TELEGRAM_BOT_TOKEN`: Your bot token from @BotFather
- `OPENAI_API_KEY`: OpenAI API key with GPT-4V access
- `SUPABASE_URL`: Your Supabase project URL
- `SUPABASE_KEY`: Your Supabase anon/public key
- `SUPABASE_SERVICE_KEY`: Your Supabase service role key (for admin operations)
- `DATABASE_URL`: Supabase PostgreSQL connection string
- `REDIS_URL`: Redis connection string (optional, for local caching)
- `WEBHOOK_URL`: For production webhook mode (optional)

## Bot Commands

- `/start` - Welcome message and onboarding
- `/scan` - Start new analysis
- `/history` - View past analyses
- `/help` - Usage instructions
- `/safety` - Dating safety tips
- `/premium` - Upgrade to premium
- `/feedback` - Send feedback
- `/delete` - Delete all your data

## Architecture

```
bot/
├── main.py              # Entry point
├── config.py            # Configuration
├── handlers/            # Command and message handlers
├── analysis/            # Image validation and GPT-4V integration
├── reports/             # Report generation
├── database/            
│   ├── models.py        # SQLAlchemy models
│   ├── operations.py    # Database operations
│   └── supabase_client.py  # Supabase client wrapper
└── utils/               # Utilities (rate limiting, logging)

supabase/
└── migrations/          # Database schema migrations
```

## Development

### Running Tests
```bash
pytest tests/
pytest tests/test_specific.py -v
```

### Code Quality
```bash
black .         # Format code
flake8 .        # Lint
mypy .          # Type checking
```

### Database Setup with Supabase

1. **Initial Setup**: Run the migration file in Supabase SQL Editor
   ```sql
   -- Copy contents of supabase/migrations/001_initial_schema.sql
   ```

2. **Using Supabase CLI**:
   ```bash
   supabase db push  # Push local migrations
   supabase db reset # Reset database to initial state
   ```

See [Supabase Setup Guide](docs/supabase-setup.md) for detailed instructions.

## Security

- End-to-end encryption for photo uploads
- Photos auto-deleted after 24 hours
- No facial data storage, only analysis results
- Rate limiting: 10 requests/hour per user
- GDPR compliant with data deletion

## Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## License

This project is proprietary software. All rights reserved.

## Support

For support, email support@theredflagapp.com or use the `/feedback` command in the bot.

## Disclaimer

This bot provides behavioral tendency analysis based on facial features. It is not a definitive character assessment. Always trust your instincts and prioritize your safety in dating situations.