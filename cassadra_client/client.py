from cassandra.cluster import Cluster
from cassandra.policies import DCAwareRoundRobinPolicy
from pydantic import BaseModel, Field, field_validator
from cassadra_client.schema import *
from typing import List, Dict, Any
import json
from datetime import datetime
import os
from dotenv import load_dotenv
from threading import Lock
import logging
import time
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()

class CassandraCluster():
    _instance = None
    _lock = Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(CassandraCluster, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if not self._initialized:
            with self._lock:
                if not self._initialized:
                    # Parse multiple hosts from environment variable
                    hosts_str = os.getenv("CASSANDRA_HOST", "localhost")
                    if "," in hosts_str:
                        self.hosts = [host.strip() for host in hosts_str.split(",")]
                    else:
                        self.hosts = [hosts_str]
                    
                    self.port = int(os.getenv("CASSANDRA_PORT", 9042))
                    self.keyspace = os.getenv("CASSANDRA_KEYSPACE", "financial_news")
                    self.session = None
                    self.cluster = None
                    self._initialized = True

    def connect(self, keyspace: str = None, retries: int = 3, retry_delay: int = 5):
        with self._lock:
            if self.session is None:
                keyspaceToCreate = keyspace if keyspace else self.keyspace
                for attempt in range(retries):
                    try:
                        self.cluster = Cluster(
                            contact_points=self.hosts,
                            port = self.port,
                            protocol_version=5,
                            load_balancing_policy=DCAwareRoundRobinPolicy(
                                local_dc="DC1")
                            )
                        self.session = self.cluster.connect()
                        self.create_keyspace(keyspaceToCreate)
                        self.session.set_keyspace(keyspaceToCreate)
                        self.create_table()
                        logger.info(f"Connected to Cassandra cluster at {self.hosts}:{self.port} with keyspace '{keyspaceToCreate}'")
                        return
                    except Exception as e:
                        logger.error(f"Connection attempt {attempt + 1} failed: {e}")
                        time.sleep(retry_delay)
                raise Exception(
                    "Failed to connect to Cassandra after multiple attempts"
                )

    
    def create_keyspace(self, keyspace=None):
        keyspace_to_create = keyspace if keyspace else self.keyspace
        try:
            self.session.execute(
                f"""
                CREATE KEYSPACE IF NOT EXISTS {keyspace_to_create}
                WITH REPLICATION = {{'class': 'NetworkTopologyStrategy', 'DC1': 2}}
                """
            )
            logger.info(f"Keyspace '{keyspace_to_create}' created or already exists.")
        except Exception as e:
            logger.error(
                f"Failed to create keyspace '{keyspace_to_create}': {e}", exc_info=True
            )
            raise
    
    def create_table(self):
        try:
            self.session.execute(
                f"""
                CREATE TABLE IF NOT EXISTS vietnambiz_news_articles (
                    id UUID PRIMARY KEY,
                    title TEXT,
                    link TEXT,
                    date TIMESTAMP,
                    content TEXT
                )
                """
            )
            self.session.execute(
                """
                CREATE TABLE IF NOT EXISTS vietstock_news_articles (
                    id UUID PRIMARY KEY,
                    title TEXT,
                    link TEXT,
                    date TIMESTAMP,
                    content TEXT,
                    type_content TEXT
                )
                """
            )
            self.session.execute(
                """
                CREATE TABLE IF NOT EXISTS cafef_news_articles (
                    id UUID PRIMARY KEY,
                    title TEXT,
                    symbol TEXT,
                    price DOUBLE,
                    change DOUBLE,
                    percent_change DOUBLE,
                    link TEXT,
                    time TIMESTAMP,
                    html_content TEXT
                )
                """
            )
            self.session.execute(
                """
                CREATE TABLE IF NOT EXISTS icb_sector (
                    trading_date TIMESTAMP,
                    id TEXT,
                    icb_code TEXT,
                    icb_name TEXT,
                    change_percent DOUBLE,
                    PRIMARY KEY (trading_date, icb_code)
                )
                """
            )
            self.session.execute(
                """
                CREATE TABLE IF NOT EXISTS top_net_foreign_summary (
                    id UUID PRIMARY KEY,
                    date TIMESTAMP
                )
                """
            )
            self.session.execute(
                """
                CREATE TABLE IF NOT EXISTS net_foreign_records (
                    foreign_summary_id UUID,
                    record_type TEXT,
                    ticket TEXT,
                    value DOUBLE,
                    rank INT,
                    PRIMARY KEY (foreign_summary_id, record_type, rank)
                )
                """
            )
            self.session.execute(
                """
                CREATE TABLE IF NOT EXISTS top_interested_stock (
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
                )
                """
            )
            # Create Khoi Tu Doanh tables - Including KhoiTuDoanhData and Merge (KhoiTuDoanhRecord, KhoiTuDoanhIndexData)
            self.session.execute(
                """
                CREATE TABLE IF NOT EXISTS khoi_tu_doanh_records (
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
                )
                """
            )
            self.session.execute(
                """
                CREATE TABLE IF NOT EXISTS khoi_tu_doanh_summary (
                    id UUID PRIMARY KEY,
                    source TEXT,
                    period TEXT
                )
                """
            )
            # Create Khoi Ngoai Data table - This table will store the trading volume and value data for Khoi Ngoai - KhoiNgoaiData, TradingVolumeChart and TradingValueChart Schema
            self.session.execute(
                """
                CREATE TABLE IF NOT EXISTS trading_volume_chart (
                    id UUID,
                    date_time TIMESTAMP,
                    value DOUBLE,
                    PRIMARY KEY (id, date_time)
                )
                """
            )
            self.session.execute(
                """
                CREATE TABLE IF NOT EXISTS trading_value_chart (
                    id UUID,
                    date_time TIMESTAMP,
                    value DOUBLE,
                    PRIMARY KEY (id, date_time)
                )
                """
            )
            self.session.execute(
                """
                CREATE TABLE IF NOT EXISTS khoi_ngoai_data (
                    id UUID PRIMARY KEY,
                    index_name TEXT,   
                    period TEXT
                )
                """
            )
            # Create Khoi Ngoai Index Data table - This table will store the trading volume and value data for Khoi Ngoai - KhoiNgoaiIndexData Schema
            self.session.execute(
                """
                CREATE TABLE IF NOT EXISTS exchange_index (
                    id UUID PRIMARY KEY,
                    latest_value TEXT, 
                    exchange TEXT,
                    index_id TEXT,
                    index_value DOUBLE,
                    prev_index_value DOUBLE,
                    time TEXT, -- ISO TIMESTAMP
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
                    time_maker TEXT, -- ISO TIMESTAMP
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
                """
            )
            # Create Index Fluctuation table - This table will store the fluctuation data for each index
            self.session.execute(
                """
                CREATE TABLE IF NOT EXISTS index_fluctuation_records (
                    id UUID,
                    ticket TEXT,
                    index_affect DOUBLE,
                    index_name TEXT,
                    PRIMARY KEY (id, ticket)
                )
                """
            )
            self.session.execute(
                """
                CREATE TABLE IF NOT EXISTS index_fluctuation_data (
                    id UUID PRIMARY KEY,
                    index_name TEXT
                )
                """
            )
            # Create Symbol Information table - This table will store symbol information such as price, change percent, and change
            self.session.execute(
                """
                CREATE TABLE IF NOT EXISTS symbol_information (
                    news_id UUID,
                    symbol TEXT,
                    price DOUBLE,
                    change_percent DOUBLE,
                    change DOUBLE,
                    PRIMARY KEY (news_id, symbol)
                )
                """
            )
            # create Top News table collect from https://fwt.fialda.com/news/
            self.session.execute(
                """
                CREATE TABLE IF NOT EXISTS top_news_with_date (
                    id UUID PRIMARY KEY,
                    title TEXT,
                    short_description TEXT,
                    source TEXT,
                    time TIMESTAMP,
                    url TEXT,
                    image TEXT,
                    html_content TEXT
                )
                """
            )
            logger.info("Tables created successfully.")
        except Exception as e:
            logger.error(f"Failed to create tables: {e}", exc_info=True)
            raise

    # Insert functions for each table
    def insert_vietnambiz_news_article(self, article: vietnambizNewsArticle):
        """Insert a vietnambiz news article"""
        try:
            import uuid
            article_id = uuid.uuid4()
            self.session.execute(
                """
                INSERT INTO vietnambiz_news_articles (id, title, link, date, content)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (article_id, article.title, article.link, article.date, article.content)
            )
            logger.info(f"Inserted vietnambiz article: {article.title}")
            return article_id
        except Exception as e:
            logger.error(f"Failed to insert vietnambiz article: {e}")
            raise

    def insert_vietstock_news_article(self, article: vietstockNewsArticle):
        """Insert a vietstock news article"""
        try:
            import uuid
            article_id = uuid.uuid4()
            self.session.execute(
                """
                INSERT INTO vietstock_news_articles (id, title, link, date, content, type_content)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (article_id, article.title, article.link, article.date, article.content, article.type_content)
            )
            logger.info(f"Inserted vietstock article: {article.title}")
            return article_id
        except Exception as e:
            logger.error(f"Failed to insert vietstock article: {e}")
            raise

    def insert_cafef_news_article(self, article: cafefNewsArticle):
        """Insert a cafef news article"""
        try:
            import uuid
            article_id = uuid.uuid4()
            self.session.execute(
                """
                INSERT INTO cafef_news_articles (id, title, symbol, price, change, percent_change, link, time, html_content)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (article_id, article.title, article.symbol, article.price, article.change, 
                 article.percent_change, article.link, article.time, article.html_content)
            )
            logger.info(f"Inserted cafef article: {article.title}")
            return article_id
        except Exception as e:
            logger.error(f"Failed to insert cafef article: {e}")
            raise

    def insert_icb_sector(self, sector: icbSector):
        """Insert ICB sector data"""
        try:
            self.session.execute(
                """
                INSERT INTO icb_sector (trading_date, id, icb_code, icb_name, change_percent)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (sector.trading_date.date(), str(sector.id), sector.icb_code, sector.icb_name, sector.change_percent)
            )
            logger.info(f"Inserted ICB sector: {sector.icb_name}")
        except Exception as e:
            logger.error(f"Failed to insert ICB sector: {e}")
            raise

    def insert_top_net_foreign(self, data: topNetForeign):
        """Insert top net foreign data with normalized structure"""
        try:
            import uuid
            summary_id = uuid.uuid4()
            
            # Insert summary record
            self.session.execute(
                """
                INSERT INTO top_net_foreign_summary (id, date)
                VALUES (%s, %s)
                """,
                (summary_id, data.date.date())
            )
            
            # Insert top buy records
            for rank, record in enumerate(data.top_buy, 1):
                self.session.execute(
                    """
                    INSERT INTO net_foreign_records (foreign_summary_id, record_type, ticket, value, rank)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (summary_id, "buy", record.text, record.value, rank)
                )
            
            # Insert top sell records
            for rank, record in enumerate(data.top_sell, 1):
                self.session.execute(
                    """
                    INSERT INTO net_foreign_records (foreign_summary_id, record_type, ticket, value, rank)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (summary_id, "sell", record.text, record.value, rank)
                )
            
            logger.info(f"Inserted top net foreign data for {data.date}")
            return summary_id
        except Exception as e:
            logger.error(f"Failed to insert top net foreign data: {e}")
            raise

    def insert_top_interested_stock(self, stock: topInterestedStocks):
        """Insert top interested stock"""
        try:
            import uuid
            stock_id = uuid.uuid4()
            self.session.execute(
                """
                INSERT INTO top_interested_stock (id, symbol, exchange, change_percent_1w, change_percent_1m, 
                                                 change_percent_3m, change_percent_6m, change_percent_1y, 
                                                 change_percent_52w, eps_ttm, rs_52w, pe)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (stock_id, stock.symbol, stock.exchange, stock.changePercent1W, stock.changePercent1M,
                 stock.changePercent3M, stock.changePercent6M, stock.changePercent1Y, stock.changePercent52W,
                 stock.eps_TTM, stock.rS52W, stock.pe)
            )
            logger.info(f"Inserted interested stock: {stock.symbol}")
            return stock_id
        except Exception as e:
            logger.error(f"Failed to insert interested stock: {e}")
            raise

    def insert_khoi_tu_doanh_data(self, data: KhoiTuDoanhData):
        """Insert khoi tu doanh data with normalized structure"""
        try:
            import uuid
            summary_id = uuid.uuid4()
            
            # Insert summary record
            self.session.execute(
                """
                INSERT INTO khoi_tu_doanh_summary (id, source, period)
                VALUES (%s, %s, %s)
                """,
                (summary_id, data.source, data.period)
            )
            
            # Insert records for each index
            for index_data in data.data:
                for record in index_data.data:
                    self.session.execute(
                        """
                        INSERT INTO khoi_tu_doanh_records (summary_id, index_name, trading_time, 
                                                         tu_doanh_mua_rong_thoa_thuan, tu_doanh_mua_rong_khop_lenh,
                                                         tu_doanh_mua_rong_total, tu_doanh_tt_buy, tu_doanh_tt_sell,
                                                         tu_doanh_tt_buy_vol, tu_doanh_tt_sell_vol, tu_doanh_kl_buy,
                                                         tu_doanh_kl_sell, tu_doanh_kl_buy_vol, tu_doanh_kl_sell_vol)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """,
                        (summary_id, index_data.indexName, record.tradingTime,
                         record.tuDoanh_MuaRong_ThoaThuan, record.tuDoanh_MuaRong_KhopLenh, record.tuDoanh_MuaRong_Total,
                         record.tuDoanh_TT_Buy, record.tuDoanh_TT_Sell, record.tuDoanh_TT_BuyVol, record.tuDoanh_TT_SellVol,
                         record.tuDoanh_KL_Buy, record.tuDoanh_KL_Sell, record.tuDoanh_KL_BuyVol, record.tuDoanh_KL_SellVol)
                    )
            
            logger.info(f"Inserted khoi tu doanh data: {data.source} - {data.period}")
            return summary_id
        except Exception as e:
            logger.error(f"Failed to insert khoi tu doanh data: {e}")
            raise

    def insert_khoi_ngoai_data(self, data: KhoiNgoaiData):
        """Insert khoi ngoai data with normalized structure"""
        try:
            import uuid
            data_id = uuid.uuid4()
            
            # Insert main data record
            self.session.execute(
                """
                INSERT INTO khoi_ngoai_data (id, index_name, period)
                VALUES (%s, %s, %s)
                """,
                (data_id, data.indexName, data.period)
            )
            
            # Insert trading data based on type
            for item in data.data:
                if isinstance(item, TradingVolumeChart):
                    self.session.execute(
                        """
                        INSERT INTO trading_volume_chart (id, date_time, value)
                        VALUES (%s, %s, %s)
                        """,
                        (data_id, item.dateTime, item.value)
                    )
                elif isinstance(item, TradingValueChart):
                    self.session.execute(
                        """
                        INSERT INTO trading_value_chart (id, date_time, value)
                        VALUES (%s, %s, %s)
                        """,
                        (data_id, item.dateTime, item.value)
                    )
            
            logger.info(f"Inserted khoi ngoai data: {data.indexName} - {data.period}")
            return data_id
        except Exception as e:
            logger.error(f"Failed to insert khoi ngoai data: {e}")
            raise

    def insert_exchange_index(self, index: exchangeIndex):
        """Insert exchange index data"""
        try:
            import uuid
            index_id = uuid.uuid4()
            latest_value_str = json.dumps(index.latestValue) if index.latestValue else "[]"
            
            self.session.execute(
                """
                INSERT INTO exchange_index (id, latest_value, exchange, index_id, index_value, prev_index_value,
                                          time, advances, all_qty, all_value, ceiling, chart_high, chart_low,
                                          declines, first_m1_seq, floor, last_m1_seq, nochanges, time_maker,
                                          total_qtty, total_qtty_pt, total_value, total_value_pt, change,
                                          change_percent, chart_open, label, exchange_label)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (index_id, latest_value_str, index.exchange, index.indexId, index.indexValue, index.prevIndexValue,
                 str(index.time), index.advances, index.allQty, index.allValue, index.ceiling, index.chartHigh,
                 index.chartLow, index.declines, index.firstM1Seq, index.floor, index.lastM1Seq, index.nochanges,
                 str(index.timeMaker), index.totalQtty, index.totalQttyPT, index.totalValue, index.totalValuePT,
                 index.change, index.changePercent, index.chartOpen, index.label, index.exchangeLabel)
            )
            logger.info(f"Inserted exchange index: {index.label}")
            return index_id
        except Exception as e:
            logger.error(f"Failed to insert exchange index: {e}")
            raise

    def insert_index_fluctuation_data(self, data: indexFluctuationData):
        """Insert index fluctuation data with normalized structure"""
        try:
            import uuid
            data_id = uuid.uuid4()
            
            # Insert main data record
            self.session.execute(
                """
                INSERT INTO index_fluctuation_data (id, index_name)
                VALUES (%s, %s)
                """,
                (data_id, data.index_name)
            )
            
            # Insert fluctuation records
            for record in data.data:
                self.session.execute(
                    """
                    INSERT INTO index_fluctuation_records (id, ticket, index_affect, index_name)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (data_id, record.ticker, record.index_affect, record.index)
                )
            
            logger.info(f"Inserted index fluctuation data: {data.index_name}")
            return data_id
        except Exception as e:
            logger.error(f"Failed to insert index fluctuation data: {e}")
            raise

    def insert_top_news_with_date(self, news: topNewsWithDate):
        """Insert top news with date and related symbols"""
        try:
            import uuid
            news_id = uuid.uuid4()
            
            # Insert main news record
            self.session.execute(
                """
                INSERT INTO top_news_with_date (id, title, short_description, source, time, url, image, html_content)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (news_id, news.title, news.short_description, news.source, news.time, news.url, news.image, news.html_content)
            )
            
            # Insert related symbols
            for symbol in news.symbols:
                self.session.execute(
                    """
                    INSERT INTO symbol_information (news_id, symbol, price, change_percent, change)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (news_id, symbol.symbol, symbol.price, symbol.changePercent, symbol.change)
                )
            
            logger.info(f"Inserted top news: {news.title}")
            return news_id
        except Exception as e:
            logger.error(f"Failed to insert top news: {e}")
            raise

    # Select functions for each table
    def get_vietnambiz_news_articles(self, limit: int = None, title_filter: str = None):
        """Get vietnambiz news articles with optional filtering"""
        try:
            query = f"SELECT * FROM {self.keyspace}.vietnambiz_news_articles"
            params = []
            
            if title_filter:
                query += " WHERE title LIKE %s ALLOW FILTERING"
                params.append(f"%{title_filter}%")
            
            if limit:
                query += f" LIMIT {limit}"
            
            rows = self.session.execute(query, params)
            articles = []
            for row in rows:
                # Convert Cassandra Date to Python datetime
                date_datetime = datetime.combine(row.date, datetime.min.time())
                
                articles.append(vietnambizNewsArticle(
                    title=row.title,
                    link=row.link,
                    date=date_datetime,
                    content=row.content
                ))
            
            logger.info(f"Retrieved {len(articles)} vietnambiz articles")
            return articles
        except Exception as e:
            logger.error(f"Failed to get vietnambiz articles: {e}")
            raise

    def get_vietstock_news_articles(self, limit: int = None, type_content: str = None):
        """Get vietstock news articles with optional filtering"""
        try:
            query = f"SELECT * FROM {self.keyspace}.vietstock_news_articles"
            params = []
            
            if type_content:
                query += " WHERE type_content = %s ALLOW FILTERING"
                params.append(type_content)
            
            if limit:
                query += f" LIMIT {limit}"
            
            rows = self.session.execute(query, params)
            articles = []
            for row in rows:
                articles.append(vietstockNewsArticle(
                    title=row.title,
                    link=row.link,
                    date=row.date,
                    content=row.content,
                    type_content=row.type_content
                ))
            
            logger.info(f"Retrieved {len(articles)} vietstock articles")
            return articles
        except Exception as e:
            logger.error(f"Failed to get vietstock articles: {e}")
            raise

    def get_cafef_news_articles(self, limit: int = None, symbol: str = None):
        """Get cafef news articles with optional symbol filtering"""
        try:
            query = f"SELECT * FROM {self.keyspace}.cafef_news_articles"
            params = []
            
            if symbol:
                query += " WHERE symbol = %s ALLOW FILTERING"
                params.append(symbol)
            
            if limit:
                query += f" LIMIT {limit}"
            
            rows = self.session.execute(query, params)
            articles = []
            for row in rows:
                articles.append(cafefNewsArticle(
                    title=row.title,
                    symbol=row.symbol,
                    price=row.price,
                    change=row.change,
                    percent_change=row.percent_change,
                    link=row.link,
                    time=row.time,
                    html_content=row.html_content
                ))
            
            logger.info(f"Retrieved {len(articles)} cafef articles")
            return articles
        except Exception as e:
            logger.error(f"Failed to get cafef articles: {e}")
            raise

    def get_icb_sectors(self, trading_date=None, limit: int = None):
        """Get ICB sector data with optional date filtering"""
        try:
            query = f"SELECT * FROM {self.keyspace}.icb_sector"
            params = []
            
            if trading_date:
                query += " WHERE trading_date = %s"
                params.append(trading_date)
            
            if limit:
                query += f" LIMIT {limit}"
            
            rows = self.session.execute(query, params)
            sectors = []
            for row in rows:
                sectors.append(icbSector(
                    trading_date=row.trading_date,
                    id=row.id,
                    icb_code=row.icb_code,
                    icb_name=row.icb_name,
                    change_percent=row.change_percent
                ))
            
            logger.info(f"Retrieved {len(sectors)} ICB sectors")
            return sectors
        except Exception as e:
            logger.error(f"Failed to get ICB sectors: {e}")
            raise

    def get_top_net_foreign(self, date=None, limit: int = None):
        """Get top net foreign data with normalized structure"""
        try:
            # First get the summary data
            summary_query = f"SELECT * FROM {self.keyspace}.top_net_foreign_summary"
            params = []
            
            if date:
                summary_query += " WHERE date = %s"
                params.append(date)
            
            if limit:
                summary_query += f" LIMIT {limit}"
            
            summary_rows = self.session.execute(summary_query, params)
            
            result = []
            for summary_row in summary_rows:
                # Get related records for each summary
                records_query = f"SELECT * FROM {self.keyspace}.net_foreign_records WHERE foreign_summary_id = %s"
                record_rows = self.session.execute(records_query, [summary_row.id])
                
                # Separate buy and sell records
                top_buy = []
                top_sell = []
                
                for record_row in record_rows:
                    if record_row.record_type == 'buy':
                        top_buy.append(netForeignRecord(
                            text=record_row.ticket,
                            value=record_row.value
                        ))
                    elif record_row.record_type == 'sell':
                        top_sell.append(netForeignRecord(
                            text=record_row.ticket,
                            value=record_row.value
                        ))
                
                # Create the main data object
                result.append(topNetForeign(
                    date=summary_row.date,
                    top_buy=top_buy,
                    top_sell=top_sell
                ))
            
            logger.info(f"Retrieved {len(result)} top net foreign records")
            return result
        except Exception as e:
            logger.error(f"Failed to get top net foreign data: {e}")
            raise

    def get_top_interested_stocks(self, limit: int = None, exchange: str = None):
        """Get top interested stocks with optional exchange filtering"""
        try:
            query = f"SELECT * FROM {self.keyspace}.top_interested_stock"
            params = []
            
            if exchange:
                query += " WHERE exchange = %s ALLOW FILTERING"
                params.append(exchange)
            
            if limit:
                query += f" LIMIT {limit}"
            
            rows = self.session.execute(query, params)
            stocks = []
            for row in rows:
                stocks.append(topInterestedStocks(
                    symbol=row.symbol,
                    exchange=row.exchange,
                    changePercent1W=row.change_percent_1w,
                    changePercent1M=row.change_percent_1m,
                    changePercent3M=row.change_percent_3m,
                    changePercent6M=row.change_percent_6m,
                    changePercent1Y=row.change_percent_1y,
                    changePercent52W=row.change_percent_52w,
                    eps_TTM=row.eps_ttm,
                    rS52W=row.rs_52w,
                    pe=row.pe
                ))
            
            logger.info(f"Retrieved {len(stocks)} interested stocks")
            return stocks
        except Exception as e:
            logger.error(f"Failed to get interested stocks: {e}")
            raise

    def get_khoi_tu_doanh_data(self, source: str = None, period: str = None, limit: int = None):
        """Get khoi tu doanh data with normalized structure"""
        try:
            # First get the summary data
            summary_query = f"SELECT * FROM {self.keyspace}.khoi_tu_doanh_summary"
            params = []
            where_conditions = []
            
            if source:
                where_conditions.append("source = %s")
                params.append(source)
            
            if period:
                where_conditions.append("period = %s")
                params.append(period)
            
            if where_conditions:
                summary_query += " WHERE " + " AND ".join(where_conditions) + " ALLOW FILTERING"
            
            if limit:
                summary_query += f" LIMIT {limit}"
            
            summary_rows = self.session.execute(summary_query, params)
            
            result = []
            for summary_row in summary_rows:
                # Get related records for each summary
                records_query = f"SELECT * FROM {self.keyspace}.khoi_tu_doanh_records WHERE summary_id = %s"
                record_rows = self.session.execute(records_query, [summary_row.id])
                
                # Group records by index_name
                indexes = {}
                for record_row in record_rows:
                    if record_row.index_name not in indexes:
                        indexes[record_row.index_name] = []
                    
                    indexes[record_row.index_name].append(KhoiTuDoanhRecord(
                        tradingTime=record_row.trading_time,
                        tuDoanh_MuaRong_ThoaThuan=record_row.tu_doanh_mua_rong_thoa_thuan,
                        tuDoanh_MuaRong_KhopLenh=record_row.tu_doanh_mua_rong_khop_lenh,
                        tuDoanh_MuaRong_Total=record_row.tu_doanh_mua_rong_total,
                        tuDoanh_TT_Buy=record_row.tu_doanh_tt_buy,
                        tuDoanh_TT_Sell=record_row.tu_doanh_tt_sell,
                        tuDoanh_TT_BuyVol=record_row.tu_doanh_tt_buy_vol,
                        tuDoanh_TT_SellVol=record_row.tu_doanh_tt_sell_vol,
                        tuDoanh_KL_Buy=record_row.tu_doanh_kl_buy,
                        tuDoanh_KL_Sell=record_row.tu_doanh_kl_sell,
                        tuDoanh_KL_BuyVol=record_row.tu_doanh_kl_buy_vol,
                        tuDoanh_KL_SellVol=record_row.tu_doanh_kl_sell_vol
                    ))
                
                # Create index data objects
                index_data = []
                for index_name, records in indexes.items():
                    index_data.append(KhoiTuDoanhIndexData(
                        indexName=index_name,
                        data=records
                    ))
                
                # Create the main data object
                result.append(KhoiTuDoanhData(
                    source=summary_row.source,
                    period=summary_row.period,
                    data=index_data
                ))
            
            logger.info(f"Retrieved {len(result)} khoi tu doanh records")
            return result
        except Exception as e:
            logger.error(f"Failed to get khoi tu doanh data: {e}")
            raise

    def get_khoi_ngoai_data(self, 
                            index_name: str = None,
                            period: str = None,
                            limit: int = None):
        
        """Get khoi ngoai data with normalized structure"""
        try:
            # First get the main data
            main_query = f"SELECT * FROM {self.keyspace}.khoi_ngoai_data"
            params = []
            where_conditions = []
            
            if index_name:
                where_conditions.append("index_name = %s")
                params.append(index_name)
            
            if period:
                where_conditions.append("period = %s")
                params.append(period)
            
            if where_conditions:
                main_query += " WHERE " + " AND ".join(where_conditions) + " ALLOW FILTERING"
            
            if limit:
                main_query += f" LIMIT {limit}"
            
            main_rows = self.session.execute(main_query, params)
            
            result = []
            for main_row in main_rows:
                # Get volume chart data
                volume_query = f"SELECT * FROM {self.keyspace}.trading_volume_chart WHERE id = %s"
                volume_rows = self.session.execute(volume_query, [main_row.id])
                
                # Get value chart data
                value_query = f"SELECT * FROM {self.keyspace}.trading_value_chart WHERE id = %s"
                value_rows = self.session.execute(value_query, [main_row.id])
                
                # Build combined data list
                combined_data = []
                
                for volume_row in volume_rows:
                    combined_data.append(TradingVolumeChart(
                        dateTime=volume_row.date_time,
                        value=volume_row.value
                    ))
                
                for value_row in value_rows:
                    combined_data.append(TradingValueChart(
                        dateTime=value_row.date_time,
                        value=value_row.value
                    ))
                
                # Create the main data object
                result.append(KhoiNgoaiData(
                    indexName=main_row.index_name,
                    period=main_row.period,
                    data=combined_data
                ))
            
            logger.info(f"Retrieved {len(result)} khoi ngoai data records")
            return result
        except Exception as e:
            logger.error(f"Failed to get khoi ngoai data: {e}")
            raise

    def get_exchange_indexes(self, exchange: str = None, limit: int = None):
        """Get exchange index data with optional exchange filtering"""
        try:
            query = f"SELECT * FROM {self.keyspace}.exchange_index"
            params = []
            
            if exchange:
                query += " WHERE exchange = %s ALLOW FILTERING"
                params.append(exchange)
            
            if limit:
                query += f" LIMIT {limit}"
            
            rows = self.session.execute(query, params)
            indexes = []
            for row in rows:
                latest_value = json.loads(row.latest_value) if row.latest_value else []
                indexes.append(exchangeIndex(
                    latestValue=latest_value,
                    exchange=row.exchange,
                    indexId=row.index_id,
                    indexValue=row.index_value,
                    prevIndexValue=row.prev_index_value,
                    time=row.time,
                    advances=row.advances,
                    allQty=row.all_qty,
                    allValue=row.all_value,
                    ceiling=row.ceiling,
                    chartHigh=row.chart_high,
                    chartLow=row.chart_low,
                    declines=row.declines,
                    firstM1Seq=row.first_m1_seq,
                    floor=row.floor,
                    lastM1Seq=row.last_m1_seq,
                    nochanges=row.nochanges,
                    timeMaker=row.time_maker,
                    totalQtty=row.total_qtty,
                    totalQttyPT=row.total_qtty_pt,
                    totalValue=row.total_value,
                    totalValuePT=row.total_value_pt,
                    change=row.change,
                    changePercent=row.change_percent,
                    chartOpen=row.chart_open,
                    label=row.label,
                    exchangeLabel=row.exchange_label
                ))
            
            logger.info(f"Retrieved {len(indexes)} exchange indexes")
            return indexes
        except Exception as e:
            logger.error(f"Failed to get exchange indexes: {e}")
            raise

    def get_index_fluctuation_data(self,
                               index_name: str = None, 
                               limit: int = None
                            ):
        """Get index fluctuation data with normalized structure"""
        try:
            # First get the main data
            main_query = f"SELECT * FROM {self.keyspace}.index_fluctuation_data"
            params = []
            
            if index_name:
                main_query += " WHERE index_name = %s"
                params.append(index_name)
            
            if limit:
                main_query += f" LIMIT {limit}"
            
            main_rows = self.session.execute(main_query, params)
            
            result = []
            for main_row in main_rows:
                # Get related records for each main record
                records_query = f"SELECT * FROM {self.keyspace}.index_fluctuation_records WHERE id = %s"
                record_rows = self.session.execute(records_query, [main_row.id])
                
                # Build the records list
                records = []
                for record_row in record_rows:
                    records.append(indexFluctuation(
                        ticker=record_row.ticket,
                        index_affect=record_row.index_affect,
                        index=record_row.index_name
                    ))
                
                # Create the main data object
                result.append(indexFluctuationData(
                    index_name=main_row.index_name,
                    data=records
                ))
            
            logger.info(f"Retrieved {len(result)} index fluctuation data records")
            return result
        except Exception as e:
            logger.error(f"Failed to get index fluctuation data: {e}")
            raise

    def get_top_news_with_date(self,
                               date_from=None,
                               date_to=None,
                               source: str = None,
                               limit: int = None
                            ):
        """Get top news with date and related symbols"""
        try:
            # First get the news data
            news_query = f"SELECT * FROM {self.keyspace}.top_news_with_date"
            params = []
            where_conditions = []
            
            if date_from:
                where_conditions.append("time >= %s")
                params.append(date_from)
            
            if date_to:
                where_conditions.append("time <= %s")
                params.append(date_to)
            
            if source:
                where_conditions.append("source = %s")
                params.append(source)
            
            if where_conditions:
                news_query += " WHERE " + " AND ".join(where_conditions) + " ALLOW FILTERING"
            
            if limit:
                news_query += f" LIMIT {limit}"
            
            news_rows = self.session.execute(news_query, params)
            
            result = []
            for news_row in news_rows:
                # Get related symbols for each news
                symbols_query = f"SELECT * FROM {self.keyspace}.symbol_information WHERE news_id = %s"
                symbol_rows = self.session.execute(symbols_query, [news_row.id])
                
                # Build symbols list
                symbols = []
                for symbol_row in symbol_rows:
                    symbols.append(symbolInformation(
                        symbol=symbol_row.symbol,
                        price=symbol_row.price,
                        changePercent=symbol_row.change_percent,
                        change=symbol_row.change
                    ))
                
                # Create the main news object
                result.append(topNewsWithDate(
                    title=news_row.title,
                    short_description=news_row.short_description,
                    source=news_row.source,
                    time=news_row.time,
                    url=news_row.url,
                    image=news_row.image,
                    symbols=symbols,
                    html_content=news_row.html_content
                ))
            
            logger.info(f"Retrieved {len(result)} top news records")
            return result
        except Exception as e:
            logger.error(f"Failed to get top news with date: {e}")
            raise

    def get_symbol_information_by_news(self,
                                       news_id: str = None
                                    ):
        """Get symbol information for a specific news article"""
        try:
            import uuid
            
            if news_id and news_id.strip():  # Check if news_id is provided and not empty
                query = f"SELECT * FROM {self.keyspace}.symbol_information WHERE news_id = %s"
                rows = self.session.execute(query, [uuid.UUID(news_id)])
                log_message = f"Retrieved symbols for news {news_id}"
            else:
                query = f"SELECT * FROM {self.keyspace}.symbol_information"
                rows = self.session.execute(query)
                log_message = "Retrieved all symbols"
            
            symbols = []
            for row in rows:
                symbols.append(symbolInformation(
                    symbol=row.symbol,
                    price=row.price,
                    changePercent=row.change_percent,
                    change=row.change
                ))
            
            logger.info(f"{log_message}: {len(symbols)} symbols found")
            return symbols
        except ValueError as e:
            logger.error(f"Invalid UUID format for news_id '{news_id}': {e}")
            raise ValueError(f"Invalid news_id format. Expected UUID, got: {news_id}")
        except Exception as e:
            logger.error(f"Failed to get symbol information: {e}")
            raise
    


    
