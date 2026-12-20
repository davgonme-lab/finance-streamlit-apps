# Retraining the market monitor

```bash
pip install -r requirements-train.txt
python train/market_monitor/train.py
python -m pytest -q tests
```

The script downloads two years of hourly bars (cached for a day in `.cache/`, which is not committed), scores the models on the
last 30% of hours, refits them on everything and overwrites `models/market_monitor/` and `data/market_monitor/demo_*.parquet`.
`meta.json` keeps the scores shown in the app. The release calendar (`data/market_monitor/release_calendar.json`) is edited by hand
from the BLS, BEA and Federal Reserve schedules and should be refreshed before its last date.
