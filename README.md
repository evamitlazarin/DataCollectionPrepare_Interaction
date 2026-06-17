# Interaction Data Collector
### 🍎 EVAMITLAZARIN 2025 sep

Collects and prepares user interaction data — **clicks**, **reading time**, and **answers to exercises** — using **pandas** and **SQLAlchemy**.

Raw events are stored in a relational database (SQLite by default, any SQLAlchemy-supported DB works), then aggregated into a per-user feature table with pandas.

## Project structure

```
interaction_data/
├── README.md
├── requirements.txt
├── pyproject.toml
├── run_demo.py                       # example / entry point
└── src/
    └── interaction_data/
        ├── __init__.py
        └── collector.py              # ORM models + DataCollectionPrepare_Interaction
```

## Requirements

- Python 3.9 or newer
- pandas, SQLAlchemy (installed via the steps below)

## Setup (local machine)

Open a terminal in the project root (`interaction_data/`).

### 1. Create and activate a virtual environment

**macOS / Linux**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows (PowerShell)**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

## Run the demo

```bash
python run_demo.py
```

This creates `interactions.db` (SQLite) in the current folder, inserts sample events, prints a prepared per-user feature table, and writes `prepared_features.csv`.

Expected output looks like:

```
Prepared per-user feature table:

 user_id  total_clicks  total_reading_seconds  avg_reading_seconds  total_answers  correct_answers  avg_response_time  accuracy
       1             2                  215.5                107.75              2                1              11.65       0.5
       2             1                  245.0                122.50              1                1               5.10       1.0
```

## Using it in your own code

```python
from interaction_data import DataCollectionPrepare_Interaction

dc = DataCollectionPrepare_Interaction(db_url="sqlite:///interactions.db")

# 1. Collect events
uid = dc.get_or_create_user("alice")
dc.log_click(uid, element="next_button", page="/lesson/1")
dc.log_reading_time(uid, content_id="lesson_1", seconds=120.5)
dc.log_answer(uid, exercise_id="ex_1", answer="42", is_correct=True, response_time=8.3)

# 2. Prepare a per-user feature table (pandas DataFrame)
features = dc.prepare()
print(features)
```

If you import directly from the `src/` layout without installing the package,
make sure `src` is on the path, e.g. run with:

```bash
PYTHONPATH=src python your_script.py
```

Or install the package in editable mode so the import works from anywhere:

```bash
pip install -e .
```

## What gets collected

| Event type    | Method                  | Stored fields                                            |
|---------------|-------------------------|----------------------------------------------------------|
| Click         | `log_click`             | element, page, timestamp                                 |
| Reading time  | `log_reading_time`      | content_id, seconds, timestamp                           |
| Exercise answer | `log_answer`          | exercise_id, answer, is_correct, response_time, timestamp |

`bulk_load(records, kind)` inserts many rows at once, where `kind` is one of
`"click"`, `"reading"`, or `"answer"`.

## Prepared output columns

`prepare()` returns a DataFrame with one row per user:

- `total_clicks`
- `total_reading_seconds`, `avg_reading_seconds`
- `total_answers`, `correct_answers`, `avg_response_time`, `accuracy`

## Using a different database

Pass any SQLAlchemy URL to the constructor; the schema is created automatically.

```python
# PostgreSQL  (pip install psycopg2-binary)
dc = DataCollectionPrepare_Interaction(db_url="postgresql://user:pass@localhost:5432/mydb")

# MySQL  (pip install pymysql)
dc = DataCollectionPrepare_Interaction(db_url="mysql+pymysql://user:pass@localhost/mydb")
```

## Notes

- The SQLite database file (`interactions.db`) and `prepared_features.csv` are
  created in whatever directory you run the script from.
- Both files are git-ignored by default.
