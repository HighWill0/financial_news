# Finmetric

Financial News Market Metrics API - A FastAPI-based service for aggregating real-time financial news and market data for the Vietnamese stock market.

## Quick Start

```bash
docker-compose up
```

The API will be available at `http://localhost:8000` with hot-reload enabled.

## Documentation

- [Architecture Overview](ARCHITECT.md) - System architecture and data flow
- [Developer Guide](CLAUDE.md) - Project instructions for Claude Code

## API Endpoints

### Market Data Endpoints

| Endpoint | Description |
|----------|-------------|
| `/index_summary` | Index overview (VNINDEX, HNX-INDEX, etc.) |
| `/index_fluctuation` | Index price changes and impact |
| `/top_sectors` | Top performing sectors by ICB code |
| `/top_netforeign` | Foreign trading (top buy/sell) |
| `/top_interested_stocks` | Most watched stocks |
| `/khoi_tu_doanh` | Retail investor sector data |
| `/khoi_ngoai` | Foreign investor sector data |

### News Endpoints

| Endpoint | Description |
|----------|-------------|
| `/news/vnb` | Vietnambiz news |
| `/news/vst` | Vietstock news |
| `/news/cafef` | Cafef news |
| `/top_news` | Aggregated top news |

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `LOG_LEVEL` | Logging level | `INFO` |

### Docker Services

```yaml
services:
  finmetric:
    build: .
    ports:
      - "8000:8000"
    shm_size: '2gb'  # Required for Chrome
```

## Development

### Running without Docker

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Project Structure

```
finmetric/
├── app/
│   ├── main.py              # FastAPI application
│   ├── news/                # News scrapers
│   └── trade_summary/       # Market data modules
├── windmill_scripts/        # Windmill workflows
├── docker-compose.yml
├── Dockerfile
├── ARCHITECT.md             # Architecture docs
└── CLAUDE.md                # Developer guide
```

## Data Sources

| Source | URL | Coverage |
|--------|-----|----------|
| Vietnambiz | vietnambiz.vn | Business news |
| Vietstock | vietstock.vn | Market data, news |
| Cafef | cafef.vn | Real-time quotes, news |

## Vietnamese Market Exchanges

| Code | Name |
|------|------|
| **HSX** | Ho Chi Minh City Stock Exchange (HOSE) |
| **HNX** | Hanoi Stock Exchange |
| **UPCOM** | Unlisted Public Trading Market |
