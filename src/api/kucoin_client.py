"""
KuCoin API client for futures trading
"""
import ccxt
import asyncio
import pandas as pd
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import time
from loguru import logger

from ..config.settings import settings


class KuCoinFuturesClient:
    """KuCoin Futures API client with comprehensive trading functionality"""
    
    def __init__(self):
        self.exchange = None
        self.symbol = settings.trading.symbol
        self.is_connected = False
        self._initialize_exchange()
    
    def _initialize_exchange(self):
        """Initialize the KuCoin exchange connection"""
        try:
            self.exchange = ccxt.kucoinfutures({
                'apiKey': settings.kucoin.api_key,
                'secret': settings.kucoin.secret_key,
                'password': settings.kucoin.passphrase,
                'sandbox': settings.kucoin.sandbox,
                'enableRateLimit': True,
                'options': {
                    'adjustForTimeDifference': True,
                }
            })
            
            # Test connection
            self.exchange.load_markets()
            self.is_connected = True
            logger.info("KuCoin Futures API connection established successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize KuCoin exchange: {e}")
            self.is_connected = False
    
    async def get_balance(self) -> Dict:
        """Get account balance"""
        try:
            balance = self.exchange.fetch_balance()
            return {
                'total': balance.get('USDT', {}).get('total', 0),
                'free': balance.get('USDT', {}).get('free', 0),
                'used': balance.get('USDT', {}).get('used', 0)
            }
        except Exception as e:
            logger.error(f"Error fetching balance: {e}")
            return {'total': 0, 'free': 0, 'used': 0}
    
    async def get_market_data(self, timeframe: str = '1m', limit: int = 100) -> pd.DataFrame:
        """
        Fetch OHLCV market data
        
        Args:
            timeframe: Timeframe for candlesticks ('1m', '5m', '15m', '1h', '4h', '1d')
            limit: Number of candlesticks to fetch
        
        Returns:
            DataFrame with OHLCV data
        """
        try:
            ohlcv = self.exchange.fetch_ohlcv(
                symbol=self.symbol,
                timeframe=timeframe,
                limit=limit
            )
            
            df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df.set_index('timestamp', inplace=True)
            
            logger.debug(f"Fetched {len(df)} candlesticks for {self.symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Error fetching market data: {e}")
            return pd.DataFrame()
    
    async def get_ticker(self) -> Dict:
        """Get current ticker information"""
        try:
            ticker = self.exchange.fetch_ticker(self.symbol)
            return {
                'symbol': ticker['symbol'],
                'last': ticker['last'],
                'bid': ticker['bid'],
                'ask': ticker['ask'],
                'volume': ticker['quoteVolume'],
                'change': ticker['change'],
                'percentage': ticker['percentage'],
                'timestamp': ticker['timestamp']
            }
        except Exception as e:
            logger.error(f"Error fetching ticker: {e}")
            return {}
    
    async def get_order_book(self, limit: int = 20) -> Dict:
        """Get order book data"""
        try:
            order_book = self.exchange.fetch_order_book(self.symbol, limit)
            return {
                'bids': order_book['bids'][:limit],
                'asks': order_book['asks'][:limit],
                'timestamp': order_book['timestamp']
            }
        except Exception as e:
            logger.error(f"Error fetching order book: {e}")
            return {'bids': [], 'asks': [], 'timestamp': None}
    
    async def place_market_order(self, side: str, amount: float, reduce_only: bool = False) -> Dict:
        """
        Place a market order
        
        Args:
            side: 'buy' or 'sell'
            amount: Order amount in base currency
            reduce_only: Whether this is a reduce-only order
        
        Returns:
            Order information
        """
        try:
            params = {}
            if reduce_only:
                params['reduceOnly'] = True
            
            order = self.exchange.create_market_order(
                symbol=self.symbol,
                side=side,
                amount=amount,
                params=params
            )
            
            logger.info(f"Market order placed: {side} {amount} {self.symbol}")
            return order
            
        except Exception as e:
            logger.error(f"Error placing market order: {e}")
            return {}
    
    async def place_limit_order(self, side: str, amount: float, price: float, reduce_only: bool = False) -> Dict:
        """
        Place a limit order
        
        Args:
            side: 'buy' or 'sell'
            amount: Order amount in base currency
            price: Order price
            reduce_only: Whether this is a reduce-only order
        
        Returns:
            Order information
        """
        try:
            params = {}
            if reduce_only:
                params['reduceOnly'] = True
            
            order = self.exchange.create_limit_order(
                symbol=self.symbol,
                side=side,
                amount=amount,
                price=price,
                params=params
            )
            
            logger.info(f"Limit order placed: {side} {amount} {self.symbol} @ {price}")
            return order
            
        except Exception as e:
            logger.error(f"Error placing limit order: {e}")
            return {}
    
    async def place_stop_order(self, side: str, amount: float, stop_price: float, reduce_only: bool = True) -> Dict:
        """
        Place a stop-loss order
        
        Args:
            side: 'buy' or 'sell'
            amount: Order amount
            stop_price: Stop trigger price
            reduce_only: Whether this is a reduce-only order
        
        Returns:
            Order information
        """
        try:
            params = {
                'stopPrice': stop_price,
                'reduceOnly': reduce_only
            }
            
            order = self.exchange.create_order(
                symbol=self.symbol,
                type='stop',
                side=side,
                amount=amount,
                price=None,
                params=params
            )
            
            logger.info(f"Stop order placed: {side} {amount} {self.symbol} @ stop {stop_price}")
            return order
            
        except Exception as e:
            logger.error(f"Error placing stop order: {e}")
            return {}
    
    async def get_positions(self) -> List[Dict]:
        """Get current positions"""
        try:
            positions = self.exchange.fetch_positions([self.symbol])
            active_positions = [pos for pos in positions if pos['contracts'] > 0]
            
            logger.debug(f"Found {len(active_positions)} active positions")
            return active_positions
            
        except Exception as e:
            logger.error(f"Error fetching positions: {e}")
            return []
    
    async def get_open_orders(self) -> List[Dict]:
        """Get open orders"""
        try:
            orders = self.exchange.fetch_open_orders(self.symbol)
            logger.debug(f"Found {len(orders)} open orders")
            return orders
            
        except Exception as e:
            logger.error(f"Error fetching open orders: {e}")
            return []
    
    async def cancel_order(self, order_id: str) -> bool:
        """Cancel an order"""
        try:
            self.exchange.cancel_order(order_id, self.symbol)
            logger.info(f"Order {order_id} cancelled successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error cancelling order {order_id}: {e}")
            return False
    
    async def cancel_all_orders(self) -> bool:
        """Cancel all open orders"""
        try:
            orders = await self.get_open_orders()
            for order in orders:
                await self.cancel_order(order['id'])
            
            logger.info(f"Cancelled {len(orders)} orders")
            return True
            
        except Exception as e:
            logger.error(f"Error cancelling all orders: {e}")
            return False
    
    async def close_position(self, position_side: str = None) -> bool:
        """
        Close current position
        
        Args:
            position_side: 'long' or 'short', if None closes all positions
        
        Returns:
            Success status
        """
        try:
            positions = await self.get_positions()
            
            for position in positions:
                if position_side and position['side'] != position_side:
                    continue
                
                size = abs(position['contracts'])
                side = 'sell' if position['side'] == 'long' else 'buy'
                
                await self.place_market_order(side, size, reduce_only=True)
                logger.info(f"Closed {position['side']} position of size {size}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error closing position: {e}")
            return False
    
    def get_trading_fees(self) -> Dict:
        """Get trading fees information"""
        try:
            markets = self.exchange.load_markets()
            market_info = markets.get(self.symbol, {})
            
            return {
                'maker': market_info.get('maker', 0.0002),
                'taker': market_info.get('taker', 0.0006)
            }
        except Exception as e:
            logger.error(f"Error fetching trading fees: {e}")
            return {'maker': 0.0002, 'taker': 0.0006}
    
    async def get_funding_rate(self) -> float:
        """Get current funding rate"""
        try:
            funding = self.exchange.fetch_funding_rate(self.symbol)
            return funding.get('fundingRate', 0.0)
        except Exception as e:
            logger.error(f"Error fetching funding rate: {e}")
            return 0.0