# Customer Data Platform (CDP)

A CDP application similar to Hightouch that sits on top of Snowflake data warehouse and provides outbound connections to SMS, ESP (Email Service Providers), and paid media channels.

## Features

- **Snowflake Integration**: Connect to Snowflake data warehouse to read customer segments and profiles
- **Destination Connectors**: 
  - SMS providers (Twilio, Vonage, etc.)
  - ESP (SendGrid, Mailgun, Amazon SES, etc.)
  - Paid Media (Facebook Ads, Google Ads, LinkedIn Ads, etc.)
- **Segment Management**: Define and manage customer segments from Snowflake tables
- **Real-time Sync**: Synchronize customer data to destination channels
- **API Interface**: RESTful API for managing destinations, segments, and sync jobs
- **Async Processing**: Background job processing using Celery and Redis

## Architecture

```
┌─────────────────┐
│   Snowflake     │
│  Data Warehouse │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│      CDP        │
│  Application    │
│  (FastAPI)      │
└────────┬────────┘
         │
    ┌────┴────┬────────────┬──────────────┐
    ▼         ▼            ▼              ▼
┌───────┐ ┌───────┐  ┌──────────┐  ┌────────────┐
│  SMS  │ │  ESP  │  │Paid Media│  │  Webhooks  │
│Twilio │ │SendGrid│  │FB/Google │  │            │
└───────┘ └───────┘  └──────────┘  └────────────┘
```

## Installation

```bash
# Install dependencies
pip install -e ".[dev]"

# Set up environment variables
cp .env.example .env
# Edit .env with your credentials

# Run the application
uvicorn src.api.main:app --reload
```

## Configuration

Set the following environment variables in `.env`:

```env
# Snowflake Configuration
SNOWFLAKE_ACCOUNT=<account_id>
SNOWFLAKE_USER=<username>
SNOWFLAKE_PASSWORD=<password>
SNOWFLAKE_DATABASE=<database_name>
SNOWFLAKE_SCHEMA=<schema_name>
SNOWFLAKE_WAREHOUSE=<warehouse_name>

# Redis Configuration (for Celery)
REDIS_URL=redis://localhost:6379/0

# Destination API Keys
TWILIO_ACCOUNT_SID=
TWILIO_AUTH_TOKEN=
SENDGRID_API_KEY=
FACEBOOK_ACCESS_TOKEN=
GOOGLE_ADS_DEVELOPER_TOKEN=
```

## Usage

### Start the API Server

```bash
uvicorn src.api.main:app --host 0.0.0.0 --port 8000
```

### Start Celery Worker

```bash
celery -A src.services.celery_app worker --loglevel=info
```

### API Endpoints

- `GET /health` - Health check
- `POST /destinations` - Create a new destination connector
- `GET /destinations` - List all destinations
- `POST /segments` - Define a new segment from Snowflake
- `GET /segments` - List all segments
- `POST /sync` - Trigger a sync job
- `GET /sync/{job_id}` - Get sync job status

## Project Structure

```
cdp/
├── src/
│   ├── api/          # FastAPI application
│   ├── config/       # Configuration management
│   ├── connectors/   # Destination connectors (SMS, ESP, Paid Media)
│   ├── models/       # Data models
│   ├── routes/       # API routes
│   └── services/     # Business logic and sync services
├── tests/            # Test suite
├── scripts/          # Utility scripts
└── pyproject.toml
```

## License

MIT