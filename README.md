# AgriMesh — Smart Village Resource Management

A Flask web application for connecting farmers and villagers to share agricultural resources, exchange surplus produce, and manage local requirements.


```
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000

The SQLite database is created automatically in `instance/`. Set `FLASK_DEBUG=1` for debug mode.
Run tests: `python test_app.py`

## Admin panel

1. Register a normal account on the site.
2. Run `flask --app app make-admin mobile_number` (use that account's mobile number).
3. Log in and click **Admin**.
