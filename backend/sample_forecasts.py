"""The made-up saved forecasts, and the one forecast you changed."""

from datetime import date, timedelta

from models import ForecastChange, SavedForecast
from sample_movements import GROWTH, ITEMS, month_sales

# From the plan: White's forecasts for October, November and December 2026
WHITE_FORECASTS = {10: 680, 11: 960, 12: 1120}

# How far off the other forecasts were in October, November and December.
# 0.05 is 5% too high. Items take turns using these patterns.
USUAL_MISSES = [
    (0.05, -0.04, 0.06),
    (-0.06, 0.05, -0.04),
    (0.04, 0.06, -0.05),
    (-0.05, -0.04, 0.05),
]

# Sage 24 oz was too high three months in a row, which is how it got overstocked
SAGE_MISSES = (0.35, 0.30, 0.40)


def saved_forecast(item, month, units):
    return SavedForecast(item=item, month=month, units=units, saved_on=month - timedelta(weeks=13))


def build_saved_forecasts(items_by_sku):
    forecasts = []
    for position, sku in enumerate(ITEMS):
        item = items_by_sku[sku]
        misses = SAGE_MISSES if sku == "TB-24-SGE" else USUAL_MISSES[position % len(USUAL_MISSES)]

        # Months that are over, so they can be compared with what sold
        for month, miss in zip([10, 11, 12], misses):
            units = round(month_sales(sku, item.plan, 2026, month) * (1 + miss))
            if sku == "TB-24-WHT":
                units = WHITE_FORECASTS[month]
            forecasts.append(saved_forecast(item, date(2026, month, 1), units))

        # Months ahead whose saving date has already passed: the same month last year x growth
        for month in [1, 2, 3, 4]:
            units = round(month_sales(sku, item.plan, 2026, month) * GROWTH[item.plan])
            forecasts.append(saved_forecast(item, date(2027, month, 1), units))
    return forecasts


def build_forecast_changes(items_by_sku):
    return [
        ForecastChange(
            item=items_by_sku["TB-24-WHT"],
            month=date(2027, 7, 1),
            old_units=1267,
            new_units=1382,
            reason="White is picking up, so July uses 20% growth instead of 10%",
            changed_on=date(2027, 1, 4),
        )
    ]
