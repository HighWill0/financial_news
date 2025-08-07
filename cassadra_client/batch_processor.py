# Example: Modified endpoint with database insertion
# Add this to your main.py imports:
# from cassadra_client.api_integration import APIDataInserter

# Example modification for vietnambiz endpoint:
"""
@app.get("/vietnambiz")
def get_vnb_news(start: Optional[str] = Query(None), end: Optional[str] = Query(None)):
    '''
    start & end format: yyyy-mm-dd (ISO format)
    '''
    results = []
    if start and end:
        try:
            # Parse input as yyyy-mm-dd
            start_dt = datetime.strptime(start, "%Y-%m-%d")
            end_dt = datetime.strptime(end, "%Y-%m-%d")
            for single_date in daterange(start_dt, end_dt):
                date_str = single_date.strftime("%d-%m-%Y")
                results.extend(fetch_vnb_news(date_str))
        except ValueError:
            return {"error": "Invalid date format. Use yyyy-mm-dd."}
    else:
        results = fetch_vnb_news()

    response = {"source": "Vietnambiz", "articles": results}
    
    # Insert data into Cassandra
    try:
        inserter = APIDataInserter()
        inserted_count = inserter.process_vietnambiz_data(response)
        response["database_status"] = {"inserted": inserted_count, "status": "success"}
    except Exception as e:
        response["database_status"] = {"error": str(e), "status": "failed"}
        
    return response
"""

# Example of standalone script to process all APIs and insert to database:

import requests
import time
from cassadra_client.api_integration import APIDataInserter
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def process_all_apis():
    """Process all API endpoints and insert data to Cassandra"""
    
    base_url = "http://localhost:8000"  # Change to your FastAPI server URL
    inserter = APIDataInserter()
    
    # List of endpoints to process
    endpoints = [
        {
            "url": f"{base_url}/vietnambiz",
            "processor": inserter.process_vietnambiz_data,
            "name": "Vietnambiz News"
        },
        {
            "url": f"{base_url}/vietstock", 
            "processor": inserter.process_vietstock_data,
            "name": "Vietstock News"
        },
        {
            "url": f"{base_url}/cafef",
            "processor": inserter.process_cafef_data,
            "name": "Cafef News"
        },
        {
            "url": f"{base_url}/top_sectors",
            "processor": inserter.process_top_sectors_data,
            "name": "Top Sectors"
        },
        {
            "url": f"{base_url}/top_netforeign",
            "processor": inserter.process_top_netforeign_data,
            "name": "Top Net Foreign"
        },
        {
            "url": f"{base_url}/top_interested_stocks",
            "processor": inserter.process_top_interested_stocks_data,
            "name": "Top Interested Stocks"
        },
        {
            "url": f"{base_url}/khoi_tu_doanh",
            "processor": inserter.process_khoi_tu_doanh_data,
            "name": "Khoi Tu Doanh"
        },
        {
            "url": f"{base_url}/khoi_ngoai",
            "processor": inserter.process_khoi_ngoai_data,
            "name": "Khoi Ngoai"
        },
        {
            "url": f"{base_url}/index_summary",
            "processor": inserter.process_index_summary_data,
            "name": "Index Summary"
        },
        {
            "url": f"{base_url}/index_fluctuation",
            "processor": inserter.process_index_fluctuation_data,
            "name": "Index Fluctuation"
        },
        {
            "url": f"{base_url}/top_news",
            "processor": inserter.process_top_news_data,
            "name": "Top News"
        }
    ]
    
    success_count = 0
    total_count = len(endpoints)
    
    for endpoint in endpoints:
        try:
            logger.info(f"Processing {endpoint['name']}...")
            
            # Fetch data from API
            response = requests.get(endpoint['url'], timeout=300)
            response.raise_for_status()
            
            # Process and insert to database
            result = endpoint['processor'](response.json())
            
            logger.info(f"✅ {endpoint['name']}: Successfully processed")
            success_count += 1
            
            # Small delay between requests
            time.sleep(1)
            
        except requests.exceptions.RequestException as e:
            logger.error(f"❌ {endpoint['name']}: API request failed - {e}")
        except Exception as e:
            logger.error(f"❌ {endpoint['name']}: Processing failed - {e}")
    
    logger.info(f"Processing completed: {success_count}/{total_count} endpoints successful")

if __name__ == "__main__":
    process_all_apis()
