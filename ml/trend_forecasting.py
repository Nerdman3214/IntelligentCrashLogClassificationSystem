"""
Trend Forecasting for Crash Rates

Apple-Approved Time Series:
- EWMA (Exponential Weighted Moving Average)
- Rolling averages
- Linear trend detection
- NO LSTMs (keep it simple & interpretable)

Use Cases:
- Predict future crash rates
- Detect trending issues
- Capacity planning
"""

from typing import Dict, List, Optional
import numpy as np
from dataclasses import dataclass
from datetime import datetime, timedelta
import structlog

logger = structlog.get_logger(__name__)


@dataclass
class TrendForecast:
    """
    Forecast result with confidence intervals.
    
    Apple Pattern: Always include uncertainty.
    """
    forecasted_rate: float
    confidence_interval: tuple[float, float]  # (lower, upper)
    trend_direction: str  # "increasing", "decreasing", "stable"
    trend_strength: float  # 0.0 to 1.0
    method: str  # "ewma", "rolling_avg", "linear"
    
    def to_dict(self) -> Dict:
        """Convert to API-friendly format."""
        return {
            "forecasted_rate": round(self.forecasted_rate, 4),
            "confidence_interval": {
                "lower": round(self.confidence_interval[0], 4),
                "upper": round(self.confidence_interval[1], 4)
            },
            "trend_direction": self.trend_direction,
            "trend_strength": round(self.trend_strength, 3),
            "method": self.method
        }


class TrendForecaster:
    """
    Simple, interpretable time series forecasting.
    
    Apple Design:
    - Exponential smoothing (EWMA)
    - Rolling averages
    - Linear regression for trends
    - No complex neural networks
    """
    
    def __init__(
        self,
        ewma_alpha: float = 0.3,  # Weight for recent data
        rolling_window: int = 7,  # 7-day window
        trend_threshold: float = 0.1  # 10% change = trending
    ):
        """
        Initialize trend forecaster.
        
        Args:
            ewma_alpha: Smoothing factor (0 to 1, higher = more weight on recent)
            rolling_window: Window size for rolling average
            trend_threshold: Threshold for detecting trends
        """
        self.ewma_alpha = ewma_alpha
        self.rolling_window = rolling_window
        self.trend_threshold = trend_threshold
        
        logger.info(
            "TrendForecaster initialized",
            ewma_alpha=ewma_alpha,
            rolling_window=rolling_window
        )
    
    def forecast_ewma(
        self,
        crash_rates: List[float],
        timestamps: Optional[List[datetime]] = None
    ) -> TrendForecast:
        """
        Forecast using Exponential Weighted Moving Average.
        
        EWMA is Apple's preferred method:
        - Simple
        - Interpretable
        - Adapts to recent changes
        
        Args:
            crash_rates: Historical crash rates
            timestamps: Optional timestamps (for validation)
            
        Returns:
            TrendForecast with EWMA prediction
        """
        if len(crash_rates) < 2:
            raise ValueError(
                f"Insufficient data: {len(crash_rates)} points (minimum: 2)"
            )
        
        # Calculate EWMA
        ewma_values = [crash_rates[0]]
        for rate in crash_rates[1:]:
            ewma = (
                self.ewma_alpha * rate +
                (1 - self.ewma_alpha) * ewma_values[-1]
            )
            ewma_values.append(ewma)
        
        # Forecast is last EWMA value
        forecasted_rate = ewma_values[-1]
        
        # Calculate confidence interval (based on recent variance)
        recent_rates = crash_rates[-min(10, len(crash_rates)):]
        std = np.std(recent_rates)
        confidence_interval = (
            max(0, forecasted_rate - 2 * std),
            forecasted_rate + 2 * std
        )
        
        # Detect trend
        trend_direction, trend_strength = self._detect_trend(crash_rates)
        
        logger.info(
            "EWMA forecast complete",
            forecasted_rate=forecasted_rate,
            trend=trend_direction
        )
        
        return TrendForecast(
            forecasted_rate=forecasted_rate,
            confidence_interval=confidence_interval,
            trend_direction=trend_direction,
            trend_strength=trend_strength,
            method="ewma"
        )
    
    def forecast_rolling_avg(
        self,
        crash_rates: List[float],
        window: Optional[int] = None
    ) -> TrendForecast:
        """
        Forecast using rolling average.
        
        Simple baseline method.
        
        Args:
            crash_rates: Historical crash rates
            window: Window size (defaults to self.rolling_window)
            
        Returns:
            TrendForecast with rolling average prediction
        """
        if len(crash_rates) < 2:
            raise ValueError(
                f"Insufficient data: {len(crash_rates)} points (minimum: 2)"
            )
        
        window = window or self.rolling_window
        window = min(window, len(crash_rates))
        
        # Calculate rolling average
        recent_rates = crash_rates[-window:]
        forecasted_rate = np.mean(recent_rates)
        
        # Confidence interval
        std = np.std(recent_rates)
        confidence_interval = (
            max(0, forecasted_rate - 2 * std),
            forecasted_rate + 2 * std
        )
        
        # Detect trend
        trend_direction, trend_strength = self._detect_trend(crash_rates)
        
        return TrendForecast(
            forecasted_rate=forecasted_rate,
            confidence_interval=confidence_interval,
            trend_direction=trend_direction,
            trend_strength=trend_strength,
            method="rolling_avg"
        )
    
    def forecast_linear_trend(
        self,
        crash_rates: List[float],
        timestamps: Optional[List[datetime]] = None
    ) -> TrendForecast:
        """
        Forecast using linear regression.
        
        Best for detecting steady trends.
        
        Args:
            crash_rates: Historical crash rates
            timestamps: Optional timestamps
            
        Returns:
            TrendForecast with linear extrapolation
        """
        if len(crash_rates) < 3:
            raise ValueError(
                f"Insufficient data for linear trend: {len(crash_rates)} "
                f"points (minimum: 3)"
            )
        
        # Fit linear regression
        X = np.arange(len(crash_rates)).reshape(-1, 1)
        y = np.array(crash_rates)
        
        # Calculate slope and intercept
        X_mean = np.mean(X)
        y_mean = np.mean(y)
        slope = np.sum((X - X_mean) * (y - y_mean)) / np.sum((X - X_mean) ** 2)
        intercept = y_mean - slope * X_mean
        
        # Forecast next value
        next_x = len(crash_rates)
        forecasted_rate = float(slope * next_x + intercept)
        forecasted_rate = max(0, forecasted_rate)  # Can't be negative
        
        # Confidence interval (based on residuals)
        y_pred = slope * X + intercept
        residuals = y - y_pred.flatten()
        std_error = np.std(residuals)
        
        confidence_interval = (
            max(0, forecasted_rate - 2 * std_error),
            forecasted_rate + 2 * std_error
        )
        
        # Trend direction from slope
        if abs(slope) < self.trend_threshold * np.mean(crash_rates):
            trend_direction = "stable"
            trend_strength = 0.0
        elif slope > 0:
            trend_direction = "increasing"
            trend_strength = min(1.0, abs(slope) / np.mean(crash_rates))
        else:
            trend_direction = "decreasing"
            trend_strength = min(1.0, abs(slope) / np.mean(crash_rates))
        
        logger.info(
            "Linear trend forecast complete",
            forecasted_rate=forecasted_rate,
            slope=slope,
            trend=trend_direction
        )
        
        return TrendForecast(
            forecasted_rate=forecasted_rate,
            confidence_interval=confidence_interval,
            trend_direction=trend_direction,
            trend_strength=trend_strength,
            method="linear"
        )
    
    def _detect_trend(
        self,
        crash_rates: List[float]
    ) -> tuple[str, float]:
        """
        Detect trend direction and strength.
        
        Simple but effective:
        - Compare recent vs historical averages
        
        Returns:
            (trend_direction, trend_strength)
        """
        if len(crash_rates) < 4:
            return "stable", 0.0
        
        # Split into halves
        mid = len(crash_rates) // 2
        first_half_avg = np.mean(crash_rates[:mid])
        second_half_avg = np.mean(crash_rates[mid:])
        
        # Calculate relative change
        if first_half_avg == 0:
            return "stable", 0.0
        
        relative_change = (
            (second_half_avg - first_half_avg) / first_half_avg
        )
        
        # Determine trend
        if abs(relative_change) < self.trend_threshold:
            return "stable", abs(relative_change)
        elif relative_change > 0:
            return "increasing", min(1.0, relative_change)
        else:
            return "decreasing", min(1.0, abs(relative_change))
    
    def detect_seasonality(
        self,
        crash_rates: List[float],
        period: int = 7  # Weekly seasonality
    ) -> Dict[str, float]:
        """
        Detect periodic patterns (e.g., weekend vs weekday).
        
        Apple Use Case: Different crash rates on weekends.
        
        Args:
            crash_rates: Historical rates
            period: Expected period (e.g., 7 for weekly)
            
        Returns:
            Seasonality metrics
        """
        if len(crash_rates) < period * 2:
            return {
                "has_seasonality": False,
                "strength": 0.0,
                "period": period
            }
        
        # Calculate autocorrelation at lag=period
        mean = np.mean(crash_rates)
        var = np.var(crash_rates)
        
        if var == 0:
            return {
                "has_seasonality": False,
                "strength": 0.0,
                "period": period
            }
        
        # Autocorrelation
        n = len(crash_rates)
        autocorr = np.sum(
            (crash_rates[:-period] - mean) *
            (crash_rates[period:] - mean)
        ) / (var * (n - period))
        
        # Strong seasonality if autocorr > 0.5
        has_seasonality = autocorr > 0.5
        
        return {
            "has_seasonality": bool(has_seasonality),
            "strength": float(min(1.0, max(0.0, autocorr))),
            "period": period
        }
