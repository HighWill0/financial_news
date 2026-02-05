# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Finmetric** is a FastAPI-based financial news and market data API for the Vietnamese stock market. It aggregates real-time financial news from Vietnamese sources (Vietnambiz, Vietstock, Cafef) and provides market data endpoints (index fluctuations, sector performance, foreign trading, etc.).

**Tech Stack:**
- FastAPI with Uvicorn
- BeautifulSoup and Selenium for web scraping
- Docker with Google Chrome (headless)
- pandas, polars, numpy for data processing
- yfinance for financial data

## Running the Application

The application is container-first. Use Docker Compose:

```bash
docker-compose up
```

The API will be available at `http://localhost:8000` with hot-reload enabled.

For development without Docker:
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## Architecture

### Module Organization

```
app/
├── main.py              # FastAPI application with all endpoints
├── news/                # News scraping modules
│   ├── vnb_news_scraper.py    # Vietnambiz scraper
│   ├── vst_news_scraper.py    # Vietstock scraper
│   └── caf_news_scrapers.py   # Cafef scraper
└── trade_summary/       # Market data modules
    ├── index_fluctuation.py   # Index price changes
    ├── index_summary.py       # Index overview
    ├── top_sectors.py         # Top performing sectors
    ├── top_netforeign.py      # Foreign trading data
    ├── top_interested_stocks.py # Most watched stocks
    ├── khoi_tu_doanh.py      # Retail investor sector
    ├── khoi_u_doanh.py       # Foreign investor sector
    └── top_news.py           # Top news aggregation
```

### API Endpoints Pattern

All endpoints follow a consistent pattern:
- Import fetch functions at the endpoint level (lazy loading)
- Wrap in try/except returning `{"error": str(e)}` on failure
- Return data with `{"source": "...", "data": ...}` or `{"source": "...", "articles": ...}` structure

### Date Handling

Different endpoints use different date formats:
- **Vietnambiz**: `dd-mm-yyyy` (internal), accepts `yyyy-mm-dd` (ISO) via query params
- **Vietstock/Cafef**: `yyyy-mm-dd` (ISO format)
- **Top News**: Accepts `YYYY-MM-DD` as date object

### ICB Codes for Sectors

When working with sector data, the standard ICB codes used are:
```python
"0001,1000,2000,3000,4000,5000,6000,7000,8000,9000"
```

These represent major industry classifications for the Vietnamese market.

## Important Context

### Vietnamese Market Terminology

- **Khoi Tu Doanh** (Khối Tự Doanh): Retail investor sector
- **Khoi Ngoai** (Khối Ngoại): Foreign investor sector
- **HSX/HNX/UPCOM**: The three Vietnamese stock exchanges

### Browser Dependencies

The Dockerfile installs Google Chrome for headless scraping. The `shm_size: '2gb'` in docker-compose.yml is required for Chrome's shared memory.

### Larger System Context

Per `docs/SRS.md` (in Vietnamese), this FastAPI service is part of a larger system that includes:
- **Windmill**: Workflow engine for scheduling
- **Finhouse API V3**: Backend integration with MongoDB and ClickHouse
- **LLM Integration**: GPT-4/Claude for news extraction and analysis
- **Elasticsearch**: Report storage with full-text search

This FastAPI service serves as the data collection layer, scraping raw data that is later processed and stored in the larger pipeline.

## Data Flow

```
┌─────────────────┐    ┌──────────────┐    ┌─────────────────┐
│  Finmetric API  │───▶│   Windmill   │───▶│  Finhouse API   │
│  (Data Source)  │    │  Scheduler   │    │     v3          │
└─────────────────┘    └──────────────┘    └────────┬────────┘
                                                   │
                                                   ▼
                                          ┌─────────────────┐
                                          │   MongoDB       │
                                          │   ClickHouse    │
                                          └─────────────────┘
```

### Windmill Flow

The `windmill_scripts/mongodb_metrics_flow.yaml` workflow:
1. **validate_inputs** - Validates stock market and API URLs
2. **health_check** - Verifies API endpoints are healthy
3. **fetch_market_data** - Fetches from 7 Financial News API endpoints
4. **transform_metrics_data** - Transforms to Finhouse API v3 schema
5. **store_metrics_via_api** - POST to `/api/v3/metrics/daily`

### Field Mappings for Finhouse API v3

| Source Field | Target Field | Notes |
|--------------|--------------|-------|
| `changePercent` | `day_return_percentage` | Sector daily return |
| `tu_doanh_value` | `proprietary_group` | Retail investor volume |
| `ngoai_volume` | `foreign_volume` | Foreign investor volume |
| `ngoai_net_value` | `foreign_net_value` | Foreign net value |
| `foreign_trading` | `foreign_metric` | Foreign trading object |
| `fluctuation` | `fluctuation_metric` | Fluctuation object |
