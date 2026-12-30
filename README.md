# Demand Planner Demo

A planning tool for a made-up drinkware brand. It is being built to help a planner decide what to order, when, and how much.

**This is a work in progress.** The database, stock and forecast work today from the command line. The screens aren't built yet, so the pictures below are previews.

All of the data is made up: 36 items, 3 suppliers and one warehouse. The demo is set on January 4, 2027, so the numbers are the same every time you run it.

## Where it's heading

These are design previews, not screenshots of a running app. The numbers are real output from the code in this repository, using the made-up data.

**Dashboard.** What is in stock, what is on order, and what needs a look. Black 24 oz is sold out, and the next 5,000 arrive January 25.

![Preview of the dashboard: 96,400 units on hand across 36 items, one item sold out, 22,000 units on order, and a table of stock by color and size](pictures/dashboard.png)

**One item.** White 24 oz: what sold in 2026, the forecast for the next 24 months, and how each 2027 number was made. The planner raised July 2027 from 1,267 to 1,382, and the reason is kept beside it.

![Preview of the White 24 oz page: a chart of 2026 sales and the 24-month forecast, a table showing how the 2027 forecast is made, and stock on hand by day](pictures/item-white-24oz.png)

[How the pictures are made](pictures/README.md)

## What works today

- **Stock on hand is calculated, never typed in.** It is the sum of every delivery, sale and correction, on any date.
- **History can't be rewritten.** PostgreSQL refuses to change or delete a stock movement. A mistake is fixed by adding a new row.
- **Stock below zero raises a warning.** Someone has to confirm it on purpose.
- **The forecast allows for sold-out weeks.** It starts from last year's sales, fills in the time an item was sold out, then adds growth.
- **The planner can change any month.** The old number, new number and reason are all kept.

## An example

The 24 oz Black bottle ran out on December 21, 2026. It sold 1,394 that month, but only because there were none left.

```
> python forecast.py TB-24-BLK
Month       Sold last year  Grows from  Growth  Calculated  Forecast
...
Nov 2027             1,886       1,886     10%       2,075     2,075
Dec 2027             1,394       2,161     10%       2,377     2,377
```

At the pace of December 1 to 20, a full month would have sold 2,161, so the forecast grows from that number instead.

## Run it

You need Python and PostgreSQL. The code is in the `backend` folder, and [its README](backend/README.md) has every step and command.

Once it is set up:

```
python seed.py                  creates the tables and sample data
python -m pytest                runs the 80 checks
python on_hand.py               stock for all 36 items
python forecast.py TB-24-WHT    one item's forecast, and how each number was made
```

## What comes next

1. Forecast check: how close past forecasts were to what sold
2. When each item runs out, when to order, and how much
3. Screens: dashboard, item detail, orders by color, and supplier quotes
4. Excel downloads and an online version

## Built with

Python, SQLAlchemy, PostgreSQL and pytest. Flask and React are planned for the screens.

Built with [Claude Code](https://claude.com/claude-code), one small piece at a time.
