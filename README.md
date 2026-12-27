# Finance & Risk Apps

[![tests](https://github.com/davgonme-lab/finance-streamlit-apps/actions/workflows/tests.yml/badge.svg)](https://github.com/davgonme-lab/finance-streamlit-apps/actions/workflows/tests.yml)

Interactive Streamlit tools for risk and treasury work, built on the models of the companion notebook portfolio. One multipage app; each page is a self-contained tool that reproduces the numbers of a research notebook and lets you change every input.

**Try it live:** [finance-risk-apps-davgonme.streamlit.app](https://finance-risk-apps-davgonme.streamlit.app/) (free hosting; if the app has been idle it takes about a minute to wake up).

## Apps

| App | What it does | Data |
|---|---|---|
| **Multi-Currency Bond Portfolio** | Twelve bonds in five currencies (Treasuries, a SOFR floater, two Bunds, a €STR floater, a Gilt, a JGB, a Swedish government bond, a Pfandbrief and an agency MBS) valued off official curves. Pick a named stress scenario (parallel ±100 bp, bear and bull steepeners and flatteners, inflation shock, flight to quality) or shock each curve and exchange rate yourself; positions, P&L, key-rate DV01 and historical-simulation VaR/ES update with full revaluation, and the scenario downloads as a one-page PDF report. | FRED, ECB Data Portal, Bank of England, Ministry of Finance Japan, Sveriges Riksbank, Deutsche Bundesbank |
| **FX Forward Calculator** | USD/COP and EUR/COP forwards priced like a trading desk: spot and delivery dates on the Colombian, U.S. and TARGET2 calendars (built from their rules), covered interest parity with the IBR, Treasury bills/SOFR and the euro curve, forward points, the implied devaluation as a nominal, effective-annual and continuous rate, a two-way quote using the median basis and bid–ask of Colombian residents' forwards, the cash settlement of an NDF and the mark-to-market of an existing forward. Every market input can be overridden or shifted, and the quote downloads as a one-page PDF. | datos.gov.co (TRM), Banco de la República (IBR, resident forwards), FRED, New York Fed, ECB |
| **Live Market Monitor** | Hourly bars for ten instruments (index ETFs, mega-cap stocks, gold, crude, EUR/USD, Bitcoin). Forecasts next-six-hour volatility with LightGBM, an LSTM (served through ONNX) and the HAR benchmark, an 80% price range from quantile regressions checked against the VIX- and VXN-implied range, and a direction probability shown with its honest AUC of 0.52. A market-regime tab tracks the VIX against its history, the Treasury curve, the stock–bond correlation, drawdowns and the next U.S. data releases. Falls back to a saved snapshot when Yahoo Finance does not answer. | Yahoo Finance (prices, VIX, VXN, Cboe Treasury yield indices); BLS, BEA and Federal Reserve release schedules |
| **IRB Capital Calculator** | The Basel IRB formula from PD to risk-weighted assets. One exposure: the chain step by step (correlation, stressed PD, maturity adjustment, capital, risk weight), the risk-weight curves of five asset classes and what moves the RWA. Portfolio: 60 U.S. corporates with Merton PDs, a 12-grade consumer book or your own CSV, with PD and LGD shocks, PD floors, the standardised approach and the 72.5% output floor, and a one-page PDF report. | Basel Framework CRE31 and CRE32; example books from the companion notebooks (equity prices and Merton PDs; a gradient-boosting PD model on public loan data) |

![Multi-Currency Bond Portfolio](docs/bond_portfolio.png)

Sample output: [Multi-Currency Bond Portfolio one-page PDF](docs/bond_portfolio_report.pdf)

![FX Forward Calculator](docs/fx_forward_calculator.png)

Sample output: [FX Forward Calculator one-page PDF](docs/fx_forward_quote.pdf)

![Live Market Monitor](docs/market_monitor.png)

Sample output: [Live Market Monitor one-page PDF](docs/market_monitor_report.pdf)

![IRB Capital Calculator](docs/irb.png)

Sample output: [IRB Capital Calculator one-page PDF](docs/irb_report.pdf)

## What every app has

- Inputs you can change, with the numbers of the source notebook as the default.
- A short **What the numbers say** box written from the current results (descriptive, never advice).
- Numbered figure captions that explain how to read each chart.
- A one-page **PDF report** of the current inputs and results, built on demand.
- An **About this app** section with the method, the data sources and the limitations.
- Tests that reproduce the notebook's reference numbers, run on every push.

## Run locally

```bash
conda create -n streamlit-apps python=3.12 -y
conda activate streamlit-apps
pip install -r requirements.txt
streamlit run Home.py
```

On macOS, LightGBM needs the OpenMP runtime: `conda install -c conda-forge llvm-openmp` (or `brew install libomp`).

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest -q tests
```

The tests run on every push. They check that each app's engine reproduces the reference numbers exported by its notebook, and that every page renders and reacts to its inputs (`streamlit.testing`).

## Repository layout

```
Home.py                 landing page (lists the apps present in pages/)
pages/                  one file per app
shared/                 pricing engines, stress scenarios, the PDF report and the common page sections
data/<app>/             inputs exported by the notebooks, or saved snapshots
models/<app>/           trained models used by an app
train/<app>/            scripts that retrain those models
tests/                  engine and page tests
scripts/                maintenance scripts
docs/                   screenshots
```

## How the data are produced

- **Multi-Currency Bond Portfolio:** `data/bond_portfolio/` is written by the notebook *A Twelve-Bond Multi-Currency Portfolio* of the notebook portfolio: `portfolio_state.json` (valuation date, zero curves on a common tenor grid, exchange rates, mortgage rate and its beta to the 10-year Treasury, bond terms and calibrated spreads), `history_changes.csv.gz` (the last 750 business days of zero-rate and FX changes) and `reference_valuation.csv` (the notebook's prices, used by the tests).
- **FX Forward Calculator:** `data/fx_forwards/` is written by the notebooks *Pricing USD/COP Forwards Like a Trading Desk* (`usdcop_state.json`, `usdcop_reference_ladder.csv`) and *Pricing EUR/COP Forwards through the Dollar* (`eurcop_state.json`, `eurcop_reference_ladder.csv`); the tests reproduce both notebooks' forward ladders and value dates exactly.
- **Live Market Monitor:** `models/market_monitor/` and `data/market_monitor/demo_*.parquet` are written by `train/market_monitor/train.py` (see its README): two years of hourly bars split by time, scored on the last 30% of hours (volatility R² LightGBM 0.74, LSTM 0.72, HAR 0.68), refitted on everything and saved as LightGBM text files, HAR coefficients and an ONNX LSTM with a parity test. `release_calendar.json` is copied from the agencies' published schedules.
- **IRB Capital Calculator:** `data/irb/` holds the two example books and the reference results of the notebooks *From PD to Risk-Weighted Assets, Step by Step* and *Portfolio Credit Risk – Vasicek, IRB Capital and CreditMetrics*. The tests reproduce the worked example (USD 923,168 of RWA on a USD 1 million loan), the risk-weight table for five asset classes and the 60-corporate book's capital to the cent.

To refresh an app, rerun its notebook and copy the exported files with `python scripts/refresh_app_data.py <app> <notebook>/outputs/app_data`, then run the tests.

## Limitations

- Multi-Currency Bond Portfolio: Curves are official end-of-day data and can lag by a few days (the Bank of England publishes its daily curve with a delay).
- Multi-Currency Bond Portfolio: Bond terms other than the two Bunds are generic; the MBS uses a simple refinancing-incentive prepayment model.
- FX Forward Calculator: The dollar rate is a Treasury-bill proxy, the euro curve is the ECB AAA government curve, and the basis and bid–ask are medians of resident USD/COP trades; for EUR/COP they cover only the peso leg.
- Live Market Monitor: Yahoo Finance data are delayed for most instruments and the free service can rate-limit; the app then shows saved data and says so.
- Live Market Monitor: The direction model is close to a coin toss and is shown to make that point. The implied-volatility range covers more than 80% because it includes overnight risk and a premium.
- IRB Capital Calculator: Standardised risk weights are one per asset class (unrated corporates, regulatory retail, one mortgage weight) and should be set to match the book.
- IRB Capital Calculator: LGD floors, double default, specialised lending and purchased receivables are not modelled.
- Not investment advice.

## License

MIT. See [LICENSE](LICENSE).
