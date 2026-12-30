# Preview pictures

These pictures show what the planner's screens could look like. They are not screenshots of a running app, because the screens aren't built yet.

`make_pictures.py` reads the database, uses the same `on_hand.py` and `forecast.py` code as the command line, and draws each page. It only reads, so it never changes your data.

To make them again after the numbers change, set up the backend first ([steps here](../backend/README.md)). Then, from this `pictures` folder, with the same Python environment on:

    python -m pip install -r requirements.txt
    python make_pictures.py

It uses Microsoft Edge to take the pictures. To use Google Chrome instead:

    python make_pictures.py --browser chrome
