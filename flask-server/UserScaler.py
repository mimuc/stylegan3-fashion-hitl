"""
User rating scaling utilities for adaptive normalization
"""
from collections import deque
import numpy as np

class UserScaler:
    """Adaptive rating scaler that normalizes user ratings based on their usage patterns"""
    
    def __init__(self, ratings, window=40, p_low=10, p_high=90, min_span=10):
        # The range is calculated once from the last ratings, then all ratings are scaled in the same way
        self.buf = deque((float(r) for r in ratings), maxlen=window)
        self.p_low = p_low
        self.p_high = p_high
        self.min_span = min_span 
        
    def extremes_used(self):
        if not self.buf: return False
        mn, mx = min(self.buf), max(self.buf)
        return (mn <= 10) and (mx >= 90)

    def get_ab(self):
        if len(self.buf) < 8:  # Cold start: noch nicht genug Daten
            return 0.0, 100.0
        a = np.percentile(self.buf, self.p_low)
        b = np.percentile(self.buf, self.p_high)
        
        # min. Spannweite erzwingen
        if b - a < self.min_span:
            mid = (a + b) / 2.0
            a = mid - self.min_span / 2.0
            b = mid + self.min_span / 2.0
            
        # harte Grenzen der UI
        a = max(0.0, a); b = min(100.0, b)
        if a >= b:  # Fallback
            a, b = 0.0, 100.0
        return a, b

    def normalize(self, r):
        # r in [0,100] (Rohwert vom Slider)
        if self.extremes_used():
            a, b = 0.0, 100.0
        else:
            a, b = self.get_ab()
        r_norm = (r - a) / (b - a)
        return float(np.clip(r_norm, 0.0, 1.0)), (a, b)
    


