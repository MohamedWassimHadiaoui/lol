"""
Broker implementations for paper and live trading
"""
import time
import hmac
import hashlib
import base64
import requests
from typing import Dict, Optional, List
from abc import ABC, abstractmethod
from . import config

class BaseBroker(ABC):
    """Base broker interface"""
    
    @abstractmethod
    def get_equity(self) -> float:
        """Get account equity"""
        pass
    
    @abstractmethod
    def place_order(self, symbol: str, side: str, size: int, price: float = None) -> Dict:
        """Place market order"""
        pass
    
    @abstractmethod
    def close_position(self, symbol: str) -> Dict:
        """Close position for symbol"""
        pass
    
    @abstractmethod
    def get_position(self, symbol: str) -> Optional[Dict]:
        """Get current position for symbol"""
        pass

class PaperBroker(BaseBroker):
    """Paper trading broker simulation"""
    
    def __init__(self, initial_equity: float = 10000.0):
        self.initial_equity = initial_equity
        self.equity = initial_equity
        self.positions = {}  # symbol -> position dict
        self.orders = []  # order history
        self.trades = []  # trade history
        
        print(f"Paper broker initialized with ${initial_equity:,.2f}")
    
    def get_equity(self) -> float:
        """Get current equity including unrealized PnL"""
        return self.equity
    
    def place_order(self, symbol: str, side: str, size: int, price: float = None) -> Dict:
        """
        Place a market order (simulated)
        
        Args:
            symbol: Trading symbol
            side: "BUY" or "SELL"
            size: Position size
            price: Market price (required for paper trading)
        """
        if price is None:
            return {"success": False, "error": "Price required for paper trading"}
        
        if size <= 0:
            return {"success": False, "error": "Invalid size"}
        
        # Check if we have enough equity
        trade_value = size * price
        if trade_value > self.equity:
            return {"success": False, "error": "Insufficient equity"}
        
        order_id = f"paper_{int(time.time() * 1000)}"
        
        # Close existing position if opposite side
        current_position = self.positions.get(symbol)
        if current_position and current_position['side'] != side:
            close_result = self.close_position(symbol)
            if not close_result.get('success'):
                return {"success": False, "error": "Failed to close existing position"}
        
        # Create new position or add to existing
        if symbol in self.positions and self.positions[symbol]['side'] == side:
            # Add to existing position (average price)
            existing = self.positions[symbol]
            total_size = existing['size'] + size
            avg_price = ((existing['entry_price'] * existing['size']) + (price * size)) / total_size
            
            self.positions[symbol].update({
                'size': total_size,
                'entry_price': avg_price,
                'timestamp': time.time()
            })
        else:
            # New position
            self.positions[symbol] = {
                'symbol': symbol,
                'side': side,
                'size': size,
                'entry_price': price,
                'timestamp': time.time(),
                'stop_loss': None,
                'take_profit': None
            }
        
        # Record order
        order = {
            'order_id': order_id,
            'symbol': symbol,
            'side': side,
            'size': size,
            'price': price,
            'timestamp': time.time(),
            'status': 'filled'
        }
        self.orders.append(order)
        
        print(f"Paper order filled: {side} {size} {symbol} @ {price:.4f}")
        
        return {
            "success": True,
            "order_id": order_id,
            "symbol": symbol,
            "side": side,
            "size": size,
            "price": price
        }
    
    def close_position(self, symbol: str) -> Dict:
        """Close position for symbol"""
        if symbol not in self.positions:
            return {"success": False, "error": "No position to close"}
        
        position = self.positions[symbol]
        
        # For paper trading, we need current price from data manager
        from .data import data_manager
        current_price = data_manager.get_latest_price(symbol)
        
        if current_price is None:
            return {"success": False, "error": "Cannot get current price"}
        
        # Calculate realized PnL
        from .risk import risk_manager
        realized_pnl = risk_manager.calculate_realized_pnl(
            position['entry_price'],
            current_price,
            position['size'],
            position['side']
        )
        
        # Update equity
        self.equity += realized_pnl
        
        # Record trade
        trade = {
            'symbol': symbol,
            'side': position['side'],
            'size': position['size'],
            'entry_price': position['entry_price'],
            'exit_price': current_price,
            'pnl': realized_pnl,
            'entry_time': position['timestamp'],
            'exit_time': time.time()
        }
        self.trades.append(trade)
        
        # Remove position
        del self.positions[symbol]
        
        print(f"Paper position closed: {symbol} PnL: ${realized_pnl:.2f}")
        
        return {
            "success": True,
            "symbol": symbol,
            "pnl": realized_pnl,
            "exit_price": current_price
        }
    
    def get_position(self, symbol: str) -> Optional[Dict]:
        """Get current position for symbol"""
        return self.positions.get(symbol)
    
    def update_position_stops(self, symbol: str, stop_loss: float = None, take_profit: float = None):
        """Update stop loss and take profit for position"""
        if symbol in self.positions:
            if stop_loss is not None:
                self.positions[symbol]['stop_loss'] = stop_loss
            if take_profit is not None:
                self.positions[symbol]['take_profit'] = take_profit
    
    def get_trade_history(self) -> List[Dict]:
        """Get trade history"""
        return self.trades.copy()

class LiveBroker(BaseBroker):
    """Live trading broker for KuCoin Futures"""
    
    def __init__(self):
        self.api_key = config.KUCOIN_API_KEY
        self.api_secret = config.KUCOIN_API_SECRET
        self.api_passphrase = config.KUCOIN_API_PASSPHRASE
        self.base_url = config.KUCOIN_BASE_URL
        self.session = requests.Session()
        
        if not all([self.api_key, self.api_secret, self.api_passphrase]):
            raise ValueError("KuCoin API credentials not configured")
        
        print("Live broker initialized")
    
    def _generate_signature(self, timestamp: str, method: str, endpoint: str, body: str = '') -> str:
        """Generate KuCoin API signature"""
        message = timestamp + method.upper() + endpoint + body
        signature = base64.b64encode(
            hmac.new(
                self.api_secret.encode(),
                message.encode(),
                hashlib.sha256
            ).digest()
        ).decode()
        return signature
    
    def _get_headers(self, method: str, endpoint: str, body: str = '') -> Dict[str, str]:
        """Get headers for KuCoin API request"""
        timestamp = str(int(time.time() * 1000))
        signature = self._generate_signature(timestamp, method, endpoint, body)
        
        passphrase = base64.b64encode(
            hmac.new(
                self.api_secret.encode(),
                self.api_passphrase.encode(),
                hashlib.sha256
            ).digest()
        ).decode()
        
        return {
            'KC-API-KEY': self.api_key,
            'KC-API-SIGN': signature,
            'KC-API-TIMESTAMP': timestamp,
            'KC-API-PASSPHRASE': passphrase,
            'KC-API-KEY-VERSION': '2',
            'Content-Type': 'application/json'
        }
    
    def get_equity(self) -> float:
        """Get account equity"""
        try:
            endpoint = '/api/v1/account-overview'
            headers = self._get_headers('GET', endpoint)
            
            response = self.session.get(
                f"{self.base_url}{endpoint}",
                headers=headers,
                timeout=10
            )
            response.raise_for_status()
            
            data = response.json()
            if data.get('code') == '200000':
                account_data = data.get('data', {})
                equity = float(account_data.get('accountEquity', 0))
                return equity
            else:
                print(f"Error getting equity: {data}")
                return 0.0
                
        except Exception as e:
            print(f"Error getting equity: {e}")
            return 0.0
    
    def place_order(self, symbol: str, side: str, size: int, price: float = None) -> Dict:
        """Place market order"""
        try:
            endpoint = '/api/v1/orders'
            
            order_data = {
                'clientOid': f"bot_{int(time.time() * 1000)}",
                'symbol': symbol,
                'side': side.lower(),
                'type': 'market',
                'size': str(size)
            }
            
            body = str(order_data).replace("'", '"')
            headers = self._get_headers('POST', endpoint, body)
            
            response = self.session.post(
                f"{self.base_url}{endpoint}",
                json=order_data,
                headers=headers,
                timeout=10
            )
            response.raise_for_status()
            
            data = response.json()
            if data.get('code') == '200000':
                order_id = data.get('data', {}).get('orderId')
                print(f"Live order placed: {side} {size} {symbol}, Order ID: {order_id}")
                
                return {
                    "success": True,
                    "order_id": order_id,
                    "symbol": symbol,
                    "side": side,
                    "size": size
                }
            else:
                error_msg = data.get('msg', 'Unknown error')
                print(f"Order failed: {error_msg}")
                return {"success": False, "error": error_msg}
                
        except Exception as e:
            print(f"Error placing order: {e}")
            return {"success": False, "error": str(e)}
    
    def close_position(self, symbol: str) -> Dict:
        """Close position for symbol"""
        try:
            # First get current position
            position = self.get_position(symbol)
            if not position or position.get('size', 0) == 0:
                return {"success": False, "error": "No position to close"}
            
            # Determine opposite side
            current_side = position['side']
            close_side = "SELL" if current_side == "BUY" else "BUY"
            size = abs(position['size'])
            
            # Place closing order
            result = self.place_order(symbol, close_side, size)
            
            if result.get('success'):
                print(f"Position closed: {symbol}")
                return {
                    "success": True,
                    "symbol": symbol,
                    "order_id": result.get('order_id')
                }
            else:
                return result
                
        except Exception as e:
            print(f"Error closing position: {e}")
            return {"success": False, "error": str(e)}
    
    def get_position(self, symbol: str) -> Optional[Dict]:
        """Get current position for symbol"""
        try:
            endpoint = f'/api/v1/position/{symbol}'
            headers = self._get_headers('GET', endpoint)
            
            response = self.session.get(
                f"{self.base_url}{endpoint}",
                headers=headers,
                timeout=10
            )
            response.raise_for_status()
            
            data = response.json()
            if data.get('code') == '200000':
                position_data = data.get('data')
                if position_data and float(position_data.get('currentQty', 0)) != 0:
                    size = float(position_data.get('currentQty', 0))
                    return {
                        'symbol': symbol,
                        'side': 'BUY' if size > 0 else 'SELL',
                        'size': abs(size),
                        'entry_price': float(position_data.get('avgEntryPrice', 0)),
                        'unrealized_pnl': float(position_data.get('unrealisedPnl', 0))
                    }
            
            return None
            
        except Exception as e:
            print(f"Error getting position: {e}")
            return None

def get_broker() -> BaseBroker:
    """Get broker instance based on configuration"""
    if config.LIVE_TRADING:
        return LiveBroker()
    else:
        return PaperBroker()

# Global broker instance (will be initialized in main)
broker = None