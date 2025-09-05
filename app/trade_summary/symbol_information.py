import time
import asyncio
import aiohttp
from typing import Dict, List, Any, Optional
from robyn import Robyn
from robyn.responses import Response
import json

app = Robyn(__file__)

# Response models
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

async def fetch_symbol_information(symbol: str) -> tuple[Optional[Dict], float]:
    """Fetch detailed information about a specific stock symbol"""
    start_time = time.time()
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0 Safari/537.36"
    }
    
    url = f"https://iboard-query.ssi.com.vn/stock/{symbol}?boardId=MAIN"
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers, timeout=30) as response:
                if response.status != 200:
                    raise Exception(f"API returned status code: {response.status}")
                
                data = await response.json()
                execution_time = (time.time() - start_time) * 1000  # Convert to ms
                
                return data.get("data"), execution_time
                
    except Exception as e:
        execution_time = (time.time() - start_time) * 1000
        raise Exception(f"Failed to fetch symbol information: {str(e)}")

# Route handlers

@app.get("/health")
async def health_check(request):
    """Health check endpoint"""
    response_data = {
        "status": "healthy",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "service": "symbol-information-api",
        "version": "1.0.0"
    }
    
    return Response(
        status_code=200,
        headers={"Content-Type": "application/json"},
        description=json.dumps(response_data)
    )

@app.get("/api/v1/symbols/:symbol")
async def get_symbol_information(request):
    """Get single symbol information"""
    symbol = request.path_params.get("symbol")
    
    if not symbol:
        error_response = ErrorResponse(
            status="error",
            error="MISSING_PARAMETER",
            message="Symbol parameter is required"
        )
        return Response(
            status_code=400,
            headers={"Content-Type": "application/json"},
            description=json.dumps(error_response.to_dict())
        )
    
    try:
        symbol_data, execution_time = await fetch_symbol_information(symbol)
        
        api_response = APIResponse(
            status="success",
            message=f"Successfully fetched information for symbol: {symbol}",
            data=symbol_data,
            execution_time_ms=execution_time
        )
        
        return Response(
            status_code=200,
            headers={"Content-Type": "application/json"},
            description=json.dumps(api_response.to_dict())
        )
        
    except Exception as e:
        error_response = ErrorResponse(
            status="error",
            error="FETCH_ERROR",
            message=str(e)
        )
        return Response(
            status_code=500,
            headers={"Content-Type": "application/json"},
            description=json.dumps(error_response.to_dict())
        )

@app.post("/api/v1/symbols/multiple")
async def get_multiple_symbols(request):
    """Get multiple symbols information"""
    try:
        # Parse JSON body
        body = json.loads(request.body)
        symbols = body.get("symbols", [])
        
        if not symbols:
            error_response = ErrorResponse(
                status="error",
                error="EMPTY_SYMBOLS",
                message="Symbols array cannot be empty"
            )
            return Response(
                status_code=400,
                headers={"Content-Type": "application/json"},
                description=json.dumps(error_response.to_dict())
            )
        
        start_time = time.time()
        results = {}
        errors = {}
        
        # Create tasks for concurrent execution
        tasks = []
        for symbol in symbols:
            task = fetch_symbol_information(symbol)
            tasks.append((symbol, task))
        
        # Execute all tasks concurrently
        for symbol, task in tasks:
            try:
                symbol_data, _ = await task
                results[symbol] = symbol_data
            except Exception as e:
                errors[symbol] = str(e)
        
        execution_time = (time.time() - start_time) * 1000
        
        response_data = {
            "symbols": results,
            "errors": errors,
            "summary": {
                "total_requested": len(symbols),
                "successful": len(results),
                "failed": len(errors)
            }
        }
        
        api_response = APIResponse(
            status="success",
            message=f"Processed {len(symbols)} symbols",
            data=response_data,
            execution_time_ms=execution_time
        )
        
        return Response(
            status_code=200,
            headers={"Content-Type": "application/json"},
            description=json.dumps(api_response.to_dict())
        )
        
    except json.JSONDecodeError:
        error_response = ErrorResponse(
            status="error",
            error="INVALID_JSON",
            message="Invalid JSON format"
        )
        return Response(
            status_code=400,
            headers={"Content-Type": "application/json"},
            description=json.dumps(error_response.to_dict())
        )
    except Exception as e:
        error_response = ErrorResponse(
            status="error",
            error="INTERNAL_ERROR",
            message=str(e)
        )
        return Response(
            status_code=500,
            headers={"Content-Type": "application/json"},
            description=json.dumps(error_response.to_dict())
        )

# CORS middleware
@app.before_request
async def add_cors_headers(request):
    return {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
        "Access-Control-Allow-Headers": "Origin, Content-Type, Content-Length, Accept-Encoding, Authorization"
    }

@app.options("/*")
async def handle_options(request):
    return Response(
        status_code=204,
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
            "Access-Control-Allow-Headers": "Origin, Content-Type, Content-Length, Accept-Encoding, Authorization"
        }
    )

if __name__ == "__main__":
    print("Starting Symbol Information API server on :8080")
    print("Health check: http://localhost:8080/health")
    print("API documentation:")
    print("  GET  /api/v1/symbols/:symbol     - Get single symbol info")
    print("  POST /api/v1/symbols/multiple    - Get multiple symbols info")
    
    app.start(host="0.0.0.0", port=8080)


async def symbol_general_information():
    """Fetch general information about a stock symbol"""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0 Safari/537.36"
    }

    url = "https://iboard-query.ssi.com.vn/stock/stock-info"

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers, timeout=30) as response:
                if response.status != 200:
                    raise Exception(f"API returned status code: {response.status}")
                
                data = await response.json()                
                return data.get("data")
    except Exception as e:
        raise Exception(f"Failed to fetch general information") 