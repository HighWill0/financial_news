# Finmetric System Architecture

## Overview

**Finmetric** is a FastAPI-based financial news and market data API for the Vietnamese stock market. The system aggregates real-time financial news from Vietnamese sources and provides market data endpoints through RESTful APIs.

```
┌─────────────────────────────────────────────────────────────────────┐
│                         System Overview                              │
├─────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  ┌──────────────────┐    ┌──────────────┐    ┌─────────────────┐   │
│  │ Financial News   │    │   Windmill   │    │   Finhouse      │   │
│  │      API         │───▶│  Scheduler   │───▶│    API v3       │   │
│  │  (Data Source)   │    │  (Orchestr.) │    │  (Storage)      │   │
│  └──────────────────┘    └──────────────┘    └────────┬────────┘   │
│                                                     │              │
│                                                     ▼              │
│                                          ┌─────────────────┐      │
│                                          │   MongoDB       │      │
│                                          │   ClickHouse    │      │
│                                          └─────────────────┘      │
│                                                                       │
└─────────────────────────────────────────────────────────────────────┘
```

## Component Architecture

### 1. Finmetric API (Data Source)
**Location**: This repository (`app/main.py`)

A FastAPI service that scrapes and aggregates financial data from Vietnamese sources:

| Module | Purpose | Source |
|--------|---------|--------|
| `vnb_news_scraper.py` | Vietnambiz news | vietnambiz.vn |
| `vst_news_scraper.py` | Vietstock news | vietstock.vn |
| `caf_news_scrapers.py` | Cafef news | cafef.vn |
| `index_summary.py` | Index overview | Market data |
| `index_fluctuation.py` | Price changes | Market data |
| `top_sectors.py` | Sector performance | Market data |
| `top_netforeign.py` | Foreign trading | Market data |
| `top_interested_stocks.py` | Most watched | Market data |
| `khoi_tu_doanh.py` | Retail investor | Market data |
| `khoi_u_doanh.py` | Foreign investor | Market data |
| `top_news.py` | Top news aggregator | Multiple sources |

**Deployment**: Docker with Google Chrome (headless) for JavaScript-heavy sites

### 2. Windmill Scheduler (Orchestrator)
**Location**: `windmill_scripts/`

Workflow automation for scheduled data collection:

```
┌────────────────────────────────────────────────────────────────┐
│                     Windmill Flow                               │
├────────────────────────────────────────────────────────────────┤
│                                                                  │
│  1. validate_inputs                                             │
│     ├── stock_market validation                                 │
│     └── API URL configuration                                   │
│                                                                  │
│  2. health_check                                                │
│     └── Verify Financial News API endpoints                     │
│                                                                  │
│  3. fetch_market_data  ─────────────────────────┐               │
│     ├── Fetch from 7 API endpoints              │               │
│     └── Return raw data with metadata           │               │
│                                                  │               │
│  4. transform_metrics_data  ───────────────────┤               │
│     ├── Transform to IndexMetricCreate          │               │
│     ├── Transform to SectorMetricCreate         │               │
│     ├── Transform to ForeignTradingMetric       │               │
│     ├── Transform to InvestorMetric             │               │
│     └── Transform to FluctuationMetric          │               │
│                                                  │               │
│  5. store_metrics_via_api  ◄────────────────────┘               │
│     └── POST /api/v3/metrics/daily                            │
│                                                                  │
└────────────────────────────────────────────────────────────────┘
```

**Key Flows**:
- `mongodb_metrics_flow.yaml` - Daily market metrics collection

### 3. Finhouse API v3 (Storage)
**Base URL**: `http://192.168.2.138:8005`

RESTful API for storing and retrieving market metrics:

#### Endpoints

**Daily Market Metrics**:
```
POST   /api/v3/metrics/daily           # Create daily metric
POST   /api/v3/metrics/daily/batch     # Batch insert
GET    /api/v3/metrics/daily           # List with pagination
GET    /api/v3/metrics/daily/{date}    # Get by date/market/period
PUT    /api/v3/metrics/daily/{date}    # Update metric
DELETE /api/v3/metrics/daily/{date}    # Delete metric
```

**Sector Metrics**:
```
POST   /api/v3/metrics/sector          # Create sector metric
POST   /api/v3/metrics/sector/batch    # Batch insert
GET    /api/v3/metrics/sector          # List with pagination
GET    /api/v3/metrics/sector/{icb}    # Get by ICB code
PUT    /api/v3/metrics/sector/{icb}    # Update metric
DELETE /api/v3/metrics/sector/{icb}    # Delete metric
```

### 4. Data Storage

**MongoDB**:
- `daily_market_metrics` - Daily market summaries
- `sector_metrics` - Sector performance data

**ClickHouse**:
- Analytics and reporting data
- Time-series queries

## Data Flow

```
┌───────────────────────────────────────────────────────────────────────┐
│                              Data Flow                                │
├───────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  ┌─────────────┐    ┌──────────────┐    ┌─────────────┐               │
│  │   9:00 AM   │    │   12:00 PM   │    │   3:00 PM   │               │
│  │  (morning)  │    │  (midday)    │    │ (afternoon) │               │
│  └──────┬──────┘    └──────┬───────┘    └──────┬──────┘               │
│         │                   │                    │                    │
│         └───────────────────┴────────────────────┘                    │
│                             │                                         │
│                             ▼                                         │
│                  ┌───────────────────┐                                │
│                  │  Windmill Trigger │                                │
│                  └────────┬──────────┘                                │
│                           │                                           │
│                           ▼                                           │
│         ┌──────────────────────────────────────┐                      │
│         │  1. Fetch from Financial News API    │                      │
│         │     - 7 endpoints in parallel        │                      │
│         └───────────────┬──────────────────────┘                      │
│                         │                                             │
│                         ▼                                             │
│         ┌──────────────────────────────────────┐                      │
│         │  2. Transform to API Schema          │                      │
│         │     - Field mapping                  │                      │
│         │     - Data validation                │                      │
│         └───────────────┬──────────────────────┘                      │
│                         │                                             │
│                         ▼                                             │
│         ┌──────────────────────────────────────┐                      │
│         │  3. Store via Finhouse API v3        │                      │
│         │     POST /api/v3/metrics/daily       │                      │
│         └───────────────┬──────────────────────┘                      │
│                         │                                             │
│                         ▼                                             │
│                  ┌─────────────┐                                      │
│                  │   MongoDB   │                                      │
│                  │ ClickHouse  │                                      │
│                  └─────────────┘                                      │
│                                                                       │
└───────────────────────────────────────────────────────────────────────┘
```

## Data Schemas

### DailyMarketMetricCreate
```python
{
    "timestamp": "2026-02-05T09:00:00",
    "trading_date": "2026-02-05",
    "exchange_id": "HSX",
    "market": "HSX",
    "period": "morning",  # morning | midday | afternoon
    "indexes": [
        {
            "index_id": "VNINDEX",
            "index_value": 1200.5,
            "change": 10.2,
            "change_percent": 0.85,
            "volume": 50000000,
            "net_value": 1500000000000,
            # ... more fields
        }
    ],
    "top_sectors": [
        {
            "icb_code": "1000",
            "icb_name": "Financials",
            "day_return_percentage": 1.5,
            "market_cap": 5000000000000,
            "market_weight_percentage": 25.0
        }
    ],
    "foreign_metric": {
        "top_buy": [...],
        "top_sell": [...]
    },
    "investor_metric": {
        "proprietary_group": 1000000000,
        "foreign_volume": 50000000,
        "foreign_net_value": 500000000
    },
    "fluctuation_metric": {
        "market": "HSX",
        "impact_up_stocks": ["VCB", "VIC"],
        "impact_up_total": 15.5,
        "impact_down_stocks": ["HPG", "MSN"],
        "impact_down_total": -8.3
    },
    "top_interested_stocks": ["VCB", "VIC", "HPG"]
}
```

## Field Mappings

### Sector Metrics Transformation
| Source Field | Target Field | Notes |
|--------------|--------------|-------|
| `icbCode` | `icb_code` | ICB sector code |
| `icbName` | `icb_name` | ICB sector name |
| `changePercent` | `day_return_percentage` | Daily return |
| `marketCap` | `market_cap` | Market capitalization |
| `marketWeightPercentage` | `market_weight_percentage` | Weight in market |

### Investor Metrics Transformation
| Source Field | Target Field |
|--------------|--------------|
| `tu_doanh_value` | `proprietary_group` |
| `ngoai_volume` | `foreign_volume` |
| `ngoai_net_value` | `foreign_net_value` |

## Market Terminology (Vietnamese)

| Term | Vietnamese | Meaning |
|------|------------|---------|
| Khoi Tu Doanh | Khối Tự Doanh | Retail investor sector |
| Khoi Ngoai | Khối Ngoại | Foreign investor sector |
| KLGD | Khối Lượng Giao Dịch | Trading Volume |
| GTGD | Giá Trị Giao Dịch | Trading Value |
| Tang/Giam | Tăng/Giảm | Increase/Decrease |
| Tran/San | Trần/Sàn | Ceiling/Floor |

## Stock Exchanges

| Code | Name | Description |
|------|------|-------------|
| HSX | Ho Chi Minh City Stock Exchange | Main board (formerly HOSE) |
| HNX | Hanoi Stock Exchange | Mid-cap board |
| UPCOM | Unlisted Public Trading Market | OTC market |

## ICB Sector Codes

Standard ICB (Industry Classification Benchmark) codes used:

```
0001 - Undefined/Other
1000 - Financials
2000 - Utilities
3000 - Telecommunications
4000 - Real Estate
5000 - Industrials
6000 - Consumer Staples
7000 - Consumer Discretionary
8000 - Energy
9000 - Materials
```

## Deployment

### Docker Services

```yaml
services:
  finmetric:
    image: finmetric:latest
    ports:
      - "8000:8000"
    shm_size: '2gb'  # Required for Chrome
    environment:
      - LOG_LEVEL=INFO
```

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `FINHOUSE_API_URL` | Finhouse API v3 base URL | `http://192.168.2.138:8005` |
| `MONGODB_URL` | MongoDB connection string | - |
| `CLICKHOUSE_URL` | ClickHouse connection string | - |
| `LOG_LEVEL` | Logging level | `INFO` |

## API Configuration

### Financial News API (Data Source)
- **Base URL**: `http://172.18.0.10:8000` (internal)
- **Endpoints**: 7 market data endpoints

### Finhouse API v3 (Storage)
- **Base URL**: `http://192.168.2.138:8005`
- **Endpoints**: `/api/v3/metrics/*`

## Development

### Running Locally
```bash
# Start Finmetric API
docker-compose up

# Or run directly with uvicorn
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Adding New Data Sources
1. Create scraper module in `app/news/` or `app/trade_summary/`
2. Add endpoint in `app/main.py`
3. Update Windmill flow to include new endpoint
4. Add transformation logic if storing to metrics API

## Monitoring

### Health Check Endpoints
- `/docs` - API documentation (Swagger UI)
- `/health` - Health check (if implemented)

### Logging
- Logs include timestamp, level, and message
- Structured logging for debugging data transformations

## Security Considerations

1. **No direct MongoDB access** - All data goes through API layer
2. **Rate limiting** - Retry logic with exponential backoff
3. **Input validation** - Pydantic models for schema validation
4. **Error handling** - Graceful degradation on endpoint failures

## Future Enhancements

1. **WebSocket support** for real-time updates
2. **Redis caching** for frequently accessed data
3. **LLM integration** for news summarization and analysis
4. **Elasticsearch integration** for full-text news search
5. **Report generation** - PDF/Excel market reports
