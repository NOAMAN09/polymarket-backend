
from numba import jit

@jit(nopython=True)
def calculate_pnl(avg_price: float, current_price: float, shares: float) -> float:
    """Calculate Profit and Loss: (Current Price - Avg Price) * Shares"""
    return (current_price - avg_price) * shares

@jit(nopython=True)
def calculate_potential_payout(shares: float) -> float:
    """Calculate payout if outcome reaches 1.0 (win)."""
    return shares * 1.0
