# cassadra_client/api_integration.py
from cassadra_client.client import CassandraCluster
from cassadra_client.schema import *
from typing import List, Dict, Any
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

def clean_percent_data(value):
    """Helper function to clean and convert percentage string to float"""
    if value is None:
        return 0.0
    
    if isinstance(value, (int, float)):
        return float(value)
    
    if isinstance(value, str):
        # Remove percentage sign and whitespace
        cleaned = value.strip().replace('%', '').replace(',', '')
        
        # Handle empty string
        if not cleaned or cleaned == '' or cleaned == '-':
            return 0.0
        
        try:
            return float(cleaned)
        except ValueError as e:
            logger.warning(f"Could not convert '{value}' to float: {e}")
            return 0.0
    
    logger.warning(f"Unexpected type for percentage data: {type(value)} - {value}")
    return 0.0

def clean_numeric_data(value):
    """Helper function to clean and convert numeric string to float"""
    if value is None:
        return 0.0
    
    if isinstance(value, (int, float)):
        return float(value)
    
    if isinstance(value, str):
        # Remove common formatting characters
        cleaned = value.strip().replace(',', '').replace(' ', '')
        
        # Handle empty string or dash
        if not cleaned or cleaned == '' or cleaned == '-' or cleaned == 'N/A':
            return 0.0
        
        # Handle percentage in numeric fields
        if cleaned.endswith('%'):
            cleaned = cleaned.replace('%', '')
        
        try:
            return float(cleaned)
        except ValueError as e:
            logger.warning(f"Could not convert '{value}' to float: {e}")
            return 0.0
    
    logger.warning(f"Unexpected type for numeric data: {type(value)} - {value}")
    return 0.0



def parse_datetime_flexible(date_value):
    """Helper function to parse datetime from various formats"""
    if date_value is None:
        logger.warning("Received None date value")
        return None
    
    if isinstance(date_value, datetime):
        return date_value
    
    if isinstance(date_value, str):
        logger.debug(f"Parsing datetime string: '{date_value}'")
        
        # Try ISO format first (with T)
        if "T" in date_value:
            try:
                # Handle timezone suffixes
                clean_date = date_value.replace("Z", "+00:00") if date_value.endswith("Z") else date_value
                result = datetime.fromisoformat(clean_date)
                logger.debug(f"Successfully parsed ISO format: {result}")
                return result
            except ValueError as e:
                logger.warning(f"Failed to parse ISO format '{date_value}': {e}")
                
                # Fallback: try manual parsing patterns
                patterns = [
                    "%Y-%m-%dT%H:%M:%S.%f",    # 2025-08-07T11:47:10.757995
                    "%Y-%m-%dT%H:%M:%S",       # 2025-08-07T11:47:10
                    "%Y-%m-%dT%H:%M",          # 2025-08-07T11:47
                ]
                
                for pattern in patterns:
                    try:
                        result = datetime.strptime(date_value, pattern)
                        logger.debug(f"Successfully parsed with pattern '{pattern}': {result}")
                        return result
                    except ValueError:
                        continue
        else:
            # Try space-separated formats
            patterns = [
                "%Y-%m-%d %H:%M:%S.%f",    # 2025-08-07 11:47:10.757995
                "%Y-%m-%d %H:%M:%S",       # 2025-08-07 11:47:10
                "%Y-%m-%d %H:%M",          # 2025-08-07 11:47
                "%Y-%m-%d",                # 2025-08-07
            ]
            
            for pattern in patterns:
                try:
                    result = datetime.strptime(date_value, pattern)
                    logger.debug(f"Successfully parsed with pattern '{pattern}': {result}")
                    return result
                except ValueError:
                    continue
    
    error_msg = f"Unable to parse datetime: '{date_value}' (type: {type(date_value)})"
    logger.error(error_msg)
    raise ValueError(error_msg)


class APIDataInserter:
    def __init__(self):
        self.cassandra_client = CassandraCluster()
        self.cassandra_client.connect()

    def process_vietnambiz_data(self, api_response: Dict[str, Any]):
        """Process and insert vietnambiz news data from /vietnambiz endpoint"""
        try:
            articles = api_response.get("articles", [])
            inserted_count = 0
            
            for article_data in articles:
                # Create Pydantic model from API response
                article = vietnambizNewsArticle(
                    title=article_data.get("title"),
                    link=article_data.get("link"),
                    date=parse_datetime_flexible(article_data.get("date")),
                    content=article_data.get("content")
                )
                # Insert into Cassandra
                article_id = self.cassandra_client.insert_vietnambiz_news_article(article)
                inserted_count += 1
                
            logger.info(f"Inserted {inserted_count} vietnambiz articles")
            return inserted_count
            
        except Exception as e:
            logger.error(f"Failed to process vietnambiz data: {e}")
            raise

    def process_vietstock_data(self, api_response: Dict[str, Any]):
        """Process and insert vietstock news data from /vietstock endpoint"""
        try:
            articles = api_response.get("articles", [])
            inserted_count = 0
            
            for article_data in articles:
                article = vietstockNewsArticle(
                    type_content=article_data.get("type_content"),
                    title=article_data.get("title"),
                    link=article_data.get("link"),
                    date=parse_datetime_flexible(article_data.get("time")),
                    content=article_data.get("content")
                )
                
                article_id = self.cassandra_client.insert_vietstock_news_article(article)
                inserted_count += 1
                
            logger.info(f"Inserted {inserted_count} vietstock articles")
            return inserted_count
            
        except Exception as e:
            logger.error(f"Failed to process vietstock data: {e}")
            raise

    def process_cafef_data(self, api_response: Dict[str, Any]):
        """Process and insert cafef news data from /cafef endpoint"""
        try:
            articles = api_response.get("articles", [])
            inserted_count = 0
            skipped_count = 0
            
            logger.info(f"Processing {len(articles)} cafef articles")
            
            for i, article_data in enumerate(articles):
                try:
                    # Validate required fields
                    title = article_data.get("title")
                    symbol = article_data.get("symbol")
                    link = article_data.get("link")
                    time_raw = article_data.get("time")
                    html_content = article_data.get("html_content")
                    
                    logger.debug(f"Processing cafef article {i+1}: title='{title[:50] if title else None}...', symbol='{symbol}'")
                    
                    # Clean numeric fields with proper handling - USE clean_numeric_data instead of float()
                    price_raw = article_data.get("price")
                    change_raw = article_data.get("change") 
                    percent_change_raw = article_data.get("percent_change")
                    
                    logger.debug(f"Raw data for article {i+1}: price='{price_raw}', change='{change_raw}', percent_change='{percent_change_raw}'")
                    
                    # Use cleaning functions instead of direct float() conversion
                    price = clean_numeric_data(price_raw)
                    change = clean_numeric_data(change_raw)
                    percent_change = clean_percent_data(percent_change_raw)
                    
                    logger.debug(f"Cleaned data for article {i+1}: price={price}, change={change}, percent_change={percent_change}")
                    
                    # Parse time
                    parsed_time = None
                    if time_raw:
                        try:
                            parsed_time = parse_datetime_flexible(time_raw)
                        except Exception as time_error:
                            logger.warning(f"Failed to parse time for cafef article {i+1}: {time_error}")
                            parsed_time = datetime.now()  # Use current time as fallback
                    else:
                        parsed_time = datetime.now()
                    
                    # Create article object
                    article = cafefNewsArticle(
                        title=title or "",
                        symbol=symbol or "",
                        price=price,
                        change=change,
                        percent_change=percent_change,
                        link=link or "",
                        time=parsed_time,
                        html_content=html_content or ""
                    )
                    
                    article_id = self.cassandra_client.insert_cafef_news_article(article)
                    inserted_count += 1
                    logger.debug(f"Successfully inserted cafef article {i+1}: {article_id}")
                    
                except Exception as e:
                    logger.error(f"Failed to process individual cafef article {i+1}: {e}", exc_info=True)
                    logger.error(f"Article data: {article_data}")
                    skipped_count += 1
                    continue
                    
            logger.info(f"Cafef processing complete: {inserted_count} inserted, {skipped_count} skipped out of {len(articles)} total")
            return inserted_count
            
        except Exception as e:
            logger.error(f"Failed to process cafef data: {e}", exc_info=True)
            raise


    def process_top_sectors_data(self, api_response: Dict[str, Any]):
        """Process and insert top sectors data from /top_sectors endpoint"""
        try:
            sectors_data = api_response.get("data", [])
            inserted_count = 0
            skipped_count = 0
            
            logger.info(f"Processing {len(sectors_data)} sectors")
            
            for i, sector_data in enumerate(sectors_data):
                try:
                    # Clean and validate data
                    sector_id = sector_data.get("id")
                    icb_code = sector_data.get("icbCode")
                    icb_name = sector_data.get("icbName")
                    change_percent_raw = sector_data.get("changePercent")
                    trading_date_raw = sector_data.get("tradingDate")
                    
                    if not sector_id or not icb_code:
                        logger.warning(f"Skipping sector {i+1} with missing required data: id={sector_id}, icbCode={icb_code}")
                        skipped_count += 1
                        continue
                    
                    # Clean numeric data - USE clean_percent_data instead of float()
                    change_percent = clean_percent_data(change_percent_raw)
                    
                    # Parse trading date
                    trading_date = None
                    if trading_date_raw:
                        try:
                            trading_date = parse_datetime_flexible(trading_date_raw)
                        except Exception as date_error:
                            logger.warning(f"Failed to parse trading date for sector {i+1}: {date_error}")
                            trading_date = datetime.now()
                    else:
                        trading_date = datetime.now()
                    
                    sector = icbSector(
                        id=int(sector_id),
                        icb_code=icb_code,
                        icb_name=icb_name or "",
                        change_percent=change_percent,
                        trading_date=trading_date
                    )
                    
                    self.cassandra_client.insert_icb_sector(sector)
                    inserted_count += 1
                    logger.debug(f"Successfully inserted sector {i+1}: {sector_id}")
                    
                except Exception as e:
                    logger.error(f"Failed to process individual sector {i+1}: {e}", exc_info=True)
                    skipped_count += 1
                    continue
                    
            logger.info(f"Sectors processing complete: {inserted_count} inserted, {skipped_count} skipped out of {len(sectors_data)} total")
            return inserted_count
            
        except Exception as e:
            logger.error(f"Failed to process top sectors data: {e}", exc_info=True)
            raise

    def process_top_netforeign_data(self, api_response: Dict[str, Any]):
        """Process and insert top net foreign data from /top_netforeign endpoint"""
        try:
            top_buy_data = api_response.get("top_buy", [])
            top_sell_data = api_response.get("top_sell", [])
            
            logger.info(f"Processing net foreign data: {len(top_buy_data)} buy records, {len(top_sell_data)} sell records")
            
            # Convert to netForeignRecord objects with cleaned data - USE clean_numeric_data
            top_buy = []
            for item in top_buy_data:
                ticker = item.get("ticker", "")
                value = clean_numeric_data(item.get("value"))  # Instead of float()
                if ticker:  # Only add if ticker exists
                    top_buy.append(netForeignRecord(text=ticker, value=value))
            
            top_sell = []
            for item in top_sell_data:
                ticker = item.get("ticker", "")
                value = clean_numeric_data(item.get("value"))  # Instead of float()
                if ticker:  # Only add if ticker exists
                    top_sell.append(netForeignRecord(text=ticker, value=value))
            
            net_foreign = topNetForeign(
                top_buy=top_buy,
                top_sell=top_sell,
                date=datetime.now()  # Use current date or extract from API if available
            )
            
            summary_id = self.cassandra_client.insert_top_net_foreign(net_foreign)
            logger.info(f"Inserted top net foreign data with summary_id: {summary_id}")
            return summary_id
            
        except Exception as e:
            logger.error(f"Failed to process top net foreign data: {e}", exc_info=True)
            raise

    def process_top_interested_stocks_data(self, api_response: Dict[str, Any]):
        """Process and insert top interested stocks data from /top_interested_stocks endpoint"""
        try:
            stocks_data = api_response.get("data", [])
            inserted_count = 0
            skipped_count = 0
            
            logger.info(f"Processing {len(stocks_data)} interested stocks")
            
            for i, stock_data in enumerate(stocks_data):
                try:
                    symbol = stock_data.get("symbol")
                    exchange = stock_data.get("exchange")
                    
                    if not symbol:
                        logger.warning(f"Skipping stock {i+1} without symbol")
                        skipped_count += 1
                        continue
                    
                    # Clean all fields with proper functions - USE clean_percent_data and clean_numeric_data
                    stock = topInterestedStocks(
                        symbol=symbol,
                        exchange=exchange or "",
                        changePercent1W=clean_percent_data(stock_data.get("changePercent1W")),
                        changePercent1M=clean_percent_data(stock_data.get("changePercent1M")),
                        changePercent3M=clean_percent_data(stock_data.get("changePercent3M")),
                        changePercent6M=clean_percent_data(stock_data.get("changePercent6M")),
                        changePercent1Y=clean_percent_data(stock_data.get("changePercent1Y")),
                        changePercent52W=clean_percent_data(stock_data.get("changePercent52W")),
                        eps_TTM=clean_numeric_data(stock_data.get("eps_TTM")),
                        rS52W=clean_numeric_data(stock_data.get("rS52W")),
                        pe=clean_numeric_data(stock_data.get("pe"))
                    )
                    
                    stock_id = self.cassandra_client.insert_top_interested_stock(stock)
                    inserted_count += 1
                    logger.debug(f"Successfully inserted stock {i+1}: {symbol}")
                    
                except Exception as e:
                    logger.error(f"Failed to process individual stock {i+1}: {e}", exc_info=True)
                    skipped_count += 1
                    continue
                    
            logger.info(f"Stocks processing complete: {inserted_count} inserted, {skipped_count} skipped out of {len(stocks_data)} total")
            return inserted_count
            
        except Exception as e:
            logger.error(f"Failed to process interested stocks data: {e}", exc_info=True)
            raise

    def process_khoi_tu_doanh_data(self, api_response: Dict[str, Any]):
        """Process and insert khoi tu doanh data from /khoi_tu_doanh endpoint"""
        try:
            # Convert API response to KhoiTuDoanhData structure
            source = api_response.get("source", "API")
            period = api_response.get("period", "1W")
            data_dict = api_response.get("data", {})
            
            index_data_list = []
            for index_name, records in data_dict.items():
                records_list = []
                for record_data in records.get("data", []):
                    record = KhoiTuDoanhRecord(
                        tradingTime=datetime.fromisoformat(record_data.get("tradingTime")),
                        tuDoanh_MuaRong_ThoaThuan=float(record_data.get("tuDoanh_MuaRong_ThoaThuan", 0)),
                        tuDoanh_MuaRong_KhopLenh=float(record_data.get("tuDoanh_MuaRong_KhopLenh", 0)),
                        tuDoanh_MuaRong_Total=float(record_data.get("tuDoanh_MuaRong_Total", 0)),
                        tuDoanh_TT_Buy=float(record_data.get("tuDoanh_TT_Buy", 0)),
                        tuDoanh_TT_Sell=float(record_data.get("tuDoanh_TT_Sell", 0)),
                        tuDoanh_TT_BuyVol=float(record_data.get("tuDoanh_TT_BuyVol", 0)),
                        tuDoanh_TT_SellVol=float(record_data.get("tuDoanh_TT_SellVol", 0)),
                        tuDoanh_KL_Buy=float(record_data.get("tuDoanh_KL_Buy", 0)),
                        tuDoanh_KL_Sell=float(record_data.get("tuDoanh_KL_Sell", 0)),
                        tuDoanh_KL_BuyVol=float(record_data.get("tuDoanh_KL_BuyVol", 0)),
                        tuDoanh_KL_SellVol=float(record_data.get("tuDoanh_KL_SellVol", 0))
                    )
                    records_list.append(record)
                
                index_data = KhoiTuDoanhIndexData(
                    indexName=index_name,
                    data=records_list
                )
                index_data_list.append(index_data)
            
            khoi_tu_doanh = KhoiTuDoanhData(
                source=source,
                period=period,
                data=index_data_list
            )
            
            summary_id = self.cassandra_client.insert_khoi_tu_doanh_data(khoi_tu_doanh)
            logger.info(f"Inserted khoi tu doanh data with summary_id: {summary_id}")
            return summary_id
            
        except Exception as e:
            logger.error(f"Failed to process khoi tu doanh data: {e}")
            raise
    
    def process_khoi_ngoai_data(self, api_response: Dict[str, Any]):
        """Process and insert khoi ngoai data from /khoi_ngoai endpoint"""
        try:
            period = api_response.get("period", "1D")
            data_dict = api_response.get("data", {})
            
            inserted_count = 0
            
            logger.info(f"Processing khoi ngoai data for period: {period}")
            logger.info(f"Found {len(data_dict)} exchanges: {list(data_dict.keys())}")
            
            for exchange_name, exchange_data in data_dict.items():
                try:
                    exchange_inner_data = exchange_data.get("data", {})
                    
                    volume_chart_data = exchange_inner_data.get("tradingVolumeChart_first", [])
                    value_chart_data = exchange_inner_data.get("tradingValueChart_first", [])
                    
                    logger.debug(f"Processing {exchange_name}: {len(volume_chart_data)} volume points, {len(value_chart_data)} value points")
                    
                    if volume_chart_data:
                        volume_trading_data = []
                        for item in volume_chart_data:
                            try:
                                chart_item = TradingVolumeChart(
                                    dateTime=parse_datetime_flexible(item.get("dateTime")),
                                    value=clean_numeric_data(item.get("value"))
                                )
                                volume_trading_data.append(chart_item)
                            except Exception as item_error:
                                logger.warning(f"Failed to process volume chart item for {exchange_name}: {item_error}")
                                continue
                        
                        if volume_trading_data:
                            khoi_ngoai_volume = KhoiNgoaiData(
                                indexName=exchange_name,
                                data=volume_trading_data,
                                period=period
                            )
                            
                            volume_id = self.cassandra_client.insert_khoi_ngoai_data(khoi_ngoai_volume)
                            logger.debug(f"Inserted volume data for {exchange_name}: {volume_id}")
                            inserted_count += 1
                    
        
                    if value_chart_data:
                        value_trading_data = []
                        for item in value_chart_data:
                            try:
                                chart_item = TradingValueChart(
                                    dateTime=parse_datetime_flexible(item.get("dateTime")),
                                    value=clean_numeric_data(item.get("value"))
                                )
                                value_trading_data.append(chart_item)
                            except Exception as item_error:
                                logger.warning(f"Failed to process value chart item for {exchange_name}: {item_error}")
                                continue
                        
                        if value_trading_data:
                            khoi_ngoai_value = KhoiNgoaiData(
                                indexName=exchange_name,
                                data=value_trading_data,
                                period=period
                            )
                            
                            value_id = self.cassandra_client.insert_khoi_ngoai_data(khoi_ngoai_value)
                            logger.debug(f"Inserted value data for {exchange_name}: {value_id}")
                            inserted_count += 1
                            
                except Exception as exchange_error:
                    logger.error(f"Failed to process exchange {exchange_name}: {exchange_error}", exc_info=True)
                    continue
            
            logger.info(f"Khoi ngoai processing complete: {inserted_count} datasets inserted")
            return inserted_count
            
        except Exception as e:
            logger.error(f"Failed to process khoi ngoai data: {e}", exc_info=True)
            raise


    def process_index_summary_data(self, api_response: Dict[str, Any]):
        """Process and insert index summary data from /index_summary endpoint"""
        try:
            indices_data = api_response.get("data", [])
            inserted_count = 0
            
            for index_data in indices_data:
                index = exchangeIndex(
                    latestValue=index_data.get("latestValue", []),
                    exchange=index_data.get("exchange"),
                    indexId=index_data.get("indexId"),
                    indexValue=float(index_data.get("indexValue", 0)),
                    prevIndexValue=float(index_data.get("prevIndexValue", 0)),
                    time=int(index_data.get("time", 0)),
                    advances=int(index_data.get("advances", 0)),
                    allQty=int(index_data.get("allQty", 0)),
                    allValue=int(index_data.get("allValue", 0)),
                    ceiling=int(index_data.get("ceiling", 0)),
                    chartHigh=float(index_data.get("chartHigh", 0)),
                    chartLow=float(index_data.get("chartLow", 0)),
                    declines=int(index_data.get("declines", 0)),
                    firstM1Seq=int(index_data.get("firstM1Seq", 0)),
                    floor=int(index_data.get("floor", 0)),
                    lastM1Seq=int(index_data.get("lastM1Seq", 0)),
                    nochanges=int(index_data.get("nochanges", 0)),
                    timeMaker=int(index_data.get("timeMaker", 0)),
                    totalQtty=int(index_data.get("totalQtty", 0)),
                    totalQttyPT=int(index_data.get("totalQttyPT", 0)),
                    totalValue=int(index_data.get("totalValue", 0)),
                    totalValuePT=int(index_data.get("totalValuePT", 0)),
                    change=float(index_data.get("change", 0)),
                    changePercent=float(index_data.get("changePercent", 0)),
                    chartOpen=float(index_data.get("chartOpen", 0)),
                    label=index_data.get("label"),
                    exchangeLabel=index_data.get("exchangeLabel")
                )
                
                index_id = self.cassandra_client.insert_exchange_index(index)
                inserted_count += 1
                
            logger.info(f"Inserted {inserted_count} exchange indices")
            return inserted_count
            
        except Exception as e:
            logger.error(f"Failed to process index summary data: {e}")
            raise

    def process_index_fluctuation_data(self, api_response: Dict[str, Any]):
        """Process and insert index fluctuation data from /index_fluctuation endpoint"""
        try:
            index_name = api_response.get("index_name")
            fluctuation_data = api_response.get("data", [])
            
            fluctuations = []
            for item in fluctuation_data:
                fluctuation = indexFluctuation(
                    ticker=item.get("ticker"),
                    index_affect=float(item.get("index_affect", 0)),
                    index=item.get("index", index_name)
                )
                fluctuations.append(fluctuation)
            
            fluctuation_data_obj = indexFluctuationData(
                index_name=index_name,
                data=fluctuations
            )
            
            data_id = self.cassandra_client.insert_index_fluctuation_data(fluctuation_data_obj)
            logger.info(f"Inserted index fluctuation data with data_id: {data_id}")
            return data_id
            
        except Exception as e:
            logger.error(f"Failed to process index fluctuation data: {e}")
            raise

    def process_top_news_data(self, api_response: Dict[str, Any]):
        """Process and insert top news data from /top_news endpoint"""
        try:
            news_data = api_response.get("data", [])
            inserted_count = 0
            
            for news_item in news_data:
                # Process symbols if they exist
                symbols = []
                if "symbols" in news_item:
                    for symbol_data in news_item["symbols"]:
                        symbol = symbolInformation(
                            symbol=symbol_data.get("symbol"),
                            price=clean_numeric_data(symbol_data.get("price")),
                            changePercent=clean_percent_data(symbol_data.get("changePercent")),
                            change=clean_percent_data(symbol_data.get("change"))
                        )
                        symbols.append(symbol)
                
                news = topNewsWithDate(
                    title=news_item.get("title"),
                    short_description=news_item.get("short_description"),
                    source=news_item.get("source"),
                    time=datetime.fromisoformat(news_item.get("time")),
                    url=news_item.get("url"),
                    image=news_item.get("image"),
                    symbols=symbols,
                    html_content=news_item.get("html_content")
                )
                
                news_id = self.cassandra_client.insert_top_news_with_date(news)
                inserted_count += 1
                
            logger.info(f"Inserted {inserted_count} top news articles")
            return inserted_count
            
        except Exception as e:
            logger.error(f"Failed to process top news data: {e}")
            raise

# Example usage functions
def integrate_with_api_endpoints():
    """Example of how to integrate with main.py API endpoints"""
    inserter = APIDataInserter()
    
    # Example: Process data from each endpoint
    # These would typically be called after fetching data from the APIs
    
    # 1. vietnambiz endpoint
    # vietnambiz_response = requests.get("http://localhost:8000/vietnambiz")
    # inserter.process_vietnambiz_data(vietnambiz_response.json())
    
    # 2. vietstock endpoint  
    # vietstock_response = requests.get("http://localhost:8000/vietstock")
    # inserter.process_vietstock_data(vietstock_response.json())
    
    # 3. cafef endpoint
    # cafef_response = requests.get("http://localhost:8000/cafef")
    # inserter.process_cafef_data(cafef_response.json())
    
    # 4. top_sectors endpoint
    # sectors_response = requests.get("http://localhost:8000/top_sectors")
    # inserter.process_top_sectors_data(sectors_response.json())
    
    # 5. top_netforeign endpoint
    # netforeign_response = requests.get("http://localhost:8000/top_netforeign")
    # inserter.process_top_netforeign_data(netforeign_response.json())
    
    # 6. top_interested_stocks endpoint
    # stocks_response = requests.get("http://localhost:8000/top_interested_stocks")
    # inserter.process_top_interested_stocks_data(stocks_response.json())
    
    # 7. khoi_tu_doanh endpoint
    # khoi_tu_doanh_response = requests.get("http://localhost:8000/khoi_tu_doanh")
    # inserter.process_khoi_tu_doanh_data(khoi_tu_doanh_response.json())
    
    # 8. khoi_ngoai endpoint
    # khoi_ngoai_response = requests.get("http://localhost:8000/khoi_ngoai")
    # inserter.process_khoi_ngoai_data(khoi_ngoai_response.json())
    
    # 9. index_summary endpoint
    # index_summary_response = requests.get("http://localhost:8000/index_summary")
    # inserter.process_index_summary_data(index_summary_response.json())
    
    # 10. index_fluctuation endpoint
    # fluctuation_response = requests.get("http://localhost:8000/index_fluctuation")
    # inserter.process_index_fluctuation_data(fluctuation_response.json())
    
    # 11. top_news endpoint
    # news_response = requests.get("http://localhost:8000/top_news")
    # inserter.process_top_news_data(news_response.json())
    
    pass

if __name__ == "__main__":
    integrate_with_api_endpoints()
