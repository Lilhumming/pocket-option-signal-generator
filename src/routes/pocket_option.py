import asyncio
import os
from datetime import datetime
from flask import Blueprint, jsonify, request
from pocketoptionapi_async import AsyncPocketOptionClient
import pandas as pd

pocket_option_bp = Blueprint('pocket_option', __name__)

# Global client instance (will be initialized with SSID from environment variable)
client = None
client_lock = asyncio.Lock()

def get_ssid():
    """Get SSID from environment variable"""
    ssid = os.getenv('POCKET_OPTION_SSID', '')
    if not ssid:
        # For demo purposes, we'll use a placeholder
        # In production, this should be set via environment variable
        return None
    return ssid

async def get_client():
    """Get or create the Pocket Option client"""
    global client
    async with client_lock:
        if client is None:
            ssid = get_ssid()
            if ssid:
                client = AsyncPocketOptionClient(ssid, is_demo=True, enable_logging=True)
                await client.connect()
            else:
                # Create a demo client without SSID for testing
                # Note: This will have limited functionality
                client = AsyncPocketOptionClient("demo", is_demo=True, enable_logging=True)
                try:
                    await client.connect()
                except Exception as e:
                    print(f"Failed to connect to Pocket Option: {e}")
        return client

@pocket_option_bp.route('/assets', methods=['GET'])
def get_assets():
    """Get list of available currency pairs/assets"""
    # Common Pocket Option assets
    assets = [
        {"symbol": "EURUSD_otc", "name": "EUR/USD OTC"},
        {"symbol": "GBPUSD_otc", "name": "GBP/USD OTC"},
        {"symbol": "USDJPY_otc", "name": "USD/JPY OTC"},
        {"symbol": "AUDUSD_otc", "name": "AUD/USD OTC"},
        {"symbol": "USDCAD_otc", "name": "USD/CAD OTC"},
        {"symbol": "USDCHF_otc", "name": "USD/CHF OTC"},
        {"symbol": "NZDUSD_otc", "name": "NZD/USD OTC"},
        {"symbol": "EURGBP_otc", "name": "EUR/GBP OTC"},
        {"symbol": "EURJPY_otc", "name": "EUR/JPY OTC"},
        {"symbol": "GBPJPY_otc", "name": "GBP/JPY OTC"},
    ]
    return jsonify({"assets": assets})

@pocket_option_bp.route('/candles', methods=['GET'])
def get_candles():
    """Get historical candle data for a specific asset"""
    asset = request.args.get('asset', 'EURUSD_otc')
    timeframe = int(request.args.get('timeframe', 60))
    count = int(request.args.get('count', 100))
    
    async def fetch_candles():
        try:
            client_instance = await get_client()
            candles = await client_instance.get_candles(asset, timeframe, count)
            
            # Convert candles to list of dictionaries
            candle_data = []
            for candle in candles:
                candle_data.append({
                    "time": int(candle.time.timestamp() * 1000) if hasattr(candle.time, 'timestamp') else candle.time,
                    "open": float(candle.open),
                    "high": float(candle.high),
                    "low": float(candle.low),
                    "close": float(candle.close),
                    "volume": float(candle.volume) if hasattr(candle, 'volume') else 0
                })
            
            return {"candles": candle_data, "asset": asset, "timeframe": timeframe}
        except Exception as e:
            print(f"Error fetching candles: {e}")
            # Return mock data for demonstration
            return generate_mock_candles(asset, timeframe, count)
    
    result = asyncio.run(fetch_candles())
    return jsonify(result)

@pocket_option_bp.route('/balance', methods=['GET'])
def get_balance():
    """Get current account balance"""
    async def fetch_balance():
        try:
            client_instance = await get_client()
            balance = await client_instance.get_balance()
            return {
                "balance": float(balance.balance),
                "currency": balance.currency,
                "is_demo": balance.is_demo
            }
        except Exception as e:
            print(f"Error fetching balance: {e}")
            # Return mock balance for demonstration
            return {
                "balance": 10000.0,
                "currency": "USD",
                "is_demo": True
            }
    
    result = asyncio.run(fetch_balance())
    return jsonify(result)

@pocket_option_bp.route('/signal', methods=['POST'])
def generate_signal():
    """Generate a trading signal based on user input"""
    data = request.json
    asset = data.get('asset', 'EURUSD_otc')
    duration = int(data.get('duration', 60))
    direction = data.get('direction', 'CALL')
    
    # Generate signal
    signal = {
        "id": datetime.now().strftime("%Y%m%d%H%M%S%f"),
        "asset": asset,
        "duration": duration,
        "direction": direction,
        "timestamp": datetime.now().isoformat(),
        "status": "active"
    }
    
    return jsonify({"signal": signal})

def generate_mock_candles(asset, timeframe, count):
    """Generate mock candle data for demonstration purposes"""
    import random
    from datetime import datetime, timedelta
    
    base_price = 1.1000  # Base price for EUR/USD
    candles = []
    current_time = datetime.now()
    
    for i in range(count):
        time = current_time - timedelta(seconds=timeframe * (count - i))
        open_price = base_price + random.uniform(-0.001, 0.001)
        close_price = open_price + random.uniform(-0.0005, 0.0005)
        high_price = max(open_price, close_price) + random.uniform(0, 0.0003)
        low_price = min(open_price, close_price) - random.uniform(0, 0.0003)
        
        candles.append({
            "time": int(time.timestamp() * 1000),
            "open": round(open_price, 5),
            "high": round(high_price, 5),
            "low": round(low_price, 5),
            "close": round(close_price, 5),
            "volume": random.randint(100, 1000)
        })
        
        base_price = close_price
    
    return {"candles": candles, "asset": asset, "timeframe": timeframe}

