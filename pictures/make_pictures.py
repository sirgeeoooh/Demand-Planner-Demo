"""Draws preview pictures of the planner's screens, using numbers from the backend code.

python make_pictures.py                     uses Microsoft Edge
python make_pictures.py --browser chrome    uses Google Chrome

It only reads the database. The screens themselves aren't built yet.
"""

import argparse
import sys
from datetime import date
from html import escape
from pathlib import Path

from playwright.sync_api import sync_playwright
from sqlalchemy import func, select
from sqlalchemy.orm import Session

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "backend"))  # so the backend files can be imported

from db import get_engine
from forecast import forecast_for_all
from models import Item, PurchaseOrder, StockMovement
from on_hand import DEMO_DATE, on_hand_for_all
from sales_history import sales_by_month

ITEM_PAGE_SKU = "TB-24-WHT"
LAST_YEAR = [date(DEMO_DATE.year - 1, number, 1) for number in range(1, 13)]
THIS_YEAR = [date(DEMO_DATE.year, number, 1) for number in range(1, 13)]

STYLE = """
body { margin: 0; background: #F3F4F5; color: #1D2126; font: 17px/1.4 'IBM Plex Sans', system-ui, sans-serif;
       font-variant-numeric: tabular-nums }
header { background: #FFF; border-bottom: 1px solid #DFE2E5; padding: 16px 40px; display: flex; justify-content: space-between }
main { padding: 28px 40px 40px; display: flex; flex-direction: column; gap: 28px }
h1 { margin: 0; font-size: 31px; line-height: 1.2; font-weight: 600 }
h2 { margin: 0 0 12px; font-size: 21px; font-weight: 600 }
p { margin: 6px 0 0 }
.quiet { color: #565E68 }
.problem { color: #A63C06; font-weight: 600 }
.facts { display: grid; grid-template-columns: repeat(4, 1fr); gap: 24px; padding: 18px 0;
         border: solid #C9CED3; border-width: 1px 0 }
.facts b { display: block; font-size: 31px; line-height: 1.3; font-weight: 600 }
.box { background: #FFF; border: 1px solid #DFE2E5; border-radius: 8px; overflow: hidden }
.chart { padding: 18px 20px 12px }
.title { display: flex; justify-content: space-between; align-items: baseline }
.key { display: inline-block; width: 14px; height: 14px; border-radius: 3px; margin: 0 7px 0 20px; vertical-align: -1px }
table { border-collapse: collapse; width: 100% }
th, td { padding: 11px 8px; border-bottom: 1px solid #DFE2E5; font-weight: 400; text-align: right }
th:first-child, td:first-child { padding-left: 20px; text-align: left }
th:last-child, td:last-child { padding-right: 20px }
thead th { font-size: 15px; color: #565E68 }
tr:last-child > * { border-bottom: 0 }
tr.total > *, td.total { font-weight: 600; background: #F8F9FA }
.words th, .words td { text-align: left }
svg { display: block; width: 100%; font-size: 15px }
svg text { stroke: #FFF; stroke-width: 5px; paint-order: stroke }  /* keeps lines from crossing the words */
"""

SOLD = "#1757AC"
FORECAST = "#84B9F3"


def day(value):
    return f"{value:%b} {value.day}"


def page(title, subtitle, body):
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>{escape(title)}</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;600&display=swap">
<style>{STYLE}</style>
<header><b>Demand planner</b><span class="quiet">Design preview with made-up data. The app's screens aren't built yet.</span></header>
<main><div><h1>{escape(title)}</h1><p class="quiet">{escape(subtitle)}</p></div>{body}</main></html>"""


def facts(rows):
    """The row of big numbers. rows is a list of (name, number, explanation)."""
    cells = "".join(
        f'<div><span class="quiet">{name}</span><b>{number}</b><span class="quiet">{more}</span></div>'
        for name, number, more in rows
    )
    return f'<section class="facts">{cells}</section>'


class Chart:
    """Turns units into positions on a drawing 1,080 wide."""

    LEFT, RIGHT, TOP = 62, 1075, 28

    def __init__(self, highest, step, height):
        self.top_value = (highest // step + 1) * step
        self.bottom = height - 50
        self.height = height
        self.parts = []
        for value in range(0, self.top_value + 1, step):
            y = self.y(value)
            self.line(self.LEFT, y, self.RIGHT, y, "#C2C2C2" if value == 0 else "#E7E7E7")
            self.text(self.LEFT - 10, y + 5, f"{value:,}", "end")

    def y(self, units):
        return self.bottom - units / self.top_value * (self.bottom - self.TOP)

    def line(self, x1, y1, x2, y2, color, width=1):
        self.parts.append(f'<path d="M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f}" stroke="{color}" stroke-width="{width}"/>')

    def text(self, x, y, words, anchor="middle", color="#565E68", weight=400):
        self.parts.append(
            f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" fill="{color}" font-weight="{weight}">{words}</text>'
        )

    def column(self, x, width, units, color):
        y = self.y(units)
        self.parts.append(
            f'<path d="M{x:.1f} {self.bottom}V{y + 4:.1f}q0 -4 4 -4h{width - 8:.1f}q4 0 4 4V{self.bottom}z" fill="{color}"/>'
        )

    def svg(self, description):
        return (
            f'<svg viewBox="0 0 1080 {self.height}" role="img" aria-label="{escape(description)}">'
            + "".join(self.parts) + "</svg>"
        )


def sales_and_forecast_chart(history, forecast):
    """One column a month: what sold last year, then the 24-month forecast."""
    months = [(month, history[month].sold, SOLD) for month in LAST_YEAR]
    months += [(row.month, row.units, FORECAST) for row in forecast.values()]
    chart = Chart(max(units for _, units, _ in months), 500, 330)
    slot = (chart.RIGHT - chart.LEFT) / len(months)
    for position, (month, units, color) in enumerate(months):
        x = chart.LEFT + position * slot
        middle = x + slot / 2
        chart.column(x + 4, slot - 8, units, color)
        if month.month in (1, 4, 7, 10):
            chart.text(middle, chart.bottom + 20, f"{month:%b}")
        if month.month == 1:
            chart.text(middle, chart.bottom + 41, str(month.year), color="#1D2126", weight=600)
        row = forecast.get(month)
        if row and row.change:
            old = chart.y(row.calculated)
            chart.line(x + 1, old, x + slot - 1, old, "#1D2126", 2)  # where the calculated number was
            chart.text(middle, chart.y(units) - 9, f"{units:,}, was {row.calculated:,}", color="#1D2126", weight=600)
    return chart.svg("Units sold each month last year, then the forecast for the next 24 months")


def stock_chart(days):
    """A line of on hand for every day. days is a list of (day, units)."""
    chart = Chart(max(units for _, units in days), 2000, 270)
    first = days[0][0]
    wide = (chart.RIGHT - 60 - chart.LEFT) / (days[-1][0] - first).days
    spots = [(chart.LEFT + (when - first).days * wide, chart.y(units)) for when, units in days]
    path = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in spots)
    chart.parts.append(f'<path d="{path}" fill="none" stroke="{SOLD}" stroke-width="2" stroke-linejoin="round"/>')
    x, y = spots[-1]
    chart.parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{SOLD}" stroke="#FFF" stroke-width="2"/>')
    chart.text(x + 10, y + 5, f"{days[-1][1]:,}", "start", "#1D2126", 600)
    for (when, _), (x, _) in zip(days, spots):
        if when.day == 1 and when.month in (1, 4, 7, 10):
            chart.text(x, chart.bottom + 20, f"{when:%b}")
            if when.month == 1:
                chart.text(x, chart.bottom + 41, str(when.year), color="#1D2126", weight=600)
    return chart.svg("Units on hand at the end of each day")


def dashboard(items, stock, orders, forecasts):
    on_the_way = sum(order.units for order in orders)
    late = [order for order in orders if order.current_arrival > order.original_arrival]
    year = sum(forecasts[item.sku][month].units for item in items for month in THIS_YEAR)
    sold_out = [item for item in items if stock[item.sku] <= 0]

    name = lambda item: f"<b>{item.color}, {item.size_oz} oz</b>"
    notes = []
    for item in sold_out:
        coming = [order for order in orders if order.item_id == item.id]
        more = f"{coming[0].units:,} arrive {day(coming[0].current_arrival)}" if coming else "Nothing on order"
        notes.append((name(item), '<span class="problem">Sold out</span>', more))
    for order in late:
        notes.append((
            name(order.item), '<span class="problem">Order running late</span>',
            f"{order.units:,} now due {day(order.current_arrival)}, was {day(order.original_arrival)}",
        ))
    for item in items:
        for row in forecasts[item.sku].values():
            if row.change:
                notes.append((
                    name(item), "Forecast changed",
                    f"{row.month:%B %Y} raised from {row.change.old_units:,} to {row.change.new_units:,}"
                    if row.change.new_units > row.change.old_units else
                    f"{row.month:%B %Y} lowered from {row.change.old_units:,} to {row.change.new_units:,}",
                ))
    note_rows = "".join(f"<tr><td>{who}</td><td>{what}</td><td>{more}</td></tr>" for who, what, more in notes)

    sizes = sorted({item.size_oz for item in items})
    colors = list(dict.fromkeys(item.color for item in items))
    grid = {(item.color, item.size_oz): stock[item.sku] for item in items}
    rows = ""
    for color in colors:
        cells = ""
        for size in sizes:
            units = grid.get((color, size))
            if units is None:
                cells += '<td class="quiet">not made</td>'
            else:
                cells += f'<td class="{"problem" if units <= 0 else ""}">{units:,}</td>'
        total = sum(units for (row_color, _), units in grid.items() if row_color == color)
        rows += f'<tr><th scope="row">{color}</th>{cells}<td class="total">{total:,}</td></tr>'
    size_totals = "".join(
        f"<td>{sum(units for (_, column), units in grid.items() if column == size):,}</td>" for size in sizes
    )
    rows += f'<tr class="total"><th scope="row">All {len(items)} items</th>{size_totals}<td>{sum(stock.values()):,}</td></tr>'

    following = min(orders, key=lambda order: order.current_arrival)
    body = facts([
        ("On hand", f"{sum(stock.values()):,}", f"units across {len(items)} items"),
        ("Sold out", f"{len(sold_out)} of {len(items)}", "items with nothing to sell"),
        ("On order", f"{on_the_way:,}", f"units on {len(orders)} orders, next {day(following.current_arrival)}"),
        (f"{DEMO_DATE.year} forecast", f"{year:,}", "units, all items"),
    ]) + f"""
<section><h2>Worth a look</h2><div class="box"><table class="words"><tbody>{note_rows}</tbody></table></div></section>
<section><h2>Units on hand, by color and size</h2><div class="box"><table>
<thead><tr><th>Trail Bottle</th>{"".join(f"<th>{size} oz</th>" for size in sizes)}<th>Total</th></tr></thead>
<tbody>{rows}</tbody></table></div></section>"""
    return page("Dashboard", f"{DEMO_DATE:%A, %B} {DEMO_DATE.day}, {DEMO_DATE.year}", body)


def item_page(item, stock, orders, history, forecast, days):
    coming = [order for order in orders if order.item_id == item.id]
    first = min(coming, key=lambda order: order.current_arrival, default=None)
    sold = sum(history[month].sold for month in LAST_YEAR)
    ahead = sum(forecast[month].units for month in THIS_YEAR)
    rows = [forecast[month] for month in THIS_YEAR]
    cells = lambda values: "".join(f"<td>{value}</td>" for value in values)
    changes = "".join(
        f"<p><b>{row.month:%B %Y} changed from {row.change.old_units:,} to {row.change.new_units:,}"
        f" on {day(row.change.changed_on)}.</b> {escape(row.change.reason)}.</p>"
        for row in forecast.values() if row.change
    )
    body = facts([
        ("On hand", f"{stock:,}", "units"),
        ("On order", f"{sum(order.units for order in coming):,}",
         f"units, arriving {day(first.current_arrival)}" if first else "units"),
        (f"Sold in {LAST_YEAR[0].year}", f"{sold:,}", "units"),
        (f"{DEMO_DATE.year} forecast", f"{ahead:,}", "units"),
    ]) + f"""
<section><div class="title"><h2>Sales history and 24-month forecast</h2>
<span class="quiet"><i class="key" style="background:{SOLD}"></i>Units sold<i class="key" style="background:{FORECAST}"></i>Forecast</span></div>
<div class="box chart">{sales_and_forecast_chart(history, forecast)}</div></section>
<section><h2>How the {DEMO_DATE.year} forecast is made</h2><div class="box"><table>
<thead><tr><th>Units</th>{"".join(f"<th>{row.month:%b}</th>" for row in rows)}</tr></thead><tbody>
<tr><th scope="row">Sold last year</th>{cells(f"{row.sold_last_year:,}" for row in rows)}</tr>
<tr><th scope="row">Growth</th>{cells(f"{row.growth_percent}%" for row in rows)}</tr>
<tr><th scope="row">Calculated</th>{cells(f"{row.calculated:,}" for row in rows)}</tr>
<tr class="total"><th scope="row">Forecast</th>{cells(f"{row.units:,}" for row in rows)}</tr>
</tbody></table></div>{changes}</section>
<section><h2>Units on hand, day by day</h2><div class="box chart">{stock_chart(days)}</div></section>"""
    return page(f"{item.color}, {item.style} {item.size_oz} oz", f"{item.sku}, {day(DEMO_DATE)}, {DEMO_DATE.year}", body)


def on_hand_by_day(session, item):
    """Gives on hand at the end of each day that had a movement, up to the demo's today."""
    changes = session.execute(
        select(StockMovement.moved_on, func.sum(StockMovement.units))
        .where(StockMovement.item_id == item.id, StockMovement.moved_on <= DEMO_DATE)
        .group_by(StockMovement.moved_on)
        .order_by(StockMovement.moved_on)
    )
    days, units = [], 0
    for when, change in changes:
        units += change
        days.append((when, units))
    return days


def build_pages():
    with Session(get_engine()) as session:
        items = session.scalars(select(Item).order_by(Item.id)).all()
        stock = on_hand_for_all(session)
        forecasts = forecast_for_all(session)
        history = sales_by_month(session)
        orders = session.scalars(select(PurchaseOrder).where(PurchaseOrder.actual_arrival.is_(None))).all()
        item = next(item for item in items if item.sku == ITEM_PAGE_SKU)
        sku = item.sku
        return {
            "dashboard.png": dashboard(items, stock, orders, forecasts),
            "item-white-24oz.png": item_page(
                item, stock[sku], orders, history[sku], forecasts[sku], on_hand_by_day(session, item)
            ),
        }


def main():
    parser = argparse.ArgumentParser(description="Draws the preview pictures.")
    parser.add_argument("--browser", default="msedge", help="msedge (the default), chrome, or a path to a browser")
    choice = parser.parse_args().browser
    browser_to_use = {"executable_path": choice} if Path(choice).is_file() else {"channel": choice}

    pages = build_pages()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(**browser_to_use)
        # Twice the pixels, so the text stays sharp when someone zooms in
        tab = browser.new_page(viewport={"width": 1200, "height": 600}, device_scale_factor=2)
        for file_name, html in pages.items():
            tab.set_content(html)
            tab.evaluate("document.fonts.ready")
            tab.screenshot(path=HERE / file_name, full_page=True)
            print(f"Made {file_name}")
        browser.close()


if __name__ == "__main__":
    main()
