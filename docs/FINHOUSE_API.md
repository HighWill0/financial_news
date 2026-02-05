# Financial Data REST API V3 Documentation

## Tổng quan

**API V3** là RESTful API để quản lý dữ liệu tài chính toàn diện, bao gồm:

- **Symbols Management**: Quản lý thông tin symbols (CRUD)
- **Market Exchanges**: Quản lý thông tin sàn giao dịch
- **ICB Industries**: Phân loại ngành công nghiệp ICB
- **Companies**: Quản lý thông tin công ty
- **Indices**: Quản lý chỉ số thị trường
- **News Articles**: Quản lý tin tức tài chính với phân tích LLM
- **Financial Reporting (BCTC)**: Báo cáo tài chính đa chuẩn mực (VAS, GAAP, IFRS)
- **Metrics**: Daily market metrics và sector performance tracking

### Base URL
```
http://localhost:8005/api/v3
```

### Databases
- **MongoDB**: Lưu trữ metadata (symbol_information, market_exchange, company_information, news_articles, financial_statements)
- **ClickHouse**: Lưu trữ dữ liệu time-series (OHLC snapshots, order books)

---

## 1. Symbols - Quản lý Symbol

### 1.1 List Symbols
Lấy danh sách tất cả symbols với phân trang và filter.

**Endpoint:** `GET /api/v3/symbols`

**Parameters:**
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| page | int | 1 | Số trang |
| page_size | int | 50 | Số items mỗi trang (1-500) |
| asset_type | string | - | Filter theo loại: FOREX, STOCK, CRYPTO, INDEX, COMMODITY, ETF |
| exchange_code | string | - | Filter theo exchange (MT5, YAHOO, HOSE, HNX) |
| is_active | bool | - | Filter theo trạng thái active |
| search | string | - | Tìm kiếm theo symbol_code hoặc symbol_name |

#### Response
```json
{
  "data": [
    {
      "symbol_id": "MT5:XAUUSDm",
      "symbol_code": "XAUUSDm",
      "symbol_name": "Gold vs US Dollar",
      "asset_type": "FOREX",
      "exchange_code": "MT5",
      "is_active": true,
      "created_at": "2025-01-01T00:00:00Z",
      "updated_at": "2025-01-20T10:30:00Z"
    }
  ],
  "total": 156,
  "page": 1,
  "page_size": 50,
  "total_pages": 4
}
```

#### Curl
```bash
# Lấy tất cả symbols
curl -X 'GET' \
  'http://localhost:8005/api/v3/symbols' \
  -H 'accept: application/json'

# Lấy FOREX symbols với filter
curl -X 'GET' \
  'http://localhost:8005/api/v3/symbols?asset_type=FOREX&page_size=10' \
  -H 'accept: application/json'

# Tìm kiếm symbol
curl -X 'GET' \
  'http://localhost:8005/api/v3/symbols?search=XAU' \
  -H 'accept: application/json'
```

#### Python
```python
import requests

BASE_URL = "http://localhost:8005/api/v3"

# Lấy tất cả symbols
response = requests.get(f"{BASE_URL}/symbols")
data = response.json()
print(f"Total symbols: {data['total']}")

# Lấy FOREX symbols
response = requests.get(f"{BASE_URL}/symbols", params={
    "asset_type": "FOREX",
    "page_size": 10,
    "is_active": True
})
print(response.json())
```

---

### 1.2 Get Symbol
Lấy thông tin chi tiết của một symbol.

**Endpoint:** `GET /api/v3/symbols/{symbol_id}`

**Path Parameters:**
| Param | Type | Description |
|-------|------|-------------|
| symbol_id | string | Symbol code (e.g., XAUUSD) trả về list, hoặc symbol_id (e.g., MT5:XAUUSD) trả về single |

#### Response
```json
[
  {
    "symbol_id": "MT5:XAUUSDm",
    "symbol_code": "XAUUSDm",
    "symbol_name": "Gold vs US Dollar",
    "asset_type": "FOREX",
    "exchange_code": "MT5",
    "is_active": true,
    "company_id": null,
    "icb_id": null,
    "asset_metadata": {
      "digits": 2,
      "point_size": 0.01
    },
    "dates": {
      "created_at": 1735689600000
    },
    "created_at": "2025-01-01T00:00:00Z",
    "updated_at": "2025-01-20T10:30:00Z"
  }
]
```

#### Curl
```bash
# Tìm by symbol_code (trả về list tất cả sources)
curl -X 'GET' \
  'http://localhost:8005/api/v3/symbols/XAUUSDm' \
  -H 'accept: application/json'

# Tìm by symbol_id (trả về single exact match)
curl -X 'GET' \
  'http://localhost:8005/api/v3/symbols/MT5:XAUUSDm' \
  -H 'accept: application/json'
```

#### Python
```python
import requests

BASE_URL = "http://localhost:8005/api/v3"

# Tìm by symbol_code
symbol_code = "XAUUSDm"
response = requests.get(f"{BASE_URL}/symbols/{symbol_code}")
symbols = response.json()

for symbol in symbols:
    print(f"Symbol: {symbol['symbol_code']}")
    print(f"Exchange: {symbol['exchange_code']}")
    print(f"Type: {symbol['asset_type']}")
```

---

### 1.3 Create Symbol
Tạo symbol mới.

**Endpoint:** `POST /api/v3/symbols`

**Body:**
```json
{
  "symbol_code": "BTCUSD",
  "symbol_name": "Bitcoin / US Dollar",
  "asset_type": "CRYPTO",
  "exchange_code": "BINANCE"
}
```

#### Response
```json
{
  "symbol_id": "BINANCE:BTCUSD",
  "symbol_code": "BTCUSD",
  "symbol_name": "Bitcoin / US Dollar",
  "asset_type": "CRYPTO",
  "exchange_code": "BINANCE",
  "is_active": true,
  "company_id": null,
  "icb_id": null,
  "asset_metadata": null,
  "dates": {
    "created_at": 1737350400000
  },
  "created_at": "2025-01-20T12:00:00Z",
  "updated_at": "2025-01-20T12:00:00Z"
}
```

#### Curl
```bash
curl -X 'POST' \
  'http://localhost:8005/api/v3/symbols' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
    "symbol_code": "BTCUSD",
    "symbol_name": "Bitcoin / US Dollar",
    "asset_type": "CRYPTO",
    "exchange_code": "BINANCE"
  }'
```

#### Python
```python
import requests

BASE_URL = "http://localhost:8005/api/v3"

new_symbol = {
    "symbol_code": "BTCUSD",
    "symbol_name": "Bitcoin / US Dollar",
    "asset_type": "CRYPTO",
    "exchange_code": "BINANCE"
}

response = requests.post(f"{BASE_URL}/symbols", json=new_symbol)
symbol = response.json()
print(f"Created: {symbol['symbol_id']}")
```

---

### 1.4 Update Symbol
Cập nhật thông tin symbol.

**Endpoint:** `PUT /api/v3/symbols/{symbol_id}`

**Body:**
```json
{
  "is_active": false,
  "asset_metadata": {
    "digits": 2,
    "contract_size": 100
  }
}
```

#### Curl
```bash
curl -X 'PUT' \
  'http://localhost:8005/api/v3/symbols/BINANCE:BTCUSD' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
    "is_active": false,
    "asset_metadata": {
      "digits": 2,
      "contract_size": 100
    }
  }'
```

#### Python
```python
import requests

BASE_URL = "http://localhost:8005/api/v3"

symbol_id = "BINANCE:BTCUSD"
update_data = {
    "is_active": False,
    "asset_metadata": {
        "digits": 2,
        "contract_size": 100
    }
}

response = requests.put(f"{BASE_URL}/symbols/{symbol_id}", json=update_data)
print(response.json())
```

---

### 1.5 Delete Symbol
Xóa symbol (soft delete mặc định, hard delete nếu cần).

**Endpoint:** `DELETE /api/v3/symbols/{symbol_id}`

**Parameters:**
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| hard_delete | bool | false | Xóa vĩnh viễn nếu true |

#### Curl
```bash
# Soft delete (chỉ set is_active = false)
curl -X 'DELETE' \
  'http://localhost:8005/api/v3/symbols/BINANCE:BTCUSD' \
  -H 'accept: application/json'

# Hard delete (xóa vĩnh viễn)
curl -X 'DELETE' \
  'http://localhost:8005/api/v3/symbols/BINANCE:BTCUSD?hard_delete=true' \
  -H 'accept: application/json'
```

#### Python
```python
import requests

BASE_URL = "http://localhost:8005/api/v3"

symbol_id = "BINANCE:BTCUSD"

# Soft delete
response = requests.delete(f"{BASE_URL}/symbols/{symbol_id}")
print(f"Status: {response.status_code}")

# Hard delete
response = requests.delete(f"{BASE_URL}/symbols/{symbol_id}", params={"hard_delete": True})
print(f"Status: {response.status_code}")
```

---

## 2. Exchanges - Quản lý Sàn Giao Dịch

### 2.1 List Exchanges
Lấy danh sách tất cả sàn giao dịch.

**Endpoint:** `GET /api/v3/exchanges`

**Parameters:**
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| page | int | 1 | Số trang |
| page_size | int | 50 | Số items mỗi trang |
| country_code | string | - | Filter theo country code (VN, US) |

#### Curl
```bash
curl -X 'GET' \
  'http://localhost:8005/api/v3/exchanges' \
  -H 'accept: application/json'
```

---

### 2.2 Get Exchange
Lấy thông tin sàn theo code.

**Endpoint:** `GET /api/v3/exchanges/{exchange_code}`

#### Curl
```bash
curl -X 'GET' \
  'http://localhost:8005/api/v3/exchanges/HOSE' \
  -H 'accept: application/json'
```

#### Response
```json
{
  "_id": "...",
  "exchange_code": "HSX",
  "exchange_code": "HOSE",
  "exchange_name": "Ho Chi Minh Stock Exchange",
  "country_code": "VN",
  "timezone": "Asia/Ho_Chi_Minh",
  "currency": "VND",
  "metadata": {
    "regular_open_time": "09:00:00+07:00",
    "regular_close_time": "15:00:00+07:00"
  },
  "last_updated": 1737350400000
}
```

---

### 2.3 Create Exchange
Tạo sàn giao dịch mới.

**Endpoint:** `POST /api/v3/exchanges`

**Body:**
```json
{
  "exchange_code": "BINANCE",
  "exchange_name": "Binance Exchange",
  "country_code": "US",
  "timezone": "UTC",
  "currency": "USD"
}
```

#### Curl
```bash
curl -X 'POST' \
  'http://localhost:8005/api/v3/exchanges' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
    "exchange_code": "BINANCE",
    "exchange_name": "Binance Exchange",
    "country_code": "US",
    "timezone": "UTC",
    "currency": "USD"
  }'
```

---

## 3. ICB Industries - Phân loại Ngành

### 3.1 List ICB Industries
Lấy danh sách ngành ICB.

**Endpoint:** `GET /api/v3/icb`

**Parameters:**
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| page | int | 1 | Số trang |
| page_size | int | 50 | Số items mỗi trang |
| icb_level | int | - | Filter theo level (1-4) |

#### Curl
```bash
curl -X 'GET' \
  'http://localhost:8005/api/v3/icb?icb_level=3' \
  -H 'accept: application/json'
```

#### Response
```json
{
  "data": [
    {
      "_id": "...",
      "icb_id": "...",
      "icb_code": "1110",
      "sector_name": "Software",
      "sector_name_native": "Phần mềm",
      "icb_level": 3,
      "parent_icb_id": "...",
      "path": "/1000/1100/1110",
      "last_updated": 1737350400000
    }
  ],
  "total": 50,
  "page": 1,
  "page_size": 50,
  "total_pages": 1
}
```

---

### 3.2 Create ICB Industry
Tạo ngành ICB mới.

**Endpoint:** `POST /api/v3/icb`

**Body:**
```json
{
  "icb_code": "1110",
  "sector_name": "Software",
  "sector_name_native": "Phần mềm",
  "icb_level": 3,
  "parent_icb_code": "1100",
  "path": "/1000/1100/1110"
}
```

#### Curl
```bash
curl -X 'POST' \
  'http://localhost:8005/api/v3/icb' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
    "icb_code": "1110",
    "sector_name": "Software",
    "sector_name_native": "Phần mềm",
    "icb_level": 3,
    "parent_icb_code": "1100"
  }'
```

---

### 3.3 Map Symbol to ICB
Gán symbol vào ngành ICB.

**Endpoint:** `POST /api/v3/icb/{icb_code}/symbols/{symbol_id}`

#### Curl
```bash
curl -X 'POST' \
  'http://localhost:8005/api/v3/icb/1110/symbols/MT5:FPT' \
  -H 'accept: application/json'
```

#### Response
```json
{
  "success": true,
  "symbol_id": "MT5:FPT",
  "icb_id": "...",
  "message": "Symbol mapped to ICB"
}
```

---

## 4. Companies - Quản lý Công Ty

### 4.1 List Companies
Lấy danh sách công ty.

**Endpoint:** `GET /api/v3/companies`

**Parameters:**
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| page | int | 1 | Số trang |
| page_size | int | 50 | Số items mỗi trang |
| search | string | - | Tìm kiếm theo company_name |

#### Curl
```bash
curl -X 'GET' \
  'http://localhost:8005/api/v3/companies?search=FPT' \
  -H 'accept: application/json'
```

#### Response
```json
{
  "data": [
    {
      "_id": "...",
      "company_id": "...",
      "company_name": "FPT Corporation",
      "company_name_native": "Tập đoàn FPT",
      "address": "Khu đô thị FPT City, Đà Nẵng",
      "website": "https://fpt.com.vn",
      "founding_date": 689472000000,
      "phone": "+84-236-xxxxxxx",
      "email": "ir@fpt.com.vn",
      "last_updated": 1737350400000
    }
  ],
  "total": 1,
  "page": 1,
  "page_size": 50,
  "total_pages": 1
}
```

---

### 4.2 Create Company
Tạo công ty mới.

**Endpoint:** `POST /api/v3/companies`

**Body:**
```json
{
  "company_name": "Apple Inc.",
  "company_name_native": "Apple Inc.",
  "website": "https://apple.com",
  "country_code": "US"
}
```

#### Curl
```bash
curl -X 'POST' \
  'http://localhost:8005/api/v3/companies' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
    "company_name": "Apple Inc.",
    "company_name_native": "Apple Inc.",
    "website": "https://apple.com"
  }'
```

---

### 4.3 Map Symbol to Company
Gán symbol vào công ty.

**Endpoint:** `POST /api/v3/companies/{company_id}/symbols/{symbol_id}`

#### Curl
```bash
curl -X 'POST' \
  'http://localhost:8005/api/v3/companies/{company_id}/symbols/HOSE:FPT' \
  -H 'accept: application/json'
```

---

## 5. Indices - Quản lý Chỉ Số

### 5.1 List Indices
Lấy danh sách chỉ số.

**Endpoint:** `GET /api/v3/indices`

#### Curl
```bash
curl -X 'GET' \
  'http://localhost:8005/api/v3/indices' \
  -H 'accept: application/json'
```

#### Response
```json
{
  "data": [
    {
      "_id": "...",
      "index_id": "...",
      "index_name": "VN30 Index",
      "index_code": "VN30",
      "exchange_code": "HSX",
      "metadata": {
        "description": "VN30 Index - Top 30 stocks on HOSE"
      }
    }
  ],
  "total": 10,
  "page": 1,
  "page_size": 50,
  "total_pages": 1
}
```

---

### 5.2 Get Index Constituents
Lấy danh sách constituent của một index.

**Endpoint:** `GET /api/v3/indices/{index_code}/constituents`

#### Curl
```bash
curl -X 'GET' \
  'http://localhost:8005/api/v3/indices/VN30/constituents' \
  -H 'accept: application/json'
```

#### Response
```json
{
  "data": [
    {
      "_id": "...",
      "index_id": "...",
      "symbol_id": "HOSE:VIC",
      "weighting": 0.0523,
      "last_updated": 1737350400000,
      "metadata": null,
      "symbol_code": "VIC",
      "symbol_name": "Vietnam Gas Group"
    }
  ],
  "total": 30,
  "page": 1,
  "page_size": 50,
  "total_pages": 1
}
```

---

### 5.3 Create Index
Tạo chỉ số mới.

**Endpoint:** `POST /api/v3/indices`

**Body:**
```json
{
  "index_name": "S&P 500",
  "index_code": "SPX",
  "exchange_code": "NYSE"
}
```

#### Curl
```bash
curl -X 'POST' \
  'http://localhost:8005/api/v3/indices' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
    "index_name": "S&P 500",
    "index_code": "SPX",
    "exchange_code": "NYSE"
  }'
```

---

## 6. News Articles - Quản lý Tin Tức

### 6.1 List News Articles
Lấy danh sách tin tức với filter.

**Endpoint:** `GET /api/v3/news`

**Parameters:**
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| page | int | 1 | Số trang |
| page_size | int | 20 | Số items mỗi trang (1-100) |
| primary_category | string | - | Filter theo category (earnings, m&a, guidance) |
| symbol_code | string | - | Filter theo symbol |
| company_id | string | - | Filter theo company_id |
| start_date | datetime | - | Filter từ ngày |
| end_date | datetime | - | Filter đến ngày |
| min_sentiment | float | - | Minimum sentiment (-1 to 1) |
| max_sentiment | float | - | Maximum sentiment (-1 to 1) |
| search | string | - | Search trong headline và summary |

#### Curl
```bash
# Lấy tin mới nhất
curl -X 'GET' \
  'http://localhost:8005/api/v3/news?page_size=10' \
  -H 'accept: application/json'

# Lấy tin theo symbol
curl -X 'GET' \
  'http://localhost:8005/api/v3/news?symbol_code=AAPL' \
  -H 'accept: application/json'

# Lấy tin positive sentiment
curl -X 'GET' \
  'http://localhost:8005/api/v3/news?min_sentiment=0.5' \
  -H 'accept: application/json'
```

#### Response
```json
{
  "data": [
    {
      "_id": "...",
      "article_id": "...",
      "source": {
        "name": "Bloomberg",
        "url": "https://bloomberg.com/...",
        "domain": "bloomberg.com",
        "credibility_score": 0.92
      },
      "content": {
        "headline": "Apple Reports Record Q4 Revenue",
        "subheadline": "iPhone sales drive growth",
        "summary": "Apple Inc. reported...",
        "body": "Full article text...",
        "author": "Jane Smith"
      },
      "timing": {
        "published_at": 1737350400000,
        "updated_at": 1737350400000,
        "market_session": "market_hours"
      },
      "classification": {
        "primary_category": "earnings",
        "sub_categories": ["revenue_growth", "iphone_sales"],
        "topics": ["consumer_electronics", "technology"]
      },
      "companies_mentioned": [
        {
          "company_id": "...",
          "ticker": "AAPL",
          "company_name": "Apple Inc.",
          "relevance_score": 0.95,
          "mention_type": "primary_subject",
          "sentiment": 0.65,
          "context": "Apple's Q4 results..."
        }
      ],
      "events_extracted": [
        {
          "event_type": "earnings_beat",
          "description": "Apple reported Q4 revenue of $89.5B",
          "companies_affected": ["AAPL"],
          "impact_magnitude": 2.6,
          "confidence": 0.92
        }
      ],
      "sentiment": {
        "overall_sentiment": 0.68,
        "sentiment_magnitude": 0.85,
        "emotional_tone": {
          "fear": 0.05,
          "greed": 0.15,
          "optimism": 0.75,
          "pessimism": 0.10,
          "urgency": 0.45
        },
        "market_impact_score": 0.78
      },
      "metadata": {
        "model": "gpt-4-turbo-2024-04-09",
        "token_count": {"input": 5000, "output": 800, "total": 5800},
        "process_status": "completed",
        "processed_at": 1737350400000
      },
      "created_at": 1737350400000
    }
  ],
  "total": 150,
  "page": 1,
  "page_size": 20,
  "total_pages": 8
}
```

---

### 6.2 Get News Article
Lấy chi tiết một bài viết.

**Endpoint:** `GET /api/v3/news/{article_id}`

#### Curl
```bash
curl -X 'GET' \
  'http://localhost:8005/api/v3/news/{article_id}' \
  -H 'accept: application/json'
```

---

### 6.3 Create News Article
Tạo bài viết mới.

**Endpoint:** `POST /api/v3/news`

**Body:**
```json
{
  "source": {
    "name": "Reuters",
    "url": "https://reuters.com/...",
    "domain": "reuters.com",
    "credibility_score": 0.90
  },
  "content": {
    "headline": "Market Update: Tech Stocks Rally",
    "subheadline": "Nasdaq gains 2%",
    "summary": "Technology stocks led the rally...",
    "body": "Full article body...",
    "author": "John Doe"
  },
  "timing": {
    "published_at": 1737350400000,
    "updated_at": 1737350400000,
    "market_session": "market_hours"
  },
  "classification": {
    "primary_category": "market_update",
    "sub_categories": ["tech_sector"],
    "topics": ["stocks", "technology"]
  },
  "companies_mentioned": [],
  "events_extracted": [],
  "sentiment": {
    "overall_sentiment": 0.5,
    "sentiment_magnitude": 0.7,
    "emotional_tone": {
      "fear": 0.1,
      "greed": 0.2,
      "optimism": 0.6,
      "pessimism": 0.1,
      "urgency": 0.3
    },
    "market_impact_score": 0.5
  },
  "metadata": {
    "model": "gpt-4-turbo",
    "token_count": {"input": 3000, "output": 500, "total": 3500},
    "process_status": "completed"
  }
}
```

#### Curl
```bash
curl -X 'POST' \
  'http://localhost:8005/api/v3/news' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
    "source": {
      "name": "Reuters",
      "url": "https://reuters.com/article",
      "domain": "reuters.com",
      "credibility_score": 0.90
    },
    "content": {
      "headline": "Market Update: Tech Stocks Rally",
      "summary": "Technology stocks led the rally...",
      "body": "Full article body...",
      "author": "John Doe"
    },
    "timing": {
      "published_at": 1737350400000,
      "updated_at": 1737350400000,
      "market_session": "market_hours"
    },
    "classification": {
      "primary_category": "market_update",
      "sub_categories": ["tech_sector"],
      "topics": ["stocks"]
    },
    "companies_mentioned": [],
    "events_extracted": [],
    "sentiment": {
      "overall_sentiment": 0.5,
      "sentiment_magnitude": 0.7,
      "emotional_tone": {
        "fear": 0.1,
        "greed": 0.2,
        "optimism": 0.6,
        "pessimism": 0.1,
        "urgency": 0.3
      },
      "market_impact_score": 0.5
    },
    "metadata": {
      "model": "gpt-4-turbo",
      "token_count": {"input": 3000, "output": 500, "total": 3500},
      "process_status": "completed"
    }
  }'
```

---

### 6.4 Batch Insert News
Insert nhiều bài viết cùng lúc.

**Endpoint:** `POST /api/v3/news/batch`

**Body:**
```json
{
  "articles": [
    { ... },
    { ... }
  ]
}
```

#### Curl
```bash
curl -X 'POST' \
  'http://localhost:8005/api/v3/news/batch' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
    "articles": [
      {
        "source": {"name": "Source1", "url": "...", "domain": "source1.com", "credibility_score": 0.85},
        "content": {"headline": "News 1", "summary": "...", "body": "...", "author": "Author1"},
        "timing": {"published_at": 1737350400000, "updated_at": 1737350400000, "market_session": "market_hours"},
        "classification": {"primary_category": "earnings", "sub_categories": [], "topics": []},
        "companies_mentioned": [],
        "events_extracted": [],
        "sentiment": {"overall_sentiment": 0.3, "sentiment_magnitude": 0.5, "emotional_tone": {"fear": 0.2, "greed": 0.1, "optimism": 0.4, "pessimism": 0.3, "urgency": 0.2}, "market_impact_score": 0.4},
        "metadata": {"model": "gpt-4", "token_count": {"input": 2000, "output": 300, "total": 2300}, "process_status": "completed"}
      }
    ]
  }'
```

---

### 6.5 Get News by Company
Lấy tin tức theo company.

**Endpoint:** `GET /api/v3/news/company/{company_id}`

**Parameters:**
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| page | int | 1 | Số trang |
| page_size | int | 20 | Số items mỗi trang |
| mention_type | string | - | Filter theo mention_type (primary_subject, secondary_subject, mentioned) |
| min_relevance | float | - | Minimum relevance score (0-1) |

#### Curl
```bash
curl -X 'GET' \
  'http://localhost:8005/api/v3/news/company/{company_id}?min_relevance=0.7' \
  -H 'accept: application/json'
```

---

### 6.6 Get News by Symbol
Lấy tin tức theo symbol.

**Endpoint:** `GET /api/v3/news/symbol/{symbol_code}`

#### Curl
```bash
curl -X 'GET' \
  'http://localhost:8005/api/v3/news/symbol/AAPL' \
  -H 'accept: application/json'
```

---

### 6.7 Update News Article
Cập nhật bài viết.

**Endpoint:** `PUT /api/v3/news/{article_id}`

**Body:** (all fields optional)
```json
{
  "sentiment": {
    "overall_sentiment": 0.7,
    "sentiment_magnitude": 0.8,
    "emotional_tone": {
      "fear": 0.05,
      "greed": 0.15,
      "optimism": 0.8,
      "pessimism": 0.0,
      "urgency": 0.4
    },
    "market_impact_score": 0.75
  }
}
```

#### Curl
```bash
curl -X 'PUT' \
  'http://localhost:8005/api/v3/news/{article_id}' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
    "sentiment": {
      "overall_sentiment": 0.7,
      "sentiment_magnitude": 0.8,
      "emotional_tone": {
        "fear": 0.05,
        "greed": 0.15,
        "optimism": 0.8,
        "pessimism": 0.0,
        "urgency": 0.4
      },
      "market_impact_score": 0.75
    }
  }'
```

---

### 6.8 Delete News Article
Xóa bài viết.

**Endpoint:** `DELETE /api/v3/news/{article_id}`

#### Curl
```bash
curl -X 'DELETE' \
  'http://localhost:8005/api/v3/news/{article_id}' \
  -H 'accept: application/json'
```

---

## 7. Financial Reporting (BCTC) - Báo Cáo Tài Chính

### 7.1 Accounting Standards

#### List Standards
Lấy danh sách chuẩn mực kế toán.

**Endpoint:** `GET /api/v3/bctc/standards`

**Parameters:**
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| page | int | 1 | Số trang |
| page_size | int | 20 | Số items mỗi trang |
| country_code | string | - | Filter theo country (VN, US) |
| is_active | bool | - | Filter theo active status |

#### Curl
```bash
# Lấy tất cả standards
curl -X 'GET' \
  'http://localhost:8005/api/v3/bctc/standards' \
  -H 'accept: application/json'

# Lấy standards của Vietnam
curl -X 'GET' \
  'http://localhost:8005/api/v3/bctc/standards?country_code=VN' \
  -H 'accept: application/json'
```

#### Response
```json
{
  "data": [
    {
      "_id": "...",
      "standard_id": "...",
      "standard_code": "VAS",
      "standard_name": "Vietnamese Accounting Standards",
      "country_code": "VN",
      "description": "Chuẩn mực kế toán Việt Nam",
      "effective_date": null,
      "is_active": true,
      "created_at": 1735689600000,
      "last_updated": 1735689600000
    }
  ],
  "total": 3,
  "page": 1,
  "page_size": 20,
  "total_pages": 1
}
```

---

#### Get Standard
Lấy chi tiết chuẩn mực.

**Endpoint:** `GET /api/v3/bctc/standards/{standard_code}`

#### Curl
```bash
curl -X 'GET' \
  'http://localhost:8005/api/v3/bctc/standards/VAS' \
  -H 'accept: application/json'
```

---

#### Create Standard
Tạo chuẩn mực mới.

**Endpoint:** `POST /api/v3/bctc/standards`

**Body:**
```json
{
  "standard_code": "IFRS",
  "standard_name": "International Financial Reporting Standards",
  "country_code": null,
  "description": "International accounting standards",
  "is_active": true
}
```

#### Curl
```bash
curl -X 'POST' \
  'http://localhost:8005/api/v3/bctc/standards' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
    "standard_code": "IFRS",
    "standard_name": "International Financial Reporting Standards",
    "description": "International accounting standards",
    "is_active": true
  }'
```

---

### 7.2 Financial Periods

#### List Periods
Lấy danh sách kỳ tài chính.

**Endpoint:** `GET /api/v3/bctc/periods`

**Parameters:**
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| page | int | 1 | Số trang |
| page_size | int | 20 | Số items mỗi trang |
| symbol_id | string | - | Filter theo symbol_id |
| company_id | string | - | Filter theo company_id |
| fiscal_year | int | - | Filter theo năm tài chính |
| fiscal_period | string | - | Filter theo kỳ (Q1, Q2, Q3, Q4, FY) |
| period_type | string | - | Filter theo type (quarterly, annual, ttm) |
| is_audited | bool | - | Filter theo audit status |

#### Curl
```bash
# Lấy tất cả periods
curl -X 'GET' \
  'http://localhost:8005/api/v3/bctc/periods' \
  -H 'accept: application/json'

# Lấy periods Q4/2024
curl -X 'GET' \
  'http://localhost:8005/api/v3/bctc/periods?fiscal_year=2024&fiscal_period=Q4' \
  -H 'accept: application/json'
```

#### Response
```json
{
  "data": [
    {
      "_id": "...",
      "period_id": "...",
      "symbol_id": "HOSE:VNM",
      "company_id": "...",
      "exchange_code": "HSX",
      "report_date": 1735689600000,
      "fiscal_year": 2024,
      "fiscal_period": "Q4",
      "period_type": "quarterly",
      "period_start_date": 1727740800000,
      "period_end_date": 1735689600000,
      "currency": "VND",
      "accounting_standard_id": "...",
      "is_audited": true,
      "auditor_name": "Big Four Audit Firm",
      "audit_opinion": "unqualified",
      "filing_id": null,
      "source": "SSC",
      "created_at": 1737350400000,
      "last_updated": 1737350400000
    }
  ],
  "total": 50,
  "page": 1,
  "page_size": 20,
  "total_pages": 3
}
```

---

#### Get Period
Lấy chi tiết kỳ.

**Endpoint:** `GET /api/v3/bctc/periods/{period_id}`

#### Curl
```bash
curl -X 'GET' \
  'http://localhost:8005/api/v3/bctc/periods/{period_id}' \
  -H 'accept: application/json'
```

---

#### Create Period
Tạo kỳ tài chính mới.

**Endpoint:** `POST /api/v3/bctc/periods`

**Body:**
```json
{
  "symbol_code": "VNM",
  "exchange_code": "HOSE",
  "report_date": 1735689600000,
  "fiscal_year": 2024,
  "fiscal_period": "Q4",
  "period_type": "quarterly",
  "period_start_date": 1727740800000,
  "period_end_date": 1735689600000,
  "currency": "VND",
  "accounting_standard_code": "VAS",
  "is_audited": true,
  "auditor_name": "Big Four Audit Firm",
  "audit_opinion": "unqualified",
  "source": "SSC"
}
```

#### Curl
```bash
curl -X 'POST' \
  'http://localhost:8005/api/v3/bctc/periods' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
    "symbol_code": "VNM",
    "exchange_code": "HOSE",
    "report_date": 1735689600000,
    "fiscal_year": 2024,
    "fiscal_period": "Q4",
    "period_type": "quarterly",
    "period_start_date": 1727740800000,
    "period_end_date": 1735689600000,
    "currency": "VND",
    "accounting_standard_code": "VAS",
    "is_audited": true,
    "auditor_name": "Big Four Audit Firm",
    "audit_opinion": "unqualified"
  }'
```

---

### 7.3 Financial Statements

#### List Statements
Lấy danh sách báo cáo tài chính.

**Endpoint:** `GET /api/v3/bctc/statements`

**Parameters:**
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| page | int | 1 | Số trang |
| page_size | int | 20 | Số items mỗi trang |
| symbol_id | string | - | Filter theo symbol_id |
| company_id | string | - | Filter theo company_id |
| period_id | string | - | Filter theo period_id |
| statement_type | string | - | Filter theo type (income, balance_sheet, cash_flow) |
| is_consolidated | bool | - | Filter theo consolidated status |

#### Curl
```bash
# Lấy tất cả statements
curl -X 'GET' \
  'http://localhost:8005/api/v3/bctc/statements' \
  -H 'accept: application/json'

# Lấy income statement
curl -X 'GET' \
  'http://localhost:8005/api/v3/bctc/statements?statement_type=income' \
  -H 'accept: application/json'
```

#### Response
```json
{
  "data": [
    {
      "_id": "...",
      "statement_id": "...",
      "period_id": "...",
      "symbol_id": "HOSE:VNM",
      "company_id": "...",
      "statement_type": "income",
      "statement_date": 1735689600000,
      "currency": "VND",
      "line_items": {
        "revenue": {
          "value": 60000000000000,
          "label": "Doanh thu thuần",
          "label_en": "Net Revenue",
          "order": 1
        },
        "cost_of_revenue": {
          "value": 40000000000000,
          "label": "Giá vốn hàng bán",
          "label_en": "Cost of Goods Sold",
          "order": 2
        },
        "gross_profit": {
          "value": 20000000000000,
          "label": "Lợi nhuận gộp",
          "label_en": "Gross Profit",
          "order": 3,
          "calculation": "revenue - cost_of_revenue"
        }
      },
      "totals": {
        "total_revenue": 60000000000000,
        "total_assets": 100000000000000
      },
      "notes": "Báo cáo tài chính hợp nhất",
      "is_consolidated": true,
      "is_restated": false,
      "restatement_reason": null,
      "created_at": 1737350400000,
      "last_updated": 1737350400000
    }
  ],
  "total": 30,
  "page": 1,
  "page_size": 20,
  "total_pages": 2
}
```

---

#### Get Statement
Lấy chi tiết báo cáo.

**Endpoint:** `GET /api/v3/bctc/statements/{statement_id}`

#### Curl
```bash
curl -X 'GET' \
  'http://localhost:8005/api/v3/bctc/statements/{statement_id}' \
  -H 'accept: application/json'
```

---

#### Create Statement
Tạo báo cáo tài chính mới.

**Endpoint:** `POST /api/v3/bctc/statements`

**Body:**
```json
{
  "period_id": "{period_id}",
  "symbol_code": "VNM",
  "exchange_code": "HOSE",
  "statement_type": "income",
  "statement_date": 1735689600000,
  "currency": "VND",
  "line_items": {
    "revenue": {
      "value": 60000000000000,
      "label": "Doanh thu thuần",
      "label_en": "Net Revenue",
      "order": 1
    },
    "gross_profit": {
      "value": 20000000000000,
      "label": "Lợi nhuận gộp",
      "label_en": "Gross Profit",
      "order": 2
    }
  },
  "totals": {
    "total_revenue": 60000000000000
  },
  "is_consolidated": true
}
```

#### Curl
```bash
curl -X 'POST' \
  'http://localhost:8005/api/v3/bctc/statements' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
    "period_id": "{period_id}",
    "symbol_code": "VNM",
    "exchange_code": "HOSE",
    "statement_type": "income",
    "statement_date": 1735689600000,
    "currency": "VND",
    "line_items": {
      "revenue": {
        "value": 60000000000000,
        "label": "Doanh thu thuần",
        "label_en": "Net Revenue",
        "order": 1
      }
    },
    "is_consolidated": true
  }'
```

---

### 7.4 Financial Metrics

#### List Metrics
Lấy danh sách chỉ số tài chính.

**Endpoint:** `GET /api/v3/bctc/metrics`

**Parameters:**
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| page | int | 1 | Số trang |
| page_size | int | 20 | Số items mỗi trang |
| symbol_id | string | - | Filter theo symbol_id |
| company_id | string | - | Filter theo company_id |
| period_id | string | - | Filter theo period_id |

#### Curl
```bash
curl -X 'GET' \
  'http://localhost:8005/api/v3/bctc/metrics' \
  -H 'accept: application/json'
```

#### Response
```json
{
  "data": [
    {
      "_id": "...",
      "metric_id": "...",
      "period_id": "...",
      "symbol_id": "HOSE:VNM",
      "company_id": "...",
      "report_date": 1735689600000,
      "profitability": {
        "gross_margin": 33.33,
        "operating_margin": 25.00,
        "net_margin": 16.67,
        "roe": 16.67,
        "roa": 10.00
      },
      "liquidity": {
        "current_ratio": 2.50,
        "quick_ratio": 2.00,
        "cash_ratio": 0.75
      },
      "leverage": {
        "debt_to_equity": 0.67,
        "debt_to_assets": 0.40
      },
      "valuation": {
        "pe_ratio": 20.00,
        "pb_ratio": 3.33,
        "market_cap": 200000000000000
      },
      "growth": {
        "revenue_growth": 15.00,
        "earnings_growth": 20.00
      },
      "per_share": {
        "eps": 5000,
        "book_value_per_share": 30000
      },
      "quality": {
        "altman_z_score": 3.20,
        "piotroski_f_score": 7
      },
      "created_at": 1737350400000,
      "last_updated": 1737350400000
    }
  ],
  "total": 20,
  "page": 1,
  "page_size": 20,
  "total_pages": 1
}
```

---

#### Create Metrics
Tạo chỉ số tài chính mới.

**Endpoint:** `POST /api/v3/bctc/metrics`

**Body:**
```json
{
  "period_id": "{period_id}",
  "symbol_code": "VNM",
  "exchange_code": "HOSE",
  "report_date": 1735689600000,
  "profitability": {
    "gross_margin": 33.33,
    "roe": 16.67
  },
  "liquidity": {
    "current_ratio": 2.50
  },
  "leverage": {
    "debt_to_equity": 0.67
  },
  "valuation": {
    "pe_ratio": 20.00
  }
}
```

#### Curl
```bash
curl -X 'POST' \
  'http://localhost:8005/api/v3/bctc/metrics' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
    "period_id": "{period_id}",
    "symbol_code": "VNM",
    "exchange_code": "HOSE",
    "report_date": 1735689600000,
    "profitability": {
      "gross_margin": 33.33,
      "roe": 16.67
    },
    "valuation": {
      "pe_ratio": 20.00
    }
  }'
```

---

#### Get Metric by ID
Lấy chi tiết chỉ số tài chính theo ID.

**Endpoint:** `GET /api/v3/bctc/metrics/{metric_id}`

**Path Parameters:**
| Param | Type | Description |
|-------|------|-------------|
| metric_id | string | Financial metric UUID |

#### Curl
```bash
curl -X 'GET' \
  'http://localhost:8005/api/v3/bctc/metrics/{metric_id}' \
  -H 'accept: application/json'
```

---

### 7.5 Line Item Mappings

#### List Mappings
Lấy danh sách line item mappings.

**Endpoint:** `GET /api/v3/bctc/mappings`

**Parameters:**
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| page | int | 1 | Số trang |
| page_size | int | 50 | Số items mỗi trang |
| accounting_standard_code | string | - | Filter theo standard (VAS, GAAP) |
| statement_type | string | - | Filter theo type (income, balance_sheet, cash_flow) |
| item_category | string | - | Filter theo category (revenue, expense, asset) |

#### Curl
```bash
# Lấy tất cả mappings
curl -X 'GET' \
  'http://localhost:8005/api/v3/bctc/mappings' \
  -H 'accept: application/json'

# Lấy VAS mappings cho income statement
curl -X 'GET' \
  'http://localhost:8005/api/v3/bctc/mappings?accounting_standard_code=VAS&statement_type=income' \
  -H 'accept: application/json'
```

#### Response
```json
{
  "data": [
    {
      "_id": "...",
      "mapping_id": "...",
      "accounting_standard_id": "...",
      "statement_type": "income",
      "local_item_code": "doanh_thu_thuan",
      "standard_item_code": "revenue",
      "local_label": "Doanh thu thuần",
      "english_label": "Net Revenue",
      "description": "Revenue after discounts and returns",
      "item_category": "revenue",
      "calculation_formula": null,
      "display_order": 1,
      "parent_item_code": null,
      "aggregation_rule": "sum",
      "is_required": true,
      "created_at": 1735689600000,
      "last_updated": 1735689600000
    }
  ],
  "total": 100,
  "page": 1,
  "page_size": 50,
  "total_pages": 2
}
```

---

#### Create Mapping
Tạo mapping mới.

**Endpoint:** `POST /api/v3/bctc/mappings`

**Body:**
```json
{
  "accounting_standard_code": "VAS",
  "statement_type": "income",
  "local_item_code": "doanh_thu_thuan",
  "standard_item_code": "revenue",
  "local_label": "Doanh thu thuần",
  "english_label": "Net Revenue",
  "description": "Revenue after discounts",
  "item_category": "revenue",
  "display_order": 1,
  "aggregation_rule": "sum",
  "is_required": true
}
```

#### Curl
```bash
curl -X 'POST' \
  'http://localhost:8005/api/v3/bctc/mappings' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
    "accounting_standard_code": "VAS",
    "statement_type": "income",
    "local_item_code": "doanh_thu_thuan",
    "standard_item_code": "revenue",
    "local_label": "Doanh thu thuần",
    "english_label": "Net Revenue",
    "item_category": "revenue",
    "is_required": true
  }'
```

---

### 7.6 Financial Filings

#### List Filings
Lấy danh sách financial filings.
Lấy danh sách financial filings.

**Endpoint:** `GET /api/v3/bctc/filings`

**Parameters:**
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| page | int | 1 | Số trang |
| page_size | int | 20 | Số items mỗi trang |
| symbol_id | string | - | Filter theo symbol_id |
| filing_type | string | - | Filter theo type (10-K, 10-Q, BCTC) |
| fiscal_year | int | - | Filter theo năm |
| extraction_status | string | - | Filter theo status (pending, completed) |

#### Curl
```bash
curl -X 'GET' \
  'http://localhost:8005/api/v3/bctc/filings?fiscal_year=2024' \
  -H 'accept: application/json'
```

#### Response
```json
{
  "data": [
    {
      "_id": "...",
      "filing_id": "...",
      "symbol_id": "HOSE:VNM",
      "company_id": "...",
      "exchange_code": "HSX",
      "filing_type": "BCTC",
      "filing_date": 1735689600000,
      "report_date": 1735689600000,
      "accession_number": "2024/BCTC/VNM/Q4",
      "regulatory_body": "SSC",
      "document_url": "https://.ssc.gov.vn/...",
      "xbrl_url": null,
      "fiscal_year": 2024,
      "fiscal_period": "Q4",
      "documents": [
        {
          "document_type": "financial_statements",
          "document_url": "https://...",
          "format": "pdf",
          "size_bytes": 2500000,
          "pages": 45
        }
      ],
      "extraction_status": "completed",
      "extracted_at": 1735689600000,
      "extraction_errors": null,
      "created_at": 1735689600000,
      "last_updated": 1735689600000
    }
  ],
  "total": 30,
  "page": 1,
  "page_size": 20,
  "total_pages": 2
}
```

---

#### Get Filing by ID
Lấy chi tiết financial filing theo ID.

**Endpoint:** `GET /api/v3/bctc/filings/{filing_id}`

**Path Parameters:**
| Param | Type | Description |
|-------|------|-------------|
| filing_id | string | Financial filing UUID |

#### Curl
```bash
curl -X 'GET' \
  'http://localhost:8005/api/v3/bctc/filings/{filing_id}' \
  -H 'accept: application/json'
```

---

#### Create Filing
Tạo filing mới.

**Endpoint:** `POST /api/v3/bctc/filings`

**Body:**
```json
{
  "symbol_code": "VNM",
  "exchange_code": "HOSE",
  "filing_type": "BCTC",
  "filing_date": 1735689600000,
  "report_date": 1735689600000,
  "accession_number": "2024/BCTC/VNM/Q4",
  "regulatory_body": "SSC",
  "document_url": "https://example.com/filing.pdf",
  "fiscal_year": 2024,
  "fiscal_period": "Q4",
  "extraction_status": "pending"
}
```

#### Curl
```bash
curl -X 'POST' \
  'http://localhost:8005/api/v3/bctc/filings' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
    "symbol_code": "VNM",
    "exchange_code": "HOSE",
    "filing_type": "BCTC",
    "filing_date": 1735689600000,
    "report_date": 1735689600000,
    "accession_number": "2024/BCTC/VNM/Q4",
    "regulatory_body": "SSC",
    "document_url": "https://example.com/filing.pdf",
    "fiscal_year": 2024,
    "fiscal_period": "Q4"
  }'
```

---

### 7.7 Symbol Financial Summary

Lấy tổng hợp tài chính của một symbol.

**Endpoint:** `GET /api/v3/bctc/symbol/{symbol_identifier}/summary`

**Parameters:**
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| fiscal_year | int | - | Filter theo năm |

#### Curl
```bash
# Lấy summary theo symbol_code
curl -X 'GET' \
  'http://localhost:8005/api/v3/bctc/symbol/VNM/summary' \
  -H 'accept: application/json'

# Lấy summary theo symbol_id
curl -X 'GET' \
  'http://localhost:8005/api/v3/bctc/symbol/HOSE:VNM/summary?fiscal_year=2024' \
  -H 'accept: application/json'
```

#### Response
```json
{
  "symbol_id": "HOSE:VNM",
  "periods_count": 8,
  "recent_periods": [
    {
      "period_id": "...",
      "fiscal_year": 2024,
      "fiscal_period": "Q4"
    }
  ],
  "latest_statements": {
    "income": {
      "statement_id": "...",
      "statement_type": "income",
      "statement_date": 1735689600000,
      "line_items": { ... }
    },
    "balance_sheet": { ... },
    "cash_flow": { ... }
  },
  "latest_metrics": {
    "metric_id": "...",
    "profitability": { ... },
    "valuation": { ... }
  },
  "total_filings": 12
}
```

---

## 8. Metrics - Market & Sector Metrics

### 8.1 Daily Market Metrics

#### 8.1.1 Create Daily Market Metric
Tạo daily market metric mới.

**Endpoint:** `POST /api/v3/metrics/daily`

**Body:**
```json
{
  "timestamp": "2024-01-15T15:00:00",
  "trading_date": "2024-01-15",
  "exchange_code": "HSX",
  "market": "VN",
  "period": "afternoon",
  "indexes": [
    {
      "index_code": "VN30",
      "index_name": "VN30 Index",
      "open": 1250.5,
      "high": 1265.3,
      "low": 1248.2,
      "close": 1260.8,
      "volume": 150000000,
      "value": 2500000000000,
      "change": 10.6,
      "change_percent": 0.85
    }
  ],
  "top_sectors": [
    {
      "icb_code": "1110",
      "sector_name": "Software",
      "change_percent": 1.5
    }
  ],
  "top_interested_stocks": [
    {
      "symbol_code": "VNM",
      "symbol_name": "Vinamilk",
      "change_percent": 6.8
    }
  ],
  "fluctuation_metric": {
    "total_stocks": 1500,
    "advancers": 850,
    "decliners": 600,
    "unchanged": 50,
    "ceiling": 45,
    "floor": 30,
    "no_trading": 5
  },
  "foreign_metric": {
    "buy_volume": 50000000,
    "sell_volume": 40000000,
    "buy_value": 1500000000000,
    "sell_value": 1200000000000
  },
  "investor_metric": {
    "buy_volume": 150000000,
    "sell_volume": 140000000
  }
}
```

#### Curl
```bash
curl -X 'POST' \
  'http://localhost:8005/api/v3/metrics/daily' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
    "timestamp": "2024-01-15T15:00:00",
    "trading_date": "2024-01-15",
    "exchange_code": "HSX",
    "market": "VN",
    "period": "afternoon",
    "indexes": [
      {
        "index_code": "VN30",
        "index_name": "VN30 Index",
        "close": 1260.8,
        "change_percent": 0.85
      }
    ],
    "top_sectors": [],
    "top_interested_stocks": [],
    "fluctuation_metric": {
      "total_stocks": 1500,
      "advancers": 850,
      "decliners": 600
    }
  }'
```

#### Response
```json
{
  "id": "...",
  "timestamp": "2024-01-15T15:00:00",
  "trading_date": "2024-01-15",
  "exchange_code": "HSX",
  "market": "VN",
  "period": "afternoon",
  "created_at": "2024-01-15T15:00:00",
  "indexes": [...],
  "top_sectors": [...],
  "top_interested_stocks": [...],
  "fluctuation_metric": {...},
  "foreign_metric": {...},
  "investor_metric": {...}
}
```

---

#### 8.1.2 Batch Insert Daily Market Metrics
Tạo nhiều daily market metrics cùng lúc.

**Endpoint:** `POST /api/v3/metrics/daily/batch`

**Body:**
```json
{
  "metrics": [
    {
      "timestamp": "2024-01-15T09:00:00",
      "trading_date": "2024-01-15",
      "exchange_code": "HSX",
      "market": "VN",
      "period": "morning",
      ...
    },
    {
      "timestamp": "2024-01-15T15:00:00",
      "trading_date": "2024-01-15",
      "exchange_code": "HSX",
      "market": "VN",
      "period": "afternoon",
      ...
    }
  ]
}
```

#### Response
```json
{
  "success": true,
  "inserted_count": 2,
  "message": "Successfully inserted 2 daily market metrics"
}
```

---

#### 8.1.3 List Daily Market Metrics
Lấy danh sách daily market metrics với phân trang.

**Endpoint:** `GET /api/v3/metrics/daily`

**Parameters:**
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| page | int | 1 | Số trang |
| page_size | int | 50 | Số items mỗi trang (1-500) |
| trading_date | string | - | Filter theo ngày (YYYY-MM-DD) |
| market | string | - | Filter theo market name |
| period | string | - | Filter theo period (morning, midday, afternoon) |
| exchange_code | string | - | Filter theo exchange code (e.g., HSX, HNX, UPCOM) |

#### Curl
```bash
# Lấy tất cả daily metrics
curl -X 'GET' \
  'http://localhost:8005/api/v3/metrics/daily' \
  -H 'accept: application/json'

# Lấy metrics cho ngày cụ thể
curl -X 'GET' \
  'http://localhost:8005/api/v3/metrics/daily?trading_date=2024-01-15&market=VN&period=afternoon' \
  -H 'accept: application/json'
```

#### Response
```json
{
  "data": [
    {
      "id": "...",
      "timestamp": "2024-01-15T15:00:00",
      "trading_date": "2024-01-15",
      "exchange_code": "HSX",
      "market": "VN",
      "period": "afternoon",
      "created_at": "2024-01-15T15:00:00",
      "indexes": [...],
      "top_sectors": [...],
      "fluctuation_metric": {...}
    }
  ],
  "total": 20,
  "page": 1,
  "page_size": 50,
  "total_pages": 1
}
```

---

#### 8.1.4 Get Daily Market Metric by Date
Lấy chi tiết daily market metric theo ngày.

**Endpoint:** `GET /api/v3/metrics/daily/{trading_date}`

**Path Parameters:**
| Param | Type | Description |
|-------|------|-------------|
| trading_date | string | Ngày giao dịch (YYYY-MM-DD) |

**Query Parameters:**
| Param | Type | Required | Description |
|-------|------|----------|-------------|
| market | string | Yes | Market name |
| period | string | Yes | Period (morning, midday, afternoon) |

#### Curl
```bash
curl -X 'GET' \
  'http://localhost:8005/api/v3/metrics/daily/2024-01-15?market=VN&period=afternoon' \
  -H 'accept: application/json'
```

#### Response
```json
{
  "id": "...",
  "timestamp": "2024-01-15T15:00:00",
  "trading_date": "2024-01-15",
  "exchange_code": "HSX",
  "market": "VN",
  "period": "afternoon",
  "created_at": "2024-01-15T15:00:00",
  "indexes": [...],
  "top_sectors": [...],
  "top_interested_stocks": [...],
  "fluctuation_metric": {...},
  "foreign_metric": {...},
  "investor_metric": {...}
}
```

---

#### 8.1.5 Update Daily Market Metric
Cập nhật daily market metric.

**Endpoint:** `PUT /api/v3/metrics/daily/{trading_date}`

**Path Parameters:**
| Param | Type | Description |
|-------|------|-------------|
| trading_date | string | Ngày giao dịch (YYYY-MM-DD) |

**Body:**
```json
{
  "market": "VN",
  "period": "afternoon",
  "indexes": [
    {
      "index_code": "VN30",
      "close": 1262.5,
      "change_percent": 1.0
    }
  ],
  "top_sectors": [...],
  "fluctuation_metric": {...}
}
```

#### Curl
```bash
curl -X 'PUT' \
  'http://localhost:8005/api/v3/metrics/daily/2024-01-15' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
    "market": "VN",
    "period": "afternoon",
    "indexes": [
      {
        "index_code": "VN30",
        "close": 1262.5,
        "change_percent": 1.0
      }
    ]
  }'
```

---

#### 8.1.6 Delete Daily Market Metric
Xóa daily market metric.

**Endpoint:** `DELETE /api/v3/metrics/daily/{trading_date}`

**Path Parameters:**
| Param | Type | Description |
|-------|------|-------------|
| trading_date | string | Ngày giao dịch (YYYY-MM-DD) |

**Query Parameters:**
| Param | Type | Required | Description |
|-------|------|----------|-------------|
| market | string | Yes | Market name |
| period | string | Yes | Period (morning, midday, afternoon) |

#### Curl
```bash
curl -X 'DELETE' \
  'http://localhost:8005/api/v3/metrics/daily/2024-01-15?market=VN&period=afternoon' \
  -H 'accept: application/json'
```

#### Response
```json
{
  "deleted": true,
  "message": "Daily market metric deleted successfully"
}
```

---

### 8.2 Sector Metrics

#### 8.2.1 Create Sector Metric
Tạo sector metric mới.

**Endpoint:** `POST /api/v3/metrics/sector`

**Body:**
```json
{
  "icb_code": "1110",
  "icb_name": "Software",
  "exchange_code": "HSX",
  "change_percent_return": {
    "1d": 1.5,
    "1w": 2.3,
    "1m": 5.8,
    "ytd": 12.5
  },
  "market_cap": 50000000000000,
  "market_weight_percentage": 8.5
}
```

#### Curl
```bash
curl -X 'POST' \
  'http://localhost:8005/api/v3/metrics/sector' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
    "icb_code": "1110",
    "icb_name": "Software",
    "exchange_code": "HSX",
    "change_percent_return": {
      "1d": 1.5,
      "1w": 2.3
    },
    "market_cap": 50000000000000,
    "market_weight_percentage": 8.5
  }'
```

#### Response
```json
{
  "id": "...",
  "icb_code": "1110",
  "icb_name": "Software",
  "exchange_code": "HSX",
  "change_percent_return": {
    "1d": 1.5,
    "1w": 2.3,
    "1m": 5.8,
    "ytd": 12.5
  },
  "market_cap": 50000000000000,
  "market_weight_percentage": 8.5,
  "last_updated": 1737350400000,
  "created_at": 1737350400000
}
```

---

#### 8.2.2 Batch Insert Sector Metrics
Tạo nhiều sector metrics cùng lúc.

**Endpoint:** `POST /api/v3/metrics/sector/batch`

**Body:**
```json
{
  "metrics": [
    {
      "icb_code": "1110",
      "icb_name": "Software",
      "exchange_code": "HSX",
      ...
    },
    {
      "icb_code": "1120",
      "icb_name": "Hardware",
      "exchange_code": "HSX",
      ...
    }
  ]
}
```

#### Response
```json
{
  "success": true,
  "inserted_count": 2,
  "message": "Successfully inserted 2 sector metrics"
}
```

---

#### 8.2.3 List Sector Metrics
Lấy danh sách sector metrics với phân trang.

**Endpoint:** `GET /api/v3/metrics/sector`

**Parameters:**
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| page | int | 1 | Số trang |
| page_size | int | 50 | Số items mỗi trang (1-500) |
| icb_code | string | - | Filter theo ICB code |
| exchange_code | string | - | Filter theo exchange code (e.g., HSX, HNX, UPCOM) |
| sort_by | string | last_updated | Sort field (last_updated, market_cap, 1d) |
| sort_order | string | desc | Sort order (asc, desc) |

#### Curl
```bash
# Lấy tất cả sector metrics
curl -X 'GET' \
  'http://localhost:8005/api/v3/metrics/sector' \
  -H 'accept: application/json'

# Lấy metrics cho sector Software
curl -X 'GET' \
  'http://localhost:8005/api/v3/metrics/sector?icb_code=1110' \
  -H 'accept: application/json'

# Lấy metrics sắp xếp theo market cap
curl -X 'GET' \
  'http://localhost:8005/api/v3/metrics/sector?sort_by=market_cap&sort_order=desc' \
  -H 'accept: application/json'
```

#### Response
```json
{
  "data": [
    {
      "id": "...",
      "icb_code": "1110",
      "icb_name": "Software",
      "exchange_code": "HSX",
      "change_percent_return": {
        "1d": 1.5,
        "1w": 2.3,
        "1m": 5.8,
        "ytd": 12.5
      },
      "market_cap": 50000000000000,
      "market_weight_percentage": 8.5,
      "last_updated": 1737350400000,
      "created_at": 1737350400000
    }
  ],
  "total": 50,
  "page": 1,
  "page_size": 50,
  "total_pages": 1
}
```

---

#### 8.2.4 Get Sector Metric by ICB Code
Lấy sector metric theo ICB code.

**Endpoint:** `GET /api/v3/metrics/sector/{icb_code}`

**Path Parameters:**
| Param | Type | Description |
|-------|------|-------------|
| icb_code | string | ICB code (e.g., 1110) |

**Query Parameters:**
| Param | Type | Required | Description |
|-------|------|----------|-------------|
| exchange_code | string | No | Exchange code (default: HSX) |

#### Curl
```bash
curl -X 'GET' \
  'http://localhost:8005/api/v3/metrics/sector/1110?exchange_code=HSX' \
  -H 'accept: application/json'
```

#### Response
```json
{
  "id": "...",
  "icb_code": "1110",
  "icb_name": "Software",
  "exchange_code": "HSX",
  "change_percent_return": {
    "1d": 1.5,
    "1w": 2.3,
    "1m": 5.8,
    "ytd": 12.5
  },
  "market_cap": 50000000000000,
  "market_weight_percentage": 8.5,
  "last_updated": 1737350400000,
  "created_at": 1737350400000
}
```

---

#### 8.2.5 Update Sector Metric
Cập nhật sector metric.

**Endpoint:** `PUT /api/v3/metrics/sector/{icb_code}`

**Path Parameters:**
| Param | Type | Description |
|-------|------|-------------|
| icb_code | string | ICB code (e.g., 1110) |

**Body:**
```json
{
  "exchange_code": "HSX",
  "change_percent_return": {
    "1d": 1.8,
    "1w": 2.5
  },
  "market_cap": 51000000000000,
  "market_weight_percentage": 8.6
}
```

#### Curl
```bash
curl -X 'PUT' \
  'http://localhost:8005/api/v3/metrics/sector/1110' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
    "exchange_code": "HSX",
    "change_percent_return": {
      "1d": 1.8,
      "1w": 2.5
    },
    "market_cap": 51000000000000
  }'
```

---

#### 8.2.6 Delete Sector Metric
Xóa sector metric.

**Endpoint:** `DELETE /api/v3/metrics/sector/{icb_code}`

**Path Parameters:**
| Param | Type | Description |
|-------|------|-------------|
| icb_code | string | ICB code (e.g., 1110) |

**Query Parameters:**
| Param | Type | Required | Description |
|-------|------|----------|-------------|
| exchange_code | string | No | Exchange code (default: HSX) |

#### Curl
```bash
curl -X 'DELETE' \
  'http://localhost:8005/api/v3/metrics/sector/1110?exchange_code=HSX' \
  -H 'accept: application/json'
```

#### Response
```json
{
  "deleted": true,
  "message": "Sector metric deleted successfully"
}
```

---

## 9. Health & Utility

### 9.1 Health Check
Kiểm tra trạng thái API.

**Endpoint:** `GET /health`

#### Curl
```bash
curl -X 'GET' \
  'http://localhost:8005/health' \
  -H 'accept: application/json'
```

#### Response
```json
{
  "status": "healthy",
  "clickhouse": "connected",
  "mongodb": "connected",
  "symbol_cache_size": 156,
  "timestamp": "2025-01-22T10:30:00Z"
}
```

---

### 9.2 API Info
Lấy thông tin API.

**Endpoint:** `GET /info`

#### Curl
```bash
curl -X 'GET' \
  'http://localhost:8005/info' \
  -H 'accept: application/json'
```

#### Response
```json
{
  "name": "Financial Data API",
  "version": "3.0.0",
  "database": {
    "clickhouse": "connected",
    "mongodb": "connected"
  },
  "cache": {
    "symbols_loaded": 156,
    "cleanup_task_running": true
  }
}
```

---

## 10. Error Handling

Tất cả API endpoints trả về error theo format:

```json
{
  "detail": "Error message here"
}
```

**Common HTTP Status Codes:**
| Code | Description |
|------|-------------|
| 200 | Success |
| 201 | Created |
| 204 | No Content (for DELETE) |
| 400 | Bad Request |
| 404 | Not Found |
| 409 | Conflict (duplicate) |
| 500 | Internal Server Error |

---

## 11. Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| API_HOST | 0.0.0.0 | API server host |
| API_PORT | 8005 | API server port |
| CLICKHOUSE_HOST | localhost | ClickHouse server host |
| CLICKHOUSE_PORT | 8123 | ClickHouse server port |
| CLICKHOUSE_USER | hungnq | ClickHouse username |
| CLICKHOUSE_PASSWORD | - | ClickHouse password |
| CLICKHOUSE_DATABASE | financial_data | ClickHouse database |
| MONGODB_URI | mongodb://localhost:27017 | MongoDB connection URI |
| MONGODB_DATABASE | financial_data | MongoDB database |
| TICK_RETENTION_DAYS | 30 | Days to retain tick data |
| AUTO_INIT_ENABLED | true | Auto-initialize databases |

---

**Document Version:** 3.1
**Last Updated:** 2026-02-04
**API Version:** 3.0.0
