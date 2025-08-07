# Financial News Database Schema

This document describes the Cassandra database schema for the Financial News application. The database stores various types of financial news articles, market data, trading information, and analytical data.

## Overview

- **Database Type**: Apache Cassandra
- **Keyspace**: `financial_news` (configurable via `CASSANDRA_KEYSPACE` environment variable)
- **Replication Strategy**: NetworkTopologyStrategy with DC1: 2 replicas

## Tables

### 1. News Articles Tables

#### 1.1 vietnambiz_news_articles
Stores news articles from VietnamBiz source.

```sql
CREATE TABLE vietnambiz_news_articles (
    id UUID PRIMARY KEY,
    title TEXT,
    link TEXT,
    date TIMESTAMP,
    content TEXT
);
```

**Fields:**
- `id` (UUID): Primary key, unique identifier for each article
- `title` (TEXT): Article title
- `link` (TEXT): URL to the original article
- `date` (TIMESTAMP): Publication date and time
- `content` (TEXT): Full article content

#### 1.2 vietstock_news_articles
Stores news articles from VietStock source.

```sql
CREATE TABLE vietstock_news_articles (
    id UUID PRIMARY KEY,
    title TEXT,
    link TEXT,
    date TIMESTAMP,
    content TEXT,
    type_content TEXT
);
```

**Fields:**
- `id` (UUID): Primary key, unique identifier for each article
- `title` (TEXT): Article title
- `link` (TEXT): URL to the original article
- `date` (TIMESTAMP): Publication date and time
- `content` (TEXT): Full article content
- `type_content` (TEXT): Type/category of content (e.g., 'news', 'analysis')

#### 1.3 cafef_news_articles
Stores news articles from CafeF source with associated stock information.

```sql
CREATE TABLE cafef_news_articles (
    id UUID PRIMARY KEY,
    title TEXT,
    symbol TEXT,
    price DOUBLE,
    change DOUBLE,
    percent_change DOUBLE,
    link TEXT,
    time TIMESTAMP,
    html_content TEXT
);
```

**Fields:**
- `id` (UUID): Primary key, unique identifier for each article
- `title` (TEXT): Article title
- `symbol` (TEXT): Stock symbol mentioned in the article
- `price` (DOUBLE): Current stock price
- `change` (DOUBLE): Absolute price change
- `percent_change` (DOUBLE): Percentage price change
- `link` (TEXT): URL to the original article
- `time` (TIMESTAMP): Publication time
- `html_content` (TEXT): HTML content of the article

### 2. Market Data Tables

#### 2.1 icb_sector
Stores ICB (Industry Classification Benchmark) sector data.

```sql
CREATE TABLE icb_sector (
    trading_date DATE,
    id TEXT,
    icb_code TEXT,
    icb_name TEXT,
    change_percent DOUBLE,
    PRIMARY KEY (trading_date, icb_code)
);
```

**Fields:**
- `trading_date` (DATE): Trading date (part of composite primary key)
- `id` (TEXT): Sector identifier
- `icb_code` (TEXT): ICB sector code (part of composite primary key)
- `icb_name` (TEXT): ICB sector name
- `change_percent` (DOUBLE): Percentage change for the sector

#### 2.2 exchange_index
Stores stock exchange index data.

```sql
CREATE TABLE exchange_index (
    id UUID PRIMARY KEY,
    latest_value TEXT,
    exchange TEXT,
    index_id TEXT,
    index_value DOUBLE,
    prev_index_value DOUBLE,
    time TEXT,
    advances INT,
    all_qty BIGINT,
    all_value BIGINT,
    ceiling INT,
    chart_high DOUBLE,
    chart_low DOUBLE,
    declines INT,
    first_m1_seq INT,
    floor INT,
    last_m1_seq INT,
    nochanges INT,
    time_maker TEXT,
    total_qtty BIGINT,
    total_qtty_pt BIGINT,
    total_value BIGINT,
    total_value_pt BIGINT,
    change DOUBLE,
    change_percent DOUBLE,
    chart_open DOUBLE,
    label TEXT,
    exchange_label TEXT
);
```

**Fields:**
- `id` (UUID): Primary key, unique identifier
- `latest_value` (TEXT): JSON array of latest values
- `exchange` (TEXT): Exchange name (e.g., "hose", "hnx")
- `index_id` (TEXT): Index identifier (e.g., "VNINDEX", "HNXINDEX")
- `index_value` (DOUBLE): Current index value
- `prev_index_value` (DOUBLE): Previous index value
- `time` (TEXT): ISO timestamp
- `advances` (INT): Number of advancing stocks
- `all_qty` (BIGINT): Total quantity traded
- `all_value` (BIGINT): Total value traded
- `ceiling` (INT): Number of stocks at ceiling price
- `chart_high` (DOUBLE): Highest value in chart period
- `chart_low` (DOUBLE): Lowest value in chart period
- `declines` (INT): Number of declining stocks
- `first_m1_seq` (INT): First M1 sequence number
- `floor` (INT): Number of stocks at floor price
- `last_m1_seq` (INT): Last M1 sequence number
- `nochanges` (INT): Number of unchanged stocks
- `time_maker` (TEXT): Time maker ISO timestamp
- `total_qtty` (BIGINT): Total quantity in main session
- `total_qtty_pt` (BIGINT): Total quantity in post-trading session
- `total_value` (BIGINT): Total value in main session
- `total_value_pt` (BIGINT): Total value in post-trading session
- `change` (DOUBLE): Absolute change from previous value
- `change_percent` (DOUBLE): Percentage change from previous value
- `chart_open` (DOUBLE): Opening value in chart period
- `label` (TEXT): Index label/name
- `exchange_label` (TEXT): Exchange label (e.g., "HOSE", "HNX")

### 3. Trading Data Tables

#### 3.1 Top Net Foreign Trading

##### 3.1.1 top_net_foreign_summary
Summary table for top net foreign trading data.

```sql
CREATE TABLE top_net_foreign_summary (
    id UUID PRIMARY KEY,
    date DATE
);
```

##### 3.1.2 net_foreign_records
Detail records for net foreign trading.

```sql
CREATE TABLE net_foreign_records (
    foreign_summary_id UUID,
    record_type TEXT,
    ticket TEXT,
    value DOUBLE,
    rank INT,
    PRIMARY KEY (foreign_summary_id, record_type, rank)
);
```

**Fields:**
- `foreign_summary_id` (UUID): References top_net_foreign_summary.id
- `record_type` (TEXT): "buy" or "sell"
- `ticket` (TEXT): Stock symbol/ticker
- `value` (DOUBLE): Net foreign trading value
- `rank` (INT): Ranking position

#### 3.2 Top Interested Stocks

```sql
CREATE TABLE top_interested_stock (
    id UUID PRIMARY KEY,
    symbol TEXT,
    exchange TEXT,
    change_percent_1w DOUBLE,
    change_percent_1m DOUBLE,
    change_percent_3m DOUBLE,
    change_percent_6m DOUBLE,
    change_percent_1y DOUBLE,
    change_percent_52w DOUBLE,
    eps_ttm DOUBLE,
    rs_52w DOUBLE,
    pe DOUBLE
);
```

**Fields:**
- `id` (UUID): Primary key
- `symbol` (TEXT): Stock symbol
- `exchange` (TEXT): Trading exchange
- `change_percent_1w` (DOUBLE): 1-week price change percentage
- `change_percent_1m` (DOUBLE): 1-month price change percentage
- `change_percent_3m` (DOUBLE): 3-month price change percentage
- `change_percent_6m` (DOUBLE): 6-month price change percentage
- `change_percent_1y` (DOUBLE): 1-year price change percentage
- `change_percent_52w` (DOUBLE): 52-week price change percentage
- `eps_ttm` (DOUBLE): Earnings per share (trailing twelve months)
- `rs_52w` (DOUBLE): Relative strength 52-week ranking
- `pe` (DOUBLE): Price-to-Earnings ratio

#### 3.3 Khoi Tu Doanh (Proprietary Trading)

##### 3.3.1 khoi_tu_doanh_summary
Summary table for proprietary trading data.

```sql
CREATE TABLE khoi_tu_doanh_summary (
    id UUID PRIMARY KEY,
    source TEXT,
    period TEXT
);
```

##### 3.3.2 khoi_tu_doanh_records
Detail records for proprietary trading.

```sql
CREATE TABLE khoi_tu_doanh_records (
    summary_id UUID,
    index_name TEXT,
    trading_time TIMESTAMP,
    tu_doanh_mua_rong_thoa_thuan DOUBLE,
    tu_doanh_mua_rong_khop_lenh DOUBLE,
    tu_doanh_mua_rong_total DOUBLE,
    tu_doanh_tt_buy DOUBLE,
    tu_doanh_tt_sell DOUBLE,
    tu_doanh_tt_buy_vol DOUBLE,
    tu_doanh_tt_sell_vol DOUBLE,
    tu_doanh_kl_buy DOUBLE,
    tu_doanh_kl_sell DOUBLE,
    tu_doanh_kl_buy_vol DOUBLE,
    tu_doanh_kl_sell_vol DOUBLE,
    PRIMARY KEY (summary_id, index_name, trading_time)
);
```

**Fields:**
- `summary_id` (UUID): References khoi_tu_doanh_summary.id
- `index_name` (TEXT): Index name (e.g., "VNINDEX", "HNXINDEX", "UPCOM")
- `trading_time` (TIMESTAMP): Trading timestamp
- `tu_doanh_mua_rong_thoa_thuan` (DOUBLE): Net buying through block trading
- `tu_doanh_mua_rong_khop_lenh` (DOUBLE): Net buying through order matching
- `tu_doanh_mua_rong_total` (DOUBLE): Total net buying
- `tu_doanh_tt_buy` (DOUBLE): Buy value through block trading
- `tu_doanh_tt_sell` (DOUBLE): Sell value through block trading
- `tu_doanh_tt_buy_vol` (DOUBLE): Buy volume through block trading
- `tu_doanh_tt_sell_vol` (DOUBLE): Sell volume through block trading
- `tu_doanh_kl_buy` (DOUBLE): Buy value through order matching
- `tu_doanh_kl_sell` (DOUBLE): Sell value through order matching
- `tu_doanh_kl_buy_vol` (DOUBLE): Buy volume through order matching
- `tu_doanh_kl_sell_vol` (DOUBLE): Sell volume through order matching

#### 3.4 Khoi Ngoai (Foreign Trading)

##### 3.4.1 khoi_ngoai_data
Main table for foreign trading data.

```sql
CREATE TABLE khoi_ngoai_data (
    id UUID PRIMARY KEY,
    index_name TEXT,
    period TEXT
);
```

##### 3.4.2 trading_volume_chart
Trading volume chart data.

```sql
CREATE TABLE trading_volume_chart (
    id UUID,
    date_time TIMESTAMP,
    value DOUBLE,
    PRIMARY KEY (id, date_time)
);
```

##### 3.4.3 trading_value_chart
Trading value chart data.

```sql
CREATE TABLE trading_value_chart (
    id UUID,
    date_time TIMESTAMP,
    value DOUBLE,
    PRIMARY KEY (id, date_time)
);
```

### 4. Analysis Tables

#### 4.1 Index Fluctuation

##### 4.1.1 index_fluctuation_data
Main table for index fluctuation data.

```sql
CREATE TABLE index_fluctuation_data (
    id UUID PRIMARY KEY,
    index_name TEXT
);
```

##### 4.1.2 index_fluctuation_records
Detail records for index fluctuation.

```sql
CREATE TABLE index_fluctuation_records (
    id UUID,
    ticket TEXT,
    index_affect DOUBLE,
    index_name TEXT,
    PRIMARY KEY (id, ticket)
);
```

**Fields:**
- `id` (UUID): References index_fluctuation_data.id
- `ticket` (TEXT): Stock ticker/symbol
- `index_affect` (DOUBLE): Impact on the index
- `index_name` (TEXT): Index name

### 5. News with Symbols Tables

#### 5.1 top_news_with_date
Main table for news articles with associated symbols.

```sql
CREATE TABLE top_news_with_date (
    id UUID PRIMARY KEY,
    title TEXT,
    short_description TEXT,
    source TEXT,
    time TIMESTAMP,
    url TEXT,
    image TEXT,
    html_content TEXT
);
```

**Fields:**
- `id` (UUID): Primary key
- `title` (TEXT): News article title
- `short_description` (TEXT): Brief description
- `source` (TEXT): News source
- `time` (TIMESTAMP): Publication time
- `url` (TEXT): URL to the article
- `image` (TEXT): Image URL
- `html_content` (TEXT): Full HTML content

#### 5.2 symbol_information
Symbol information associated with news articles.

```sql
CREATE TABLE symbol_information (
    news_id UUID,
    symbol TEXT,
    price DOUBLE,
    change_percent DOUBLE,
    change DOUBLE,
    PRIMARY KEY (news_id, symbol)
);
```

**Fields:**
- `news_id` (UUID): References top_news_with_date.id
- `symbol` (TEXT): Stock symbol
- `price` (DOUBLE): Current stock price
- `change_percent` (DOUBLE): Percentage change
- `change` (DOUBLE): Absolute change

## Data Relationships

### Normalized Relationships

1. **Top Net Foreign**: `top_net_foreign_summary` → `net_foreign_records` (1:N)
2. **Khoi Tu Doanh**: `khoi_tu_doanh_summary` → `khoi_tu_doanh_records` (1:N)
3. **Khoi Ngoai**: `khoi_ngoai_data` → `trading_volume_chart`, `trading_value_chart` (1:N)
4. **Index Fluctuation**: `index_fluctuation_data` → `index_fluctuation_records` (1:N)
5. **News with Symbols**: `top_news_with_date` → `symbol_information` (1:N)

## Query Patterns

### Common Query Examples

1. **Get recent news articles:**
   ```sql
   SELECT * FROM top_news_with_date WHERE time >= '2025-08-01' ALLOW FILTERING;
   ```

2. **Get ICB sectors for a specific date:**
   ```sql
   SELECT * FROM icb_sector WHERE trading_date = '2025-08-07';
   ```

3. **Get foreign trading data with details:**
   ```sql
   SELECT s.*, r.* FROM top_net_foreign_summary s 
   LEFT JOIN net_foreign_records r ON s.id = r.foreign_summary_id 
   WHERE s.date = '2025-08-07';
   ```

## Indexes and Performance

### Primary Keys
- Most tables use UUID primary keys for even distribution
- Composite keys are used for time-series data (e.g., `icb_sector`, `khoi_tu_doanh_records`)
- Detail tables use foreign key + additional fields for composite primary keys

### Query Considerations
- `ALLOW FILTERING` is used for non-primary key queries
- Time-based queries should consider partition key design
- Large result sets should use `LIMIT` clause

## Environment Configuration

### Required Environment Variables
- `CASSANDRA_HOST`: Cassandra host(s) (comma-separated for multiple hosts)
- `CASSANDRA_PORT`: Cassandra port (default: 9042)
- `CASSANDRA_KEYSPACE`: Keyspace name (default: financial_news)

### Connection Settings
- **Protocol Version**: 5
- **Load Balancing**: DCAwareRoundRobinPolicy with local_dc="DC1"
- **Replication**: NetworkTopologyStrategy with DC1: 2 replicas

## Data Types Used

- **UUID**: Unique identifiers
- **TEXT**: String data, article content, URLs
- **TIMESTAMP**: Date and time information
- **DATE**: Date-only information
- **DOUBLE**: Numeric data (prices, percentages, values)
- **INT**: Integer data (counts, rankings)
- **BIGINT**: Large integer values (trading volumes)

## Notes

1. All tables are created with `IF NOT EXISTS` to avoid conflicts
2. The schema supports both simple and complex data structures
3. Normalized design allows for efficient storage and querying of related data
4. Foreign key relationships are maintained through application logic
5. The schema is designed for high-volume financial data ingestion and analysis
