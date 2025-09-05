import requests
import time
from typing import Dict, List, Any, Optional

class APIResponse:
    def __init__(self, status: str, message: str = None, data: Any = None, 
                 execution_time_ms: float = 0, timestamp: str = None):
        self.status = status
        self.message = message
        self.data = data
        self.execution_time_ms = execution_time_ms
        self.timestamp = timestamp or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    
    def to_dict(self):
        return {
            "status": self.status,
            "message": self.message,
            "data": self.data,
            "execution_time_ms": self.execution_time_ms,
            "timestamp": self.timestamp
        }

class ErrorResponse:
    def __init__(self, status: str, error: str, message: str, timestamp: str = None):
        self.status = status
        self.error = error
        self.message = message
        self.timestamp = timestamp or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    
    def to_dict(self):
        return {
            "status": self.status,
            "error": self.error,
            "message": self.message,
            "timestamp": self.timestamp
        }


def fectch_index_group_symbol(index):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0 Safari/537.36"
    }
    url = f"https://iboard-query.ssi.com.vn/stock/group/{index}"

    response = requests.get(url, headers=headers)

    if response.status_code != 200:
        raise Exception(f"Failed to fetch index group symbol: {response.status_code}")

    data = response.json()
    return data.get("data", [])