from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any, Union
from datetime import datetime
import json

class vietnambizNewsArticle(BaseModel):
    title: str = Field(..., description="Title of the news article")
    link: str = Field(..., description="Link to the news article")
    date: datetime = Field(..., description="Publication date of the news article")
    content: Optional[str] = Field(None, description="Content of the news article")

class vietstockNewsArticle(BaseModel):
    type_content: str = Field(..., description="Type of content (e.g., 'news', 'analysis')")
    title: str = Field(..., description="Title of the news article")
    link: str = Field(..., description="Link to the news article")
    date: datetime = Field(..., description="Publication date of the news article")
    content: Optional[str] = Field(None, description="Content of the news article")

    @field_validator("date")
    def validate_date(cls, value):
        if isinstance(value, str):
            try:
                return datetime.fromisoformat(value)
            except ValueError:
                raise ValueError("Invalid date format, expected ISO format (YYYY-MM-DDTHH:MM:SS)")
        return value

class cafefNewsArticle(BaseModel):
    title: str = Field(..., description="Title of the news article")
    symbol: str = Field(..., description="The symbol name that has been updated")
    price: float = Field(..., description="The current price of the symbol")
    change: float = Field(..., description="The price change of the symbol")
    percent_change: float = Field(..., description="The percentage of the price change")
    link: str = Field(..., description="URL to the news page")
    time: datetime = Field(..., description="Publication time of the news")
    html_content: str = Field(..., description="HTML content of the news page")

class icbSector(BaseModel):
    id: int = Field(..., description="Unique identifier for the ICB sector")
    icb_code: str = Field(..., description="ICB code of the sector")
    icb_name: str = Field(..., description="Name of the ICB sector")
    change_percent: float = Field(..., description="Percentage change in the sector")
    trading_date: datetime = Field(..., description="Date of the trading data")


class netForeignRecord(BaseModel):
    text: str = Field(..., description="Stock symbol/ticker")
    value: float = Field(..., description="Net foreign trading value")
    

class topNetForeign(BaseModel):
    top_buy: List[netForeignRecord] = Field(..., description="Processed top net foreign buy data")
    top_sell: List[netForeignRecord] = Field(..., description="Processed top net foreign sell data")
    date: datetime = Field(..., description="Date of the net foreign data")


class topInterestedStocks(BaseModel):
    symbol: str = Field(..., description="Symbol of the stock")
    exchange: str = Field(..., description="Trading exchange")
    changePercent1W: float = Field(..., description="Price change percentage over 1 week")
    changePercent1M: float = Field(..., description="Price change percentage over 1 month")
    changePercent3M: float = Field(..., description="Price change percentage over 3 months")
    changePercent6M: float = Field(..., description="Price change percentage over 6 months")
    changePercent1Y: float = Field(..., description="Price change percentage over 1 year")
    changePercent52W: float = Field(..., description="Price change percentage over 52 weeks")
    eps_TTM: float = Field(..., description="Relative Strength 52-week ranking (0-100 scale).")
    rS52W: float = Field(..., description="Date of the trading data")
    pe: float = Field(..., description="Price-to-Earnings ratio (current price ÷ EPS)")

class KhoiTuDoanhRecord(BaseModel):
    tradingTime: datetime = Field(..., description="Timestamp when data was recorded")
    tuDoanh_MuaRong_ThoaThuan: float = Field(..., description="Net buying through block trading/agreement transactions")
    tuDoanh_MuaRong_KhopLenh: float = Field(..., description="Net buying through order matching")
    tuDoanh_MuaRong_Total: float = Field(..., description="Total net buying (block trading + order matching)")
    tuDoanh_TT_Buy: float = Field(..., description="Buy value through block trading (VND)")
    tuDoanh_TT_Sell: float = Field(..., description="Sell value through block trading (VND)")
    tuDoanh_TT_BuyVol: float = Field(..., description="Buy volume through block trading (shares)")
    tuDoanh_TT_SellVol: float = Field(..., description="Sell volume through block trading (shares)")
    tuDoanh_KL_Buy: float = Field(..., description="Buy value through order matching (VND)")
    tuDoanh_KL_Sell: float = Field(..., description="Sell value through order matching (VND)")
    tuDoanh_KL_BuyVol: float = Field(..., description="Buy volume through order matching (shares)")
    tuDoanh_KL_SellVol: float = Field(..., description="Sell volume through order matching (shares)")

    @field_validator("tradingTime")
    def validate_trading_time(cls, value):
        if not isinstance(value, datetime):
            raise ValueError("tradingTime must be a datetime object")
        return value.isoformat()
    

class KhoiTuDoanhIndexData(BaseModel):
    indexName: str = Field(..., description="Name of the index (e.g., VNINDEX, HNXINDEX, UPCOM)")
    data: List[KhoiTuDoanhRecord] = Field(..., description="List of trading records for the index")

class KhoiTuDoanhData(BaseModel):
    source: str = Field(..., description="Data source name")
    period: str = Field(..., description="Period to collect data")
    data: List[KhoiTuDoanhIndexData] = Field(..., description="Data organized by index name")
    
    def to_cassandra_dict(self): 
        return {
            "source": self.source,
            "period": self.period,
            "data": json.dumps({k: [record.dict() for record in v.data] for k, v in self.data.items()})
        }

class TradingVolumeChart(BaseModel):
    dateTime: datetime = Field(..., description="Date and time of the trading volume data")
    value: float = Field(..., description="Trading volume value")

class TradingValueChart(BaseModel):
    dateTime: datetime = Field(..., description="Date and time of the trading value data")
    value: float = Field(..., description="Trading value")

class KhoiNgoaiData(BaseModel):
    indexName: str = Field(..., description="Name of the index (e.g., VNINDEX, HNXINDEX, UPCOM)")
    data: Union[List[TradingValueChart], List[TradingVolumeChart]] = Field(..., description="Trading data for the index")
    period: str = Field(..., description="Period of the trading data (e.g., 1D, 1W, 1M)")

class exchangeIndex(BaseModel):
    latestValue: List[float] = Field(default_factory=list, description="Latest value array (can be empty)")
    exchange: str = Field(..., description="Exchange name (e.g., hose, hnx)")
    indexId: str = Field(..., description="Index identifier (e.g., VNINDEX, HNXINDEX)")
    indexValue: float = Field(..., description="Current index value")
    prevIndexValue: float = Field(..., description="Previous index value")
    time: int = Field(..., description="Timestamp in milliseconds")
    advances: int = Field(..., description="Number of advancing stocks")
    allQty: int = Field(..., description="Total quantity traded")
    allValue: int = Field(..., description="Total value traded")
    ceiling: int = Field(..., description="Number of stocks at ceiling price")
    chartHigh: float = Field(..., description="Highest value in chart period")
    chartLow: float = Field(..., description="Lowest value in chart period")
    declines: int = Field(..., description="Number of declining stocks")
    firstM1Seq: int = Field(..., description="First M1 sequence number")
    floor: int = Field(..., description="Number of stocks at floor price")
    lastM1Seq: int = Field(..., description="Last M1 sequence number")
    nochanges: int = Field(..., description="Number of unchanged stocks")
    timeMaker: int = Field(..., description="Time maker timestamp in milliseconds")
    totalQtty: int = Field(..., description="Total quantity in main session")
    totalQttyPT: int = Field(..., description="Total quantity in post-trading session")
    totalValue: int = Field(..., description="Total value in main session")
    totalValuePT: int = Field(..., description="Total value in post-trading session")
    change: float = Field(..., description="Absolute change from previous value")
    changePercent: float = Field(..., description="Percentage change from previous value")
    chartOpen: float = Field(..., description="Opening value in chart period")
    label: str = Field(..., description="Index label/name")
    exchangeLabel: str = Field(..., description="Exchange label (e.g., HOSE, HNX)")
    
    @field_validator("time", "timeMaker")
    def validate_timestamps(cls, value):
        """Convert millisecond timestamp to datetime if needed"""
        if isinstance(value, int):
            return value  # Keep as int for now, convert in serialization if needed
        return value
    
class indexFluctuation(BaseModel):
    ticker: str = Field(..., description="The ticket that fluctuates")
    index_affect: float = Field(..., description="The effect number to which the ticket is assigned to the index")
    index: str = Field(..., description="The name of the index (HSX, HNX, UPCOM)")

class indexFluctuationData(BaseModel):
    index_name: str = Field(..., description="Name of the index (HSX, HNX, UPCOM)")
    data: List[indexFluctuation] = Field(..., description="List of index fluctuation data points")

#--------------------------------------------------

class symbolInformation(BaseModel): 
    """Information about a stock symbol collect from fialda.com.""" 
    symbol: str = Field(None, description="Symbol of the stock")
    price: Optional[float] = Field(None, description="Current price of the stock")
    changePercent: Optional[float] = Field(None, description="Percentage change in the stock price")
    change: Optional[float] = Field(None, description="Absolute change in the stock price")

class topNewsWithDate(BaseModel):
    title: str = Field(..., description="Title of the news article")
    short_description: str = Field(..., description="Short description of the news article")
    source: str = Field(..., description="Source of the news article")
    time: datetime = Field(..., description="Publication time of the news article")
    url: str = Field(..., description="URL to the full news article")
    image: Optional[str] = Field(None, description="Image URL associated with the news article")
    symbols: List[symbolInformation] = Field(default_factory=list, description="List of stock symbols mentioned in the news")
    html_content: Optional[str] = Field(None, description="HTML content of the news article")