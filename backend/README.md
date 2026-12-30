# Inventory planner: database

Run these from this `backend` folder, with PostgreSQL running.

1. Create an empty database:

       createdb -U postgres inventory_planner

   If `createdb` isn't found, use pgAdmin: right-click Databases, then Create, then Database, and name it `inventory_planner`.

2. Make a private Python environment and turn it on:

       python -m venv .venv
       .venv\Scripts\activate         (Windows)
       source .venv/bin/activate      (Mac or Linux; use python3 above if python isn't found)

3. Install the packages:

       python -m pip install -r requirements.txt

4. Copy `.env.example` to a new file named `.env`. Put in your PostgreSQL username and password.
   If the password has symbols such as `@` or `/`, they need to be written as codes (`@` is `%40`, `/` is `%2F`).
   Never share `.env` or upload it to GitHub.

5. Create the tables and sample rows:

       python seed.py

   It is safe to run again: it adds what is missing and leaves existing rows alone.
   It also locks the stock history and the forecast changes, so PostgreSQL refuses to change or delete them.

6. Run the checks:

       python -m pytest

7. Show on hand for all 36 items, today or on any date:

       python on_hand.py
       python on_hand.py 2026-12-31

8. Add a stock movement. `--practice` shows the result without saving it:

       python add_movement.py sold TB-24-WHT 10 "Sale recorded late" --date 2026-12-30 --practice
       python add_movement.py adjusted TB-24-WHT -5 "Damaged in the warehouse" --practice
       python add_movement.py received PO-1051 --practice

9. List any item that was ever below zero:

       python below_zero.py

10. Show the monthly forecast for all 36 items, or see how one item's numbers were made:

       python forecast.py
       python forecast.py 2028
       python forecast.py TB-24-WHT

11. Change one month of a forecast. `--practice` shows the result without saving it:

       python change_forecast.py TB-24-WHT 2027-08 1200 "A store is adding White in August" --practice
