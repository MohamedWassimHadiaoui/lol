"""
Risk management: position sizing, SL/TP, trailing stops
"""
from typing import Tuple, Optional
from app import config


def position_size(equity: float, entry_price: float, stop_price: float) -> int:
    """
    Calculate position size using fixed-fractional risk.
    
    Args:
        equity: Total account equity
        entry_price: Entry price for the trade
        stop_price: Stop loss price
    
    Returns:
        Position size (rounded to at least 1)
    """
    risk_amount = equity * config.RISK_PER_TRADE
    price_risk = abs(entry_price - stop_price)
    
    if price_risk == 0:
        return 1
    
    size = risk_amount / price_risk
    
    # Round down and ensure at least 1
    size = max(1, int(size))
    
    return size


def calculate_sl_tp(entry_price: float, side: str) -> Tuple[float, float]:
    """
    Calculate stop loss and take profit prices.
    
    Args:
        entry_price: Entry price
        side: "BUY" or "SELL"
    
    Returns:
        Tuple of (stop_loss_price, take_profit_price)
    """
    if side == "BUY":
        stop_loss = entry_price * (1 - config.STOP_LOSS_PCT)
        take_profit = entry_price * (1 + config.TAKE_PROFIT_PCT)
    else:  # SELL
        stop_loss = entry_price * (1 + config.STOP_LOSS_PCT)
        take_profit = entry_price * (1 - config.TAKE_PROFIT_PCT)
    
    return stop_loss, take_profit


def check_sl_tp(
    current_price: float, 
    entry_price: float, 
    side: str, 
    stop_loss: float, 
    take_profit: float
) -> Optional[str]:
    """
    Check if stop loss or take profit has been hit.
    
    Args:
        current_price: Current market price
        entry_price: Original entry price
        side: "BUY" or "SELL"
        stop_loss: Stop loss price
        take_profit: Take profit price
    
    Returns:
        "SL" if stop loss hit, "TP" if take profit hit, None otherwise
    """
    if side == "BUY":
        if current_price <= stop_loss:
            return "SL"
        elif current_price >= take_profit:
            return "TP"
    else:  # SELL
        if current_price >= stop_loss:
            return "SL"
        elif current_price <= take_profit:
            return "TP"
    
    return None


def update_trailing_stop(
    current_price: float,
    entry_price: float,
    side: str,
    current_stop: float,
    highest_price: Optional[float] = None,
    lowest_price: Optional[float] = None
) -> float:
    """
    Update trailing stop loss.
    
    Args:
        current_price: Current market price
        entry_price: Original entry price
        side: "BUY" or "SELL"
        current_stop: Current stop loss price
        highest_price: Highest price since entry (for BUY)
        lowest_price: Lowest price since entry (for SELL)
    
    Returns:
        Updated stop loss price
    """
    if not config.TRAILING_STOP:
        return current_stop
    
    callback = config.TRAILING_CALLBACK
    
    if side == "BUY":
        if highest_price is None:
            highest_price = max(current_price, entry_price)
        else:
            highest_price = max(highest_price, current_price)
        
        # Trail stop below the highest price
        new_stop = highest_price * (1 - callback)
        
        # Only move stop up, never down
        return max(current_stop, new_stop)
    
    else:  # SELL
        if lowest_price is None:
            lowest_price = min(current_price, entry_price)
        else:
            lowest_price = min(lowest_price, current_price)
        
        # Trail stop above the lowest price
        new_stop = lowest_price * (1 + callback)
        
        # Only move stop down, never up
        return min(current_stop, new_stop)


def calculate_pnl(
    entry_price: float,
    exit_price: float,
    side: str,
    size: int
) -> float:
    """
    Calculate profit/loss for a trade.
    
    Args:
        entry_price: Entry price
        exit_price: Exit price
        side: "BUY" or "SELL"
        size: Position size
    
    Returns:
        PnL in quote currency
    """
    if side == "BUY":
        pnl = (exit_price - entry_price) * size
    else:  # SELL
        pnl = (entry_price - exit_price) * size
    
    return pnl


def calculate_unrealized_pnl(
    entry_price: float,
    current_price: float,
    side: str,
    size: int
) -> float:
    """
    Calculate unrealized PnL.
    
    Args:
        entry_price: Entry price
        current_price: Current market price
        side: "BUY" or "SELL"
        size: Position size
    
    Returns:
        Unrealized PnL
    """
    return calculate_pnl(entry_price, current_price, side, size)
