"""
KuCoin Futures API Client
Handles all interactions with KuCoin Futures API
"""

import time
import hmac
import hashlib
import base64
import requests
import pandas as pd
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta

from ..utils.logger import get_logger


class KuCoinFuturesClient:
    """KuCoin Futures API Client"""
    
    # API Endpoints
    PRODUCTION_URL = "https://api-futures.kucoin.com"
    SANDBOX_URL = "https://api-sandbox-futures.kucoin.com"
    
    def __init__(
        self,
        api_key: str,
        api_secret: str,
        api_passphrase: str,
        sandbox: bool = True
    ):
        """
        Initialize KuCoin Futures client
        
        Args:
            api_key: KuCoin API key
            api_secret: KuCoin API secret
            api_passphrase: KuCoin API passphrase
            sandbox: Use sandbox environment
        """
        self.api_key = api_key
        self.api_secret = api_secret
        self.api_passphrase = api_passphrase
        self.base_url = self.SANDBOX_URL if sandbox else self.PRODUCTION_URL
        self.logger = get_logger()
        
        self.logger.info(f"Initialized KuCoin Futures Client ({'Sandbox' if sandbox else 'Production'})")
    
    def _generate_signature(
        self,
        timestamp: str,
        method: str,
        endpoint: str,
        body: str = ""
    ) -> Tuple[str, str]:
        """
        Generate API signature
        
        Args:
            timestamp: Request timestamp
            method: HTTP method
            endpoint: API endpoint
            body: Request body
            
        Returns:
            Tuple of (signature, passphrase)
        """
        # Create signature string
        str_to_sign = timestamp + method + endpoint + body
        
        # Generate signature
        signature = base64.b64encode(
            hmac.new(
                self.api_secret.encode('utf-8'),
                str_to_sign.encode('utf-8'),
                hashlib.sha256
            ).digest()
        ).decode('utf-8')
        
        # Generate passphrase
        passphrase = base64.b64encode(
            hmac.new(
                self.api_secret.encode('utf-8'),
                self.api_passphrase.encode('utf-8'),
                hashlib.sha256
            ).digest()
        ).decode('utf-8')
        
        return signature, passphrase
    
    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        data: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Make authenticated API request
        
        Args:
            method: HTTP method
            endpoint: API endpoint
            params: Query parameters
            data: Request body
            
        Returns:
            API response
        """
        timestamp = str(int(time.time() * 1000))
        
        # Prepare body
        body = ""
        if data:
            import json
            body = json.dumps(data)
        
        # Generate signature
        signature, passphrase = self._generate_signature(
            timestamp, method, endpoint, body
        )
        
        # Prepare headers
        headers = {
            "KC-API-KEY": self.api_key,
            "KC-API-SIGN": signature,
            "KC-API-TIMESTAMP": timestamp,
            "KC-API-PASSPHRASE": passphrase,
            "KC-API-KEY-VERSION": "2",
            "Content-Type": "application/json"
        }
        
        # Make request
        url = self.base_url + endpoint
        
        try:
            if method == "GET":
                response = requests.get(url, headers=headers, params=params)
            elif method == "POST":
                response = requests.post(url, headers=headers, json=data)
            elif method == "DELETE":
                response = requests.delete(url, headers=headers, params=params)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
            
            response.raise_for_status()
            return response.json()
        
        except requests.exceptions.RequestException as e:
            self.logger.error(f"API request failed: {e}")
            raise
    
    def get_account_overview(self) -> Dict[str, Any]:
        """
        Get account overview
        
        Returns:
            Account information
        """
        endpoint = "/api/v1/account-overview"
        response = self._request("GET", endpoint)
        
        if response.get('code') == '200000':
            return response.get('data', {})
        else:
            self.logger.error(f"Failed to get account overview: {response}")
            return {}
    
    def get_position(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Get current position for symbol
        
        Args:
            symbol: Trading symbol
            
        Returns:
            Position information or None
        """
        endpoint = "/api/v1/position"
        params = {"symbol": symbol}
        response = self._request("GET", endpoint, params=params)
        
        if response.get('code') == '200000':
            return response.get('data')
        else:
            self.logger.error(f"Failed to get position: {response}")
            return None
    
    def get_klines(
        self,
        symbol: str,
        granularity: int = 1,
        from_time: Optional[int] = None,
        to_time: Optional[int] = None
    ) -> pd.DataFrame:
        """
        Get historical kline/candlestick data
        
        Args:
            symbol: Trading symbol
            granularity: Granularity in minutes (1, 5, 15, 30, 60, 120, 240, 480, 720, 1440, 10080)
            from_time: Start time (Unix timestamp in milliseconds)
            to_time: End time (Unix timestamp in milliseconds)
            
        Returns:
            DataFrame with OHLCV data
        """
        endpoint = "/api/v1/kline/query"
        
        params = {
            "symbol": symbol,
            "granularity": granularity
        }
        
        if from_time:
            params['from'] = from_time
        if to_time:
            params['to'] = to_time
        
        response = self._request("GET", endpoint, params=params)
        
        if response.get('code') == '200000':
            data = response.get('data', [])
            
            if not data:
                return pd.DataFrame()
            
            # Convert to DataFrame
            df = pd.DataFrame(data, columns=['time', 'open', 'high', 'low', 'close', 'volume'])
            df['time'] = pd.to_datetime(df['time'], unit='ms')
            df = df.set_index('time')
            
            # Convert to numeric
            for col in ['open', 'high', 'low', 'close', 'volume']:
                df[col] = pd.to_numeric(df[col])
            
            return df.sort_index()
        else:
            self.logger.error(f"Failed to get klines: {response}")
            return pd.DataFrame()
    
    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str = "market",
        size: Optional[int] = None,
        price: Optional[float] = None,
        leverage: int = 1,
        stop_loss: Optional[float] = None,
        take_profit: Optional[float] = None
    ) -> Optional[str]:
        """
        Place an order
        
        Args:
            symbol: Trading symbol
            side: 'buy' or 'sell'
            order_type: 'market' or 'limit'
            size: Order size (number of contracts)
            price: Limit price (for limit orders)
            leverage: Leverage multiplier
            stop_loss: Stop loss price
            take_profit: Take profit price
            
        Returns:
            Order ID or None
        """
        endpoint = "/api/v1/orders"
        
        data = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "leverage": leverage
        }
        
        if size:
            data['size'] = size
        if price and order_type == 'limit':
            data['price'] = price
        if stop_loss:
            data['stopLoss'] = stop_loss
        if take_profit:
            data['takeProfit'] = take_profit
        
        response = self._request("POST", endpoint, data=data)
        
        if response.get('code') == '200000':
            order_id = response.get('data', {}).get('orderId')
            self.logger.trade(f"Order placed: {side} {size} {symbol} @ {price if price else 'market'} | ID: {order_id}")
            return order_id
        else:
            self.logger.error(f"Failed to place order: {response}")
            return None
    
    def cancel_order(self, order_id: str) -> bool:
        """
        Cancel an order
        
        Args:
            order_id: Order ID to cancel
            
        Returns:
            True if successful
        """
        endpoint = f"/api/v1/orders/{order_id}"
        response = self._request("DELETE", endpoint)
        
        if response.get('code') == '200000':
            self.logger.info(f"Order cancelled: {order_id}")
            return True
        else:
            self.logger.error(f"Failed to cancel order: {response}")
            return False
    
    def get_order_status(self, order_id: str) -> Optional[Dict[str, Any]]:
        """
        Get order status
        
        Args:
            order_id: Order ID
            
        Returns:
            Order information or None
        """
        endpoint = f"/api/v1/orders/{order_id}"
        response = self._request("GET", endpoint)
        
        if response.get('code') == '200000':
            return response.get('data')
        else:
            self.logger.error(f"Failed to get order status: {response}")
            return None
    
    def get_ticker(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Get current ticker information
        
        Args:
            symbol: Trading symbol
            
        Returns:
            Ticker data or None
        """
        endpoint = "/api/v1/ticker"
        params = {"symbol": symbol}
        response = self._request("GET", endpoint, params=params)
        
        if response.get('code') == '200000':
            return response.get('data')
        else:
            self.logger.error(f"Failed to get ticker: {response}")
            return None
    
    def get_orderbook(self, symbol: str, depth: int = 20) -> Optional[Dict[str, Any]]:
        """
        Get orderbook data
        
        Args:
            symbol: Trading symbol
            depth: Orderbook depth (20 or 100)
            
        Returns:
            Orderbook data or None
        """
        endpoint = f"/api/v1/level2/depth{depth}"
        params = {"symbol": symbol}
        response = self._request("GET", endpoint, params=params)
        
        if response.get('code') == '200000':
            return response.get('data')
        else:
            self.logger.error(f"Failed to get orderbook: {response}")
            return None
    
    def get_recent_trades(self, symbol: str) -> List[Dict[str, Any]]:
        """
        Get recent trade history
        
        Args:
            symbol: Trading symbol
            
        Returns:
            List of recent trades
        """
        endpoint = "/api/v1/trade/history"
        params = {"symbol": symbol}
        response = self._request("GET", endpoint, params=params)
        
        if response.get('code') == '200000':
            return response.get('data', [])
        else:
            self.logger.error(f"Failed to get recent trades: {response}")
            return []
