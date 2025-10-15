"""
Broker implementations: Paper and Live trading
"""
import time
import hmac
import hashlib
import base64
import requests
from typing import Dict, Optional, List
from app import config


class Position:
    """Represents a trading position"""
    
    def __init__(self, symbol: str, side: str, size: int, entry_price: float, 
                 stop_loss: float, take_profit: float):
        self.symbol = symbol
        self.side = side
        self.size = size
        self.entry_price = entry_price
        self.stop_loss = stop_loss
        self.take_profit = take_profit
        self.highest_price = entry_price
        self.lowest_price = entry_price
        self.unrealized_pnl = 0.0


class PaperBroker:
    """
    Paper trading broker - simulates fills at market price.
    Tracks one position per symbol.
    """
    
    def __init__(self, initial_equity: float = 10000.0):
        self.initial_equity = initial_equity
        self.equity = initial_equity
        self.positions: Dict[str, Position] = {}
        self.trade_history: List[Dict] = []
        print(f"📝 Paper Broker initialized with ${initial_equity:.2f}")
    
    def get_equity(self) -> float:
        """Get current account equity"""
        return self.equity
    
    def get_position(self, symbol: str) -> Optional[Position]:
        """Get position for a symbol"""
        return self.positions.get(symbol)
    
    def open_position(self, symbol: str, side: str, size: int, entry_price: float,
                     stop_loss: float, take_profit: float) -> bool:
        """Open a new position"""
        if symbol in self.positions:
            print(f"⚠️  Position already exists for {symbol}")
            return False
        
        position = Position(symbol, side, size, entry_price, stop_loss, take_profit)
        self.positions[symbol] = position
        
        print(f"✅ PAPER: Opened {side} {size} {symbol} @ {entry_price:.2f} | SL: {stop_loss:.2f} | TP: {take_profit:.2f}")
        return True
    
    def close_position(self, symbol: str, exit_price: float, reason: str = "Manual") -> Optional[float]:
        """Close a position and return PnL"""
        if symbol not in self.positions:
            print(f"⚠️  No position to close for {symbol}")
            return None
        
        position = self.positions[symbol]
        
        # Calculate PnL
        if position.side == "BUY":
            pnl = (exit_price - position.entry_price) * position.size
        else:
            pnl = (position.entry_price - exit_price) * position.size
        
        # Update equity
        self.equity += pnl
        
        # Record trade
        trade = {
            "timestamp": time.time(),
            "symbol": symbol,
            "side": position.side,
            "size": position.size,
            "entry": position.entry_price,
            "exit": exit_price,
            "pnl": pnl,
            "reason": reason
        }
        self.trade_history.append(trade)
        
        # Remove position
        del self.positions[symbol]
        
        print(f"✅ PAPER: Closed {position.side} {symbol} @ {exit_price:.2f} | PnL: ${pnl:.2f} | Reason: {reason}")
        print(f"💰 Equity: ${self.equity:.2f} ({((self.equity/self.initial_equity - 1) * 100):.2f}%)")
        
        return pnl
    
    def update_position(self, symbol: str, current_price: float):
        """Update position with current price"""
        if symbol not in self.positions:
            return
        
        position = self.positions[symbol]
        
        # Update highest/lowest for trailing stop
        position.highest_price = max(position.highest_price, current_price)
        position.lowest_price = min(position.lowest_price, current_price)
        
        # Calculate unrealized PnL
        if position.side == "BUY":
            position.unrealized_pnl = (current_price - position.entry_price) * position.size
        else:
            position.unrealized_pnl = (position.entry_price - current_price) * position.size
    
    def get_all_positions(self) -> Dict[str, Position]:
        """Get all open positions"""
        return self.positions.copy()
    
    def get_trade_history(self) -> List[Dict]:
        """Get trade history"""
        return self.trade_history.copy()


class LiveBroker:
    """
    Live trading broker for KuCoin Futures.
    Uses REST API with signed requests.
    """
    
    def __init__(self):
        self.api_key = config.KUCOIN_API_KEY
        self.api_secret = config.KUCOIN_API_SECRET
        self.api_passphrase = config.KUCOIN_API_PASSPHRASE
        self.base_url = config.KUCOIN_FUTURES_BASE_URL
        
        # Local tracking
        self.positions: Dict[str, Position] = {}
        self.trade_history: List[Dict] = []
        
        print(f"🔴 Live Broker initialized - REAL MONEY MODE!")
    
    def _sign_request(self, method: str, endpoint: str, params: str = "") -> Dict[str, str]:
        """Generate signed headers for KuCoin API"""
        timestamp = str(int(time.time() * 1000))
        str_to_sign = timestamp + method + endpoint + params
        
        signature = base64.b64encode(
            hmac.new(
                self.api_secret.encode('utf-8'),
                str_to_sign.encode('utf-8'),
                hashlib.sha256
            ).digest()
        ).decode()
        
        passphrase = base64.b64encode(
            hmac.new(
                self.api_secret.encode('utf-8'),
                self.api_passphrase.encode('utf-8'),
                hashlib.sha256
            ).digest()
        ).decode()
        
        headers = {
            "KC-API-KEY": self.api_key,
            "KC-API-SIGN": signature,
            "KC-API-TIMESTAMP": timestamp,
            "KC-API-PASSPHRASE": passphrase,
            "KC-API-KEY-VERSION": "2",
            "Content-Type": "application/json"
        }
        
        return headers
    
    def get_equity(self) -> float:
        """Get account equity from KuCoin"""
        try:
            endpoint = "/api/v1/account-overview"
            headers = self._sign_request("GET", endpoint)
            
            response = requests.get(
                f"{self.base_url}{endpoint}",
                headers=headers,
                timeout=10
            )
            response.raise_for_status()
            data = response.json()
            
            if data.get("code") == "200000":
                account = data.get("data", {})
                equity = float(account.get("accountEquity", 0))
                return equity
            else:
                print(f"⚠️  Error fetching equity: {data.get('msg')}")
                return 0.0
                
        except Exception as e:
            print(f"❌ Error fetching equity: {e}")
            return 0.0
    
    def get_position(self, symbol: str) -> Optional[Position]:
        """Get position from KuCoin and update local cache"""
        try:
            endpoint = f"/api/v1/position?symbol={symbol}"
            headers = self._sign_request("GET", endpoint)
            
            response = requests.get(
                f"{self.base_url}{endpoint}",
                headers=headers,
                timeout=10
            )
            response.raise_for_status()
            data = response.json()
            
            if data.get("code") == "200000":
                pos_data = data.get("data", {})
                
                # Check if position exists
                if not pos_data or float(pos_data.get("currentQty", 0)) == 0:
                    if symbol in self.positions:
                        del self.positions[symbol]
                    return None
                
                # Update local position cache
                qty = float(pos_data.get("currentQty", 0))
                avg_price = float(pos_data.get("avgEntryPrice", 0))
                
                # KuCoin uses positive qty for long, negative for short
                side = "BUY" if qty > 0 else "SELL"
                size = abs(int(qty))
                
                # For live, we may not have stored SL/TP, so use defaults
                if symbol not in self.positions:
                    from app.risk import calculate_sl_tp
                    sl, tp = calculate_sl_tp(avg_price, side)
                    self.positions[symbol] = Position(symbol, side, size, avg_price, sl, tp)
                
                return self.positions[symbol]
                
        except Exception as e:
            print(f"❌ Error fetching position for {symbol}: {e}")
        
        return self.positions.get(symbol)
    
    def open_position(self, symbol: str, side: str, size: int, entry_price: float,
                     stop_loss: float, take_profit: float) -> bool:
        """Place a market order to open position"""
        try:
            endpoint = "/api/v1/orders"
            
            # KuCoin Futures side: buy/sell, type: market
            order_side = "buy" if side == "BUY" else "sell"
            
            params = {
                "symbol": symbol,
                "side": order_side,
                "type": "market",
                "size": size,
                "leverage": 1  # Use 1x leverage for safety
            }
            
            import json
            body = json.dumps(params)
            
            headers = self._sign_request("POST", endpoint, body)
            
            response = requests.post(
                f"{self.base_url}{endpoint}",
                headers=headers,
                data=body,
                timeout=10
            )
            response.raise_for_status()
            data = response.json()
            
            if data.get("code") == "200000":
                order_id = data.get("data", {}).get("orderId")
                
                # Create local position
                position = Position(symbol, side, size, entry_price, stop_loss, take_profit)
                self.positions[symbol] = position
                
                print(f"✅ LIVE: Opened {side} {size} {symbol} @ ~{entry_price:.2f} | Order: {order_id}")
                return True
            else:
                print(f"❌ Order failed: {data.get('msg')}")
                return False
                
        except Exception as e:
            print(f"❌ Error opening position: {e}")
            return False
    
    def close_position(self, symbol: str, exit_price: float, reason: str = "Manual") -> Optional[float]:
        """Close position with market order"""
        if symbol not in self.positions:
            print(f"⚠️  No local position to close for {symbol}")
            return None
        
        position = self.positions[symbol]
        
        try:
            endpoint = "/api/v1/orders"
            
            # Opposite side to close
            order_side = "sell" if position.side == "BUY" else "buy"
            
            params = {
                "symbol": symbol,
                "side": order_side,
                "type": "market",
                "size": position.size,
                "closeOrder": True
            }
            
            import json
            body = json.dumps(params)
            
            headers = self._sign_request("POST", endpoint, body)
            
            response = requests.post(
                f"{self.base_url}{endpoint}",
                headers=headers,
                data=body,
                timeout=10
            )
            response.raise_for_status()
            data = response.json()
            
            if data.get("code") == "200000":
                # Estimate PnL
                if position.side == "BUY":
                    pnl = (exit_price - position.entry_price) * position.size
                else:
                    pnl = (position.entry_price - exit_price) * position.size
                
                # Record trade
                trade = {
                    "timestamp": time.time(),
                    "symbol": symbol,
                    "side": position.side,
                    "size": position.size,
                    "entry": position.entry_price,
                    "exit": exit_price,
                    "pnl": pnl,
                    "reason": reason
                }
                self.trade_history.append(trade)
                
                # Remove position
                del self.positions[symbol]
                
                print(f"✅ LIVE: Closed {position.side} {symbol} @ ~{exit_price:.2f} | PnL: ~${pnl:.2f} | Reason: {reason}")
                
                return pnl
            else:
                print(f"❌ Close order failed: {data.get('msg')}")
                return None
                
        except Exception as e:
            print(f"❌ Error closing position: {e}")
            return None
    
    def update_position(self, symbol: str, current_price: float):
        """Update position data"""
        if symbol not in self.positions:
            return
        
        position = self.positions[symbol]
        position.highest_price = max(position.highest_price, current_price)
        position.lowest_price = min(position.lowest_price, current_price)
        
        if position.side == "BUY":
            position.unrealized_pnl = (current_price - position.entry_price) * position.size
        else:
            position.unrealized_pnl = (position.entry_price - current_price) * position.size
    
    def get_all_positions(self) -> Dict[str, Position]:
        """Get all open positions"""
        return self.positions.copy()
    
    def get_trade_history(self) -> List[Dict]:
        """Get trade history"""
        return self.trade_history.copy()


def get_broker():
    """Factory function to get the appropriate broker"""
    if config.LIVE_TRADING:
        return LiveBroker()
    else:
        return PaperBroker()
