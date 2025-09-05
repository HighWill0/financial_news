import requests
import time
from typing import Dict, List, Any, Optional

def fetch_exchange_summary() -> List[Dict[str, Any]]:
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0 Safari/537.36"
    }
    exchange_list = ["hnx", "hose", "upcom"]
    data = []
    for exchange in exchange_list:
        url = f"https://iboard-query.ssi.com.vn/stock/exchange/{exchange}?boardId=MAIN"
        response = requests.get(url, headers=headers)
        if response.status_code != 200:
            raise Exception(f"Failed to fetch exchange summary for {exchange}: {response.status_code}")
        data.append({"exchange": exchange, "data": response.json().get("data", [])})
    
    return data