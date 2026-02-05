//+------------------------------------------------------------------+
//|                                           MarketDataSender.mq5    |
//|                                  Send Market Data to API Server   |
//+------------------------------------------------------------------+
#property copyright "Trading Data Collector"
#property link      ""
#property version   "1.00"
#property strict

// Input parameters
input string API_URL = "http://127.0.0.1:8000";
input string PLATFORM = "mt5";
input int SNAPSHOT_INTERVAL = 60;        // Seconds between snapshots
input int ORDERBOOK_INTERVAL = 30;       // Seconds between orderbook updates
input int INTRADAY_INTERVAL = 300;       // Seconds between intraday metrics (5 min)
input int DAILY_CHECK_INTERVAL = 3600;   // Seconds to check for daily metrics (1 hour)
input string SYMBOLS_LIST = "EURUSD,GBPUSD,USDJPY,AUDUSD,USDCAD"; // Comma-separated symbols
input string TIMEFRAME = "M1";           // Timeframe for snapshots
input string ASSET_TYPE = "forex";       // forex, stock, crypto, commodity
input string ASSET_CLASS = "currency";   // currency, equity, index, etc
input string ICB_ID = "ICB_001";         // Industry classification
input string EXCHANGE_ID = "FOREX";      // Exchange identifier
input int MAX_SYMBOLS_PER_REQUEST = 1;   // CRITICAL: Only 1 symbol per request to avoid MT5 8KB limit

// Global variables
datetime g_lastSnapshotTime = 0;
datetime g_lastOrderBookTime = 0;
datetime g_lastIntradayTime = 0;
datetime g_lastDailyCheck = 0;
datetime g_lastDailyDate = 0;
string g_symbols[];
int g_symbolCount = 0;
ulong g_snapshotId = 0;
ulong g_metricId = 0;

//+------------------------------------------------------------------+
//| Expert initialization function                                     |
//+------------------------------------------------------------------+
int OnInit()
{
   Print("=== MarketDataSender EA Started ===");
   Print("API URL: ", API_URL);
   Print("Platform: ", PLATFORM);
   
   // Add API URL to allowed list
   string url = API_URL + "/mt5/symbol_trade_snapshot";
  
   // Parse symbols list
   ParseSymbolsList();
   
   if(g_symbolCount == 0)
   {
      Print("Error: No symbols configured");
      return(INIT_FAILED);
   }
   
   Print("Monitoring ", g_symbolCount, " symbols");
   
   // Initialize counters with timestamp-based seeds
   g_snapshotId = (ulong)TimeLocal();
   g_metricId = (ulong)TimeLocal();
   
   return(INIT_SUCCEEDED);
}

//+------------------------------------------------------------------+
//| Expert deinitialization function                                   |
//+------------------------------------------------------------------+
void OnDeinit(const int reason)
{
   Print("=== MarketDataSender EA Stopped ===");
}

//+------------------------------------------------------------------+
//| Expert tick function                                               |
//+------------------------------------------------------------------+
void OnTick()
{
   datetime currentTime = TimeLocal();
   
   // Send symbol trade snapshots
   if(currentTime - g_lastSnapshotTime >= SNAPSHOT_INTERVAL)
   {
      SendSymbolTradeSnapshots();
      g_lastSnapshotTime = currentTime;
   }
   
   // Send order book data
   if(currentTime - g_lastOrderBookTime >= ORDERBOOK_INTERVAL)
   {
      SendOrderBookData();
      g_lastOrderBookTime = currentTime;
   }
   
   // Send intraday metrics
   if(currentTime - g_lastIntradayTime >= INTRADAY_INTERVAL)
   {
      SendIntradayMetrics();
      g_lastIntradayTime = currentTime;
   }
   
   // Check and send daily metrics
   if(currentTime - g_lastDailyCheck >= DAILY_CHECK_INTERVAL)
   {
      CheckAndSendDailyMetrics();
      g_lastDailyCheck = currentTime;
   }
}

//+------------------------------------------------------------------+
//| Format datetime to ISO 8601 format for API                         |
//+------------------------------------------------------------------+
string FormatDateTimeISO(datetime dt)
{
   MqlDateTime mdt;
   TimeToStruct(dt, mdt);
   
   string result = StringFormat("%04d-%02d-%02dT%02d:%02d:%02d",
                                 mdt.year,
                                 mdt.mon,
                                 mdt.day,
                                 mdt.hour,
                                 mdt.min,
                                 mdt.sec);
   return result;
}

//+------------------------------------------------------------------+
//| Get Unix timestamp from datetime                                   |
//+------------------------------------------------------------------+
long GetUnixTimestamp(datetime dt)
{
   return (long)dt;
}

//+------------------------------------------------------------------+
//| Parse symbols list from input string                               |
//+------------------------------------------------------------------+
void ParseSymbolsList()
{
   string symbolsInput = SYMBOLS_LIST;
   StringTrimLeft(symbolsInput);
   StringTrimRight(symbolsInput);
   
   if(StringLen(symbolsInput) == 0)
   {
      g_symbolCount = 0;
      return;
   }
   
   // Count symbols
   int count = 1;
   for(int i = 0; i < StringLen(symbolsInput); i++)
   {
      if(StringGetCharacter(symbolsInput, i) == ',')
         count++;
   }
   
   ArrayResize(g_symbols, count);
   g_symbolCount = 0;
   
   // Split by comma
   int start = 0;
   for(int i = 0; i <= StringLen(symbolsInput); i++)
   {
      if(i == StringLen(symbolsInput) || StringGetCharacter(symbolsInput, i) == ',')
      {
         string symbol = StringSubstr(symbolsInput, start, i - start);
         StringTrimLeft(symbol);
         StringTrimRight(symbol);
         
         if(StringLen(symbol) > 0)
         {
            g_symbols[g_symbolCount] = symbol;
            g_symbolCount++;
         }
         start = i + 1;
      }
   }
}

//+------------------------------------------------------------------+
//| Send symbol trade snapshots                                        |
//+------------------------------------------------------------------+
void SendSymbolTradeSnapshots()
{
   Print("=== Sending Symbol Trade Snapshots ===");
   
   int totalSuccess = 0;
   int totalFailed = 0;
   
   // Process symbols in batches to avoid data truncation
   for(int batchStart = 0; batchStart < g_symbolCount; batchStart += MAX_SYMBOLS_PER_REQUEST)
   {
      int batchEnd = MathMin(batchStart + MAX_SYMBOLS_PER_REQUEST, g_symbolCount);
      int batchSize = batchEnd - batchStart;
      
      Print("Processing batch: symbols ", batchStart + 1, " to ", batchEnd, " of ", g_symbolCount);
      
      string json = "{\"platform\":\"" + PLATFORM + "\",\"data\":[";
      bool firstItem = true;
      int batchSuccess = 0;
      int batchFailed = 0;
      
      for(int i = batchStart; i < batchEnd; i++)
      {
         string symbol = g_symbols[i];
         
         MqlTick tick;
         if(!SymbolInfoTick(symbol, tick))
         {
            Print("  WARNING: Failed to get tick for ", symbol);
            batchFailed++;
            continue;
         }
         
         MqlRates rates[];
         if(CopyRates(symbol, PERIOD_M1, 0, 2, rates) < 2)
         {
            Print("  WARNING: Failed to copy rates for ", symbol);
            batchFailed++;
            continue;
         }
         
         if(!firstItem) json += ",";
         firstItem = false;
         
         g_snapshotId++;
         
         double open_price = rates[0].open;
         double high_price = rates[0].high;
         double low_price = rates[0].low;
         double close_price = rates[0].close;
         long volume = rates[0].tick_volume;
         
         double price_change = 0.0;
         double price_change_percent = 0.0;
         
         if(ArraySize(rates) >= 2 && rates[1].close != 0)
         {
            price_change = close_price - rates[1].close;
            price_change_percent = (price_change / rates[1].close) * 100.0;
         }
         
         string snapshot_time = FormatDateTimeISO(TimeLocal());
         
         json += "{";
         json += "\"snapshot_id\":" + IntegerToString(g_snapshotId) + ",";
         json += "\"symbol_id\":\"" + symbol + "\",";
         json += "\"snapshot_time\":\"" + snapshot_time + "\",";
         json += "\"open_price\":" + DoubleToString(open_price, 5) + ",";
         json += "\"high_price\":" + DoubleToString(high_price, 5) + ",";
         json += "\"low_price\":" + DoubleToString(low_price, 5) + ",";
         json += "\"close_price\":" + DoubleToString(close_price, 5) + ",";
         json += "\"volume\":" + DoubleToString((double)volume, 0) + ",";
         json += "\"price_change\":" + DoubleToString(price_change, 5) + ",";
         json += "\"price_change_percent\":" + DoubleToString(price_change_percent, 2) + ",";
         json += "\"timeframe\":\"" + TIMEFRAME + "\",";
         json += "\"asset_type\":\"" + ASSET_TYPE + "\",";
         json += "\"asset_class\":\"" + ASSET_CLASS + "\"";
         json += "}";
         
         batchSuccess++;
         Print("  - ", symbol, " | Price: ", close_price, " | Change: ", DoubleToString(price_change_percent, 2), "%");
      }
      
      json += "]}";
      
      if(!firstItem)
      {
         Print("Batch summary: ", batchSuccess, " success, ", batchFailed, " failed");
         Print("JSON size: ", StringLen(json), " chars");
         SendWebRequest("/mt5/symbol_trade_snapshot", json);
         totalSuccess += batchSuccess;
         totalFailed += batchFailed;
         
         // Small delay between batches
         if(batchEnd < g_symbolCount)
         {
            Print("Waiting 1 second before next batch...");
            Sleep(1000);
         }
      }
      else
      {
         Print("ERROR: No data in this batch!");
      }
   }
   
   Print("Total: ", totalSuccess, " success, ", totalFailed, " failed");
   Print("=== End Symbol Trade Snapshots ===");
}

//+------------------------------------------------------------------+
//| Send order book data                                               |
//+------------------------------------------------------------------+
void SendOrderBookData()
{
   Print("=== Sending Order Book Data ===");
   
   int totalSuccess = 0;
   int totalFailed = 0;
   
   // Process symbols in batches
   for(int batchStart = 0; batchStart < g_symbolCount; batchStart += MAX_SYMBOLS_PER_REQUEST)
   {
      int batchEnd = MathMin(batchStart + MAX_SYMBOLS_PER_REQUEST, g_symbolCount);
      
      Print("Processing batch: symbols ", batchStart + 1, " to ", batchEnd, " of ", g_symbolCount);
      
      string json = "{\"platform\":\"" + PLATFORM + "\",\"data\":[";
      bool firstItem = true;
      int batchSuccess = 0;
      int batchFailed = 0;
      
      for(int i = batchStart; i < batchEnd; i++)
      {
         string symbol = g_symbols[i];
         
         MqlTick tick;
         if(!SymbolInfoTick(symbol, tick))
         {
            Print("  WARNING: Failed to get tick for ", symbol);
            batchFailed++;
            continue;
         }
         
         if(!firstItem) json += ",";
         firstItem = false;
         
         g_snapshotId++;
         
         double bid = tick.bid;
         double ask = tick.ask;
         double spread = ask - bid;
         double spread_percent = 0.0;
         if(bid != 0)
            spread_percent = (spread / bid) * 100.0;
         
         double bid_volume = 1000.0;
         double ask_volume = 1000.0;
         
         string snapshot_time = FormatDateTimeISO(TimeLocal());
         
         json += "{";
         json += "\"snapshot_id\":" + IntegerToString(g_snapshotId) + ",";
         json += "\"symbol_id\":\"" + symbol + "\",";
         json += "\"snapshot_time\":\"" + snapshot_time + "\",";
         json += "\"best_bid_price_1\":" + DoubleToString(bid, 5) + ",";
         json += "\"best_bid_volume_1\":" + DoubleToString(bid_volume, 2) + ",";
         json += "\"best_bid_price_2\":null,";
         json += "\"best_bid_volume_2\":null,";
         json += "\"best_bid_price_3\":null,";
         json += "\"best_bid_volume_3\":null,";
         json += "\"best_offer_price_1\":" + DoubleToString(ask, 5) + ",";
         json += "\"best_offer_volume_1\":" + DoubleToString(ask_volume, 2) + ",";
         json += "\"best_offer_price_2\":null,";
         json += "\"best_offer_volume_2\":null,";
         json += "\"best_offer_price_3\":null,";
         json += "\"best_offer_volume_3\":null,";
         json += "\"bid_ask_spread\":" + DoubleToString(spread, 5) + ",";
         json += "\"spread_percent\":" + DoubleToString(spread_percent, 4);
         json += "}";
         
         batchSuccess++;
         Print("  - ", symbol, " | Bid: ", bid, " | Ask: ", ask, " | Spread: ", DoubleToString(spread, 5));
      }
      
      json += "]}";
      
      if(!firstItem)
      {
         Print("Batch summary: ", batchSuccess, " success, ", batchFailed, " failed");
         Print("JSON size: ", StringLen(json), " chars");
         SendWebRequest("/mt5/symbol_order_book", json);
         totalSuccess += batchSuccess;
         totalFailed += batchFailed;
         
         if(batchEnd < g_symbolCount)
         {
            Print("Waiting 1 second before next batch...");
            Sleep(1000);
         }
      }
      else
      {
         Print("ERROR: No data in this batch!");
      }
   }
   
   Print("Total: ", totalSuccess, " success, ", totalFailed, " failed");
   Print("=== End Order Book Data ===");
}

//+------------------------------------------------------------------+
//| Send intraday metrics                                              |
//+------------------------------------------------------------------+
void SendIntradayMetrics()
{
   Print("=== Sending Intraday Metrics ===");
   
   double total_volume = 0.0;
   double total_value = 0.0;
   double weighted_sum = 0.0;
   int advancing = 0;
   int declining = 0;
   int unchanged = 0;
   double total_market_cap = 0.0;
   int processedSymbols = 0;
   
   for(int i = 0; i < g_symbolCount; i++)
   {
      string symbol = g_symbols[i];
      
      MqlRates rates[];
      if(CopyRates(symbol, PERIOD_M1, 0, 2, rates) < 2)
      {
         Print("WARNING: Failed to copy rates for ", symbol);
         continue;
      }
      
      double close_price = rates[0].close;
      long volume = rates[0].tick_volume;
      
      total_volume += (double)volume;
      total_value += close_price * volume;
      weighted_sum += close_price * volume;
      
      if(ArraySize(rates) >= 2)
      {
         if(rates[0].close > rates[1].close)
            advancing++;
         else if(rates[0].close < rates[1].close)
            declining++;
         else
            unchanged++;
      }
      
      // Simulated market cap
      total_market_cap += close_price * volume * 1000;
      processedSymbols++;
   }
   
   if(processedSymbols == 0)
   {
      Print("ERROR: No symbols processed for intraday metrics!");
      return;
   }
   
   double weighted_avg_price = 0.0;
   if(total_volume != 0)
      weighted_avg_price = weighted_sum / total_volume;
   
   double price_change_percent = 0.0;
   if(g_symbolCount > 0 && advancing > 0)
      price_change_percent = ((double)advancing / g_symbolCount) * 100.0 - 50.0;
   
   g_metricId++;
   
   string snapshot_time = FormatDateTimeISO(TimeLocal());
   
   Print("Metrics Summary:");
   Print("  - Processed: ", processedSymbols, " symbols");
   Print("  - Weighted Avg Price: ", DoubleToString(weighted_avg_price, 5));
   Print("  - Total Volume: ", DoubleToString(total_volume, 2));
   Print("  - Advancing: ", advancing, " | Declining: ", declining, " | Unchanged: ", unchanged);
   Print("  - Market Cap: ", DoubleToString(total_market_cap, 2));
   
   string json = "{\"platform\":\"" + PLATFORM + "\",\"data\":[{";
   json += "\"metric_id\":" + IntegerToString(g_metricId) + ",";
   json += "\"icb_id\":\"" + ICB_ID + "\",";
   json += "\"exchange_id\":\"" + EXCHANGE_ID + "\",";
   json += "\"snapshot_time\":\"" + snapshot_time + "\",";
   json += "\"weighted_avg_price\":" + DoubleToString(weighted_avg_price, 5) + ",";
   json += "\"price_change_percent\":" + DoubleToString(price_change_percent, 2) + ",";
   json += "\"total_volume\":" + DoubleToString(total_volume, 2) + ",";
   json += "\"total_value\":" + DoubleToString(total_value, 2) + ",";
   json += "\"advancing_stocks\":" + IntegerToString(advancing) + ",";
   json += "\"declining_stocks\":" + IntegerToString(declining) + ",";
   json += "\"unchanged_stocks\":" + IntegerToString(unchanged) + ",";
   json += "\"total_market_cap\":" + DoubleToString(total_market_cap, 2);
   json += "}]}";
   
   Print("Sending intraday metrics to API...");
   SendWebRequest("/mt5/icb_intraday_metrics", json);
   Print("=== End Intraday Metrics ===");
}

//+------------------------------------------------------------------+
//| Check and send daily metrics                                       |
//+------------------------------------------------------------------+
void CheckAndSendDailyMetrics()
{
   datetime currentDate = StringToTime(TimeToString(TimeLocal(), TIME_DATE));
   
   // Only send once per day
   if(currentDate == g_lastDailyDate)
      return;
   
   Print("=== Sending Daily Metrics ===");
   Print("Date: ", TimeToString(currentDate, TIME_DATE));
   
   g_lastDailyDate = currentDate;
   
   double open_sum = 0.0;
   double high_sum = 0.0;
   double low_sum = 0.0;
   double close_sum = 0.0;
   double total_volume = 0.0;
   double total_value = 0.0;
   int advancing = 0;
   int declining = 0;
   int unchanged = 0;
   int active_stocks = 0;
   double total_market_cap = 0.0;
   
   for(int i = 0; i < g_symbolCount; i++)
   {
      string symbol = g_symbols[i];
      
      MqlRates rates[];
      if(CopyRates(symbol, PERIOD_D1, 0, 20, rates) < 20)
      {
         Print("WARNING: Failed to copy 20 days of data for ", symbol);
         continue;
      }
      
      active_stocks++;
      
      open_sum += rates[0].open;
      high_sum += rates[0].high;
      low_sum += rates[0].low;
      close_sum += rates[0].close;
      total_volume += (double)rates[0].tick_volume;
      total_value += rates[0].close * rates[0].tick_volume;
      
      if(rates[0].close > rates[1].close)
         advancing++;
      else if(rates[0].close < rates[1].close)
         declining++;
      else
         unchanged++;
      
      total_market_cap += rates[0].close * rates[0].tick_volume * 1000;
      
      Print("  - ", symbol, " | Close: ", rates[0].close, " | Volume: ", rates[0].tick_volume);
   }
   
   if(active_stocks == 0)
   {
      Print("ERROR: No active stocks for daily metrics!");
      return;
   }
   
   double open_index = open_sum / active_stocks;
   double high_index = high_sum / active_stocks;
   double low_index = low_sum / active_stocks;
   double close_index = close_sum / active_stocks;
   
   // Calculate daily return
   MqlRates prevRates[];
   double day_return = 0.0;
   if(CopyRates(g_symbols[0], PERIOD_D1, 1, 1, prevRates) == 1)
   {
      if(prevRates[0].close != 0)
         day_return = ((close_index - prevRates[0].close) / prevRates[0].close) * 100.0;
   }
   
   // Calculate 20-day volatility
   Print("Calculating volatility...");
   double volatility = CalculateVolatility(g_symbols[0], 20);
   
   Print("Daily Metrics Summary:");
   Print("  - Active Stocks: ", active_stocks);
   Print("  - OHLC Index: O=", DoubleToString(open_index, 5), " H=", DoubleToString(high_index, 5), 
         " L=", DoubleToString(low_index, 5), " C=", DoubleToString(close_index, 5));
   Print("  - Day Return: ", DoubleToString(day_return, 2), "%");
   Print("  - Advancing: ", advancing, " | Declining: ", declining, " | Unchanged: ", unchanged);
   Print("  - Volatility (20d): ", DoubleToString(volatility, 4), "%");
   Print("  - Total Market Cap: ", DoubleToString(total_market_cap, 2));
   
   g_metricId++;
   
   // Format as ISO datetime string for daily metrics
   string trade_date = FormatDateTimeISO(currentDate);
   
   string json = "{\"platform\":\"" + PLATFORM + "\",\"data\":[{";
   json += "\"metric_id\":" + IntegerToString(g_metricId) + ",";
   json += "\"icb_id\":\"" + ICB_ID + "\",";
   json += "\"exchange_id\":\"" + EXCHANGE_ID + "\",";
   json += "\"trade_date\":\"" + trade_date + "\",";
   json += "\"open_index\":" + DoubleToString(open_index, 5) + ",";
   json += "\"high_index\":" + DoubleToString(high_index, 5) + ",";
   json += "\"low_index\":" + DoubleToString(low_index, 5) + ",";
   json += "\"close_index\":" + DoubleToString(close_index, 5) + ",";
   json += "\"day_return\":" + DoubleToString(day_return, 2) + ",";
   json += "\"day_return_vs_market\":0.0,";
   json += "\"total_volume\":" + DoubleToString(total_volume, 2) + ",";
   json += "\"total_value\":" + DoubleToString(total_value, 2) + ",";
   json += "\"total_market_cap\":" + DoubleToString(total_market_cap, 2) + ",";
   json += "\"market_weight_percent\":100.0,";
   json += "\"total_stocks\":" + IntegerToString(g_symbolCount) + ",";
   json += "\"active_stocks\":" + IntegerToString(active_stocks) + ",";
   json += "\"advancing_stocks\":" + IntegerToString(advancing) + ",";
   json += "\"declining_stocks\":" + IntegerToString(declining) + ",";
   json += "\"unchanged_stocks\":" + IntegerToString(unchanged) + ",";
   json += "\"volatility_20d\":" + DoubleToString(volatility, 4) + ",";
   json += "\"beta\":1.0,";
   json += "\"avg_pe_ratio\":15.0,";
   json += "\"avg_pb_ratio\":2.0,";
   json += "\"median_pe_ratio\":14.0";
   json += "}]}";
   
   Print("Sending daily metrics to API...");
   SendWebRequest("/mt5/icb_daily_metrics", json);
   Print("=== End Daily Metrics ===");
}

//+------------------------------------------------------------------+
//| Calculate volatility (standard deviation of returns)               |
//+------------------------------------------------------------------+
double CalculateVolatility(string symbol, int periods)
{
   MqlRates rates[];
   if(CopyRates(symbol, PERIOD_D1, 0, periods + 1, rates) < periods + 1)
      return 0.0;
   
   double returns[];
   ArrayResize(returns, periods);
   
   for(int i = 0; i < periods; i++)
   {
      if(rates[i + 1].close != 0)
         returns[i] = (rates[i].close - rates[i + 1].close) / rates[i + 1].close;
      else
         returns[i] = 0.0;
   }
   
   double sum = 0.0;
   for(int i = 0; i < periods; i++)
      sum += returns[i];
   
   double mean = sum / periods;
   
   double variance = 0.0;
   for(int i = 0; i < periods; i++)
      variance += MathPow(returns[i] - mean, 2);
   
   variance /= periods;
   
   return MathSqrt(variance) * 100.0; // Return as percentage
}

//+------------------------------------------------------------------+
//| Send web request to API                                            |
//+------------------------------------------------------------------+
void SendWebRequest(string endpoint, string json)
{
   string url = API_URL + endpoint;
   string headers = "Content-Type: application/json\r\n";
   
   Print("--- WebRequest Details ---");
   Print("URL: ", url);
   Print("JSON size: ", StringLen(json), " characters");
   
   // Validate JSON size
   if(StringLen(json) > 10000)
   {
      Print("WARNING: JSON size is large (", StringLen(json), " chars). May cause issues.");
   }
   
   // Print JSON preview (first 300 chars)
   string jsonPreview = json;
   if(StringLen(jsonPreview) > 300)
      jsonPreview = StringSubstr(json, 0, 300) + "...";
   Print("JSON: ", jsonPreview);
   
   char post_data[];
   char result_data[];
   string result_headers;
   
   int jsonLen = StringLen(json);
   StringToCharArray(json, post_data, 0, jsonLen);
   
   // Important: Remove null terminator
   int dataSize = ArraySize(post_data);
   if(dataSize > 0 && post_data[dataSize - 1] == 0)
   {
      ArrayResize(post_data, dataSize - 1);
      Print("Removed null terminator. Data size: ", ArraySize(post_data), " bytes");
   }
   
   int timeout = 10000; // Increased timeout to 10 seconds
   
   Print("Sending POST request...");
   
   ResetLastError();
   int res = WebRequest(
      "POST",
      url,
      headers,
      timeout,
      post_data,
      result_data,
      result_headers
   );
   
   int lastError = GetLastError();
   
   if(res == -1)
   {
      Print("============================================");
      Print("ERROR: WebRequest failed!");
      Print("Error Code: ", lastError);
      Print("Endpoint: ", endpoint);
      
      switch(lastError)
      {
         case 4014:
            Print("Description: URL not in allowed list");
            Print("Solution: Add '", API_URL, "' to allowed URLs");
            Print("Path: Tools -> Options -> Expert Advisors");
            Print("       Check 'Allow WebRequest for listed URLs'");
            Print("       Add: ", API_URL);
            break;
         case 4060:
            Print("Description: Function not confirmed");
            break;
         case 5200:
            Print("Description: HTTP request failed");
            break;
         case 5203:
            Print("Description: Failed to copy data");
            break;
         default:
            Print("Description: Unknown error - Check MT5 documentation");
            break;
      }
      Print("============================================");
   }
   else if(res == 1003)
   {
      Print("============================================");
      Print("ERROR: Data size too large!");
      Print("HTTP Status: ", res);
      Print("Endpoint: ", endpoint);
      Print("JSON Length: ", StringLen(json));
      Print("Solution: Reduce MAX_SYMBOLS_PER_REQUEST parameter");
      Print("Current: ", MAX_SYMBOLS_PER_REQUEST, " symbols per request");
      Print("Try: ", MAX_SYMBOLS_PER_REQUEST - 1, " or less");
      Print("============================================");
   }
   else if(res >= 200 && res < 300)
   {
      string response = CharArrayToString(result_data);
      Print("============================================");
      Print("SUCCESS!");
      Print("HTTP Status: ", res);
      Print("Endpoint: ", endpoint);
      Print("Response: ", response);
      Print("============================================");
   }
   else if(res >= 400 && res < 500)
   {
      string response = CharArrayToString(result_data);
      Print("============================================");
      Print("ERROR: Client error (4xx)!");
      Print("HTTP Status: ", res);
      Print("Endpoint: ", endpoint);
      
      if(StringLen(response) > 0)
      {
         Print("Response: ", response);
         
         // Check for common validation errors
         if(StringFind(response, "validation") >= 0 || StringFind(response, "Validation") >= 0)
         {
            Print("Issue: Data validation failed on server");
            Print("Check: Field types, required fields, data format");
         }
         if(StringFind(response, "JSON") >= 0 || StringFind(response, "json") >= 0)
         {
            Print("Issue: JSON parsing error on server");
            Print("Check: JSON format, escape characters, quotes");
         }
      }
      else
      {
         Print("Response: (empty)");
      }
      
      Print("Response Headers: ", result_headers);
      Print("============================================");
   }
   else if(res >= 500)
   {
      string response = CharArrayToString(result_data);
      Print("============================================");
      Print("ERROR: Server error (5xx)!");
      Print("HTTP Status: ", res);
      Print("Endpoint: ", endpoint);
      Print("Response: ", response);
      Print("Issue: Server-side error - Check API logs");
      Print("============================================");
   }
   else
   {
      string response = CharArrayToString(result_data);
      Print("============================================");
      Print("UNKNOWN RESPONSE!");
      Print("HTTP Status: ", res);
      Print("Endpoint: ", endpoint);
      Print("Response: ", response);
      Print("Response Headers: ", result_headers);
      Print("============================================");
   }
}
//+------------------------------------------------------------------+