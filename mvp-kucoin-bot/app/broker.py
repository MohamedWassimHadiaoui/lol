"""Broker classes for paper and live trading."""

import time
import hmac
import hashlib
import base64
import requests
from typing import Dict, Optional, List
import logging

logger = logging.getLogger(__name__)

class BaseBroker:
    """Base broker class."""
    
    def __init__(self, config):
        self.config = config
        self.positions = {}  # symbol -> position dict
        self.trade_log = []
        self.equity = 10000.0  # Starting equity
        self.initial_equity = 10000.0
    
    def get_equity(self) -> float:
        """Get current account equity."""
        return self.equity
    
    def get_position(self, symbol: str) -> Optional[Dict]:
        """Get current position for symbol."""
        return self.positions.get(symbol)
    
    def get_all_positions(self) -> Dict[str, Dict]:
        """Get all current positions."""
        return self.positions.copy()
    
    def get_trade_log(self) -> List[Dict]:
        """Get trade history."""
        return self.trade_log.copy()
    
    def calculate_unrealized_pnl(self, symbol: str, current_price: float) -> float:
        """Calculate unrealized PnL for a position."""
        position = self.get_position(symbol)
        if not position:
            return 0.0
        
        entry_price = position['entry_price']
        size = position['size']
        side = position['side']
        
        if side == "BUY":
            return (current_price - entry_price) * size
        else:  # SELL
            return (entry_price - current_price) * size
    
    def log_trade(self, symbol: str, side: str, size: int, price: float, 
                  pnl: float = 0.0, trade_type: str = "OPEN"):
        """Log a trade to the trade history."""
        trade = {
            'timestamp': time.time(),
            'symbol': symbol,
            'side': side,
            'size': size,
            'price': price,
            'pnl': pnl,
            'type': trade_type
        }
        self.trade_log.append(trade)
        logger.info(f"Trade logged: {trade_type} {side} {size} {symbol} @ {price:.4f} PnL: {pnl:.2f}")


class PaperBroker(BaseBroker):
    """Paper trading broker for simulation."""
    
    def __init__(self, config):
        super().__init__(config)
        logger.info("Initialized Paper Broker")
    
    def place_order(self, symbol: str, side: str, size: int, price: float) -> bool:
        """Place a paper trade order."""
        try:
            # Check if we have an existing position
            existing_position = self.get_position(symbol)
            
            if existing_position:
                # Close existing position
                self.close_position(symbol, price)
            
            # Open new position
            position = {
                'symbol': symbol,
                'side': side,
                'size': size,
                'entry_price': price,
                'entry_time': time.time(),
                'stop_loss': 0.0,  # Will be set by risk manager
                'take_profit': 0.0  # Will be set by risk manager
            }
            
            self.positions[symbol] = position
            self.log_trade(symbol, side, size, price, trade_type="OPEN")
            
            logger.info(f"Paper order placed: {side} {size} {symbol} @ {price:.4f}")
            return True
            
        except Exception as e:
            logger.error(f"Error placing paper order: {e}")
            return False
    
    def close_position(self, symbol: str, price: float) -> bool:
        """Close a paper position."""
        try:
            position = self.get_position(symbol)
            if not position:
                return False
            
            # Calculate realized PnL
            entry_price = position['entry_price']
            size = position['size']
            side = position['side']
            
            if side == "BUY":
                pnl = (price - entry_price) * size
            else:  # SELL
                pnl = (entry_price - price) * size
            
            # Update equity
            self.equity += pnl
            
            # Log the trade
            self.log_trade(symbol, side, size, price, pnl, "CLOSE")
            
            # Remove position
            del self.positions[symbol]
            
            logger.info(f"Paper position closed: {symbol} @ {price:.4f} PnL: {pnl:.2f}")
            return True
            
        except Exception as e:
            logger.error(f"Error closing paper position: {e}")
            return False
    
    def update_position(self, symbol: str, stop_loss: float = None, 
                       take_profit: float = None) -> bool:
        """Update position stop loss and take profit levels."""
        try:
            position = self.get_position(symbol)
            if not position:
                return False
            
            if stop_loss is not None:
                position['stop_loss'] = stop_loss
            if take_profit is not None:
                position['take_profit'] = take_profit
            
            return True
            
        except Exception as e:
            logger.error(f"Error updating position: {e}")
            return False


class LiveBroker(BaseBroker):
    """Live trading broker for KuCoin Futures."""
    
    def __init__(self, config):
        super().__init__(config)
        self.api_key = config.KUCOIN_API_KEY
        self.api_secret = config.KUCOIN_API_SECRET
        self.api_passphrase = config.KUCOIN_API_PASSPHRASE
        self.base_url = config.KUCOIN_BASE_URL
        
        # Validate credentials
        if not all([self.api_key, self.api_secret, self.api_passphrase]):
            raise ValueError("Live trading requires valid KuCoin API credentials")
        
        logger.info("Initialized Live Broker")
    
    def _generate_signature(self, timestamp: str, method: str, endpoint: str, 
                           body: str = "") -> str:
        """Generate KuCoin API signature."""
        message = timestamp + method + endpoint + body
        signature = base64.b64encode(
            hmac.new(
                self.api_secret.encode('utf-8'),
                message.encode('utf-8'),
                hashlib.sha256
            ).digest()
        ).decode('utf-8')
        return signature
    
    def _get_headers(self, method: str, endpoint: str, body: str = "") -> Dict[str, str]:
        """Generate request headers with authentication."""
        timestamp = str(int(time.time() * 1000))
        signature = self._generate_signature(timestamp, method, endpoint, body)
        
        return {
            'KC-API-KEY': self.api_key,
            'KC-API-SIGN': signature,
            'KC-API-TIMESTAMP': timestamp,
            'KC-API-PASSPHRASE': self.api_passphrase,
            'KC-API-KEY-VERSION': '2',
            'Content-Type': 'application/json'
        }
    
    def get_account_info(self) -> Optional[Dict]:
        """Get account information."""
        try:
            endpoint = '/api/v1/account-overview'
            url = self.base_url + endpoint
            headers = self._get_headers('GET', endpoint)
            
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            if data['code'] == '200000':
                return data['data']
            else:
                logger.error(f"API error: {data}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting account info: {e}")
            return None
    
    def get_positions(self) -> List[Dict]:
        """Get current positions from KuCoin."""
        try:
            endpoint = '/api/v1/positions'
            url = self.base_url + endpoint
            headers = self._get_headers('GET', endpoint)
            
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            if data['code'] == '200000':
                return data['data']
            else:
                logger.error(f"API error: {data}")
                return []
                
        except Exception as e:
            logger.error(f"Error getting positions: {e}")
            return []
    
    def place_order(self, symbol: str, side: str, size: int, price: float) -> bool:
        """Place a live trade order."""
        try:
            endpoint = '/api/v1/orders'
            url = self.base_url + endpoint
            
            # Determine order side
            if side == "BUY":
                order_side = "buy"
            else:
                order_side = "sell"
            
            order_data = {
                'clientOid': f"bot_{int(time.time() * 1000)}",
                'side': order_side,
                'symbol': symbol,
                'type': 'market',
                'size': str(size),
                'leverage': '1'  # 1x leverage for safety
            }
            
            body = str(order_data).replace("'", '"')
            headers = self._get_headers('POST', endpoint, body)
            
            response = requests.post(url, headers=headers, data=body, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            if data['code'] == '200000':
                logger.info(f"Live order placed: {side} {size} {symbol}")
                return True
            else:
                logger.error(f"Order failed: {data}")
                return False
                
        except Exception as e:
            logger.error(f"Error placing live order: {e}")
            return False
    
    def close_position(self, symbol: str, price: float) -> bool:
        """Close a live position."""
        try:
            # Get current position
            positions = self.get_positions()
            position = None
            
            for pos in positions:
                if pos['symbol'] == symbol and float(pos['currentQty']) != 0:
                    position = pos
                    break
            
            if not position:
                logger.warning(f"No position found for {symbol}")
                return False
            
            # Place opposite order to close
            current_qty = float(position['currentQty'])
            if current_qty > 0:
                side = "SELL"
            else:
                side = "BUY"
            
            size = abs(int(current_qty))
            return self.place_order(symbol, side, size, price)
            
        except Exception as e:
            logger.error(f"Error closing live position: {e}")
            return False
    
    def update_position(self, symbol: str, stop_loss: float = None, 
                       take_profit: float = None) -> bool:
        """Update position stop loss and take profit levels."""
        # For live trading, this would require additional API calls
        # For MVP, we'll just log the update
        logger.info(f"Position update for {symbol}: SL={stop_loss}, TP={take_profit}")
        return True


def get_broker(config) -> BaseBroker:
    """Get the appropriate broker based on configuration."""
    if config.LIVE_TRADING:
        return LiveBroker(config)
    else:
        return PaperBroker(config)