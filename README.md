# Finance & Risk Apps

[![tests](https://github.com/davgonme-lab/finance-streamlit-apps/actions/workflows/tests.yml/badge.svg)](https://github.com/davgonme-lab/finance-streamlit-apps/actions/workflows/tests.yml)

Interactive Streamlit tools for risk and treasury work, built on the models of the companion notebook portfolio. One multipage app; each page is a self-contained tool that reproduces the numbers of a research notebook and lets you change every input.

**Try it live:** [finance-risk-apps-davgonme.streamlit.app](https://finance-risk-apps-davgonme.streamlit.app/) (free hosting; if the app has been idle it takes about a minute to wake up).

## Apps

| App | What it does | Data |
|---|---|---|
| **Multi-Currency Bond Portfolio** | Twelve bonds in five currencies (Treasuries, a SOFR floater, two Bunds, a €STR floater, a Gilt, a JGB, a Swedish government bond, a Pfandbrief and an agency MBS) valued off official curves. Pick a named stress scenario (parallel ±100 bp, bear and bull steepeners and flatteners, inflation shock, flight to quality) or shock each curve and exchange rate yourself; positions, P&L, key-rate DV01 and historical-simulation VaR/ES update with full revaluation, and the scenario downloads as a one-page PDF report. | FRED, ECB Data Portal, Bank of England, Ministry of Finance Japan, Sveriges Riksbank, Deutsche Bundesbank |
| **FX Forward Calculator** | USD/COP and EUR/COP forwards priced like a trading desk: spot and delivery dates on the Colombian, U.S. and TARGET2 calendars (built from their rules), covered interest parity with the IBR, Treasury bills/SOFR and the euro curve, forward points, the implied devaluation as a nominal, effective-annual and continuous rate, a two-way quote using the median basis and bid–ask of Colombian residents' forwards, the cash settlement of an NDF and the mark-to-market of an existing forward. Every market input can be overridden or shifted, and the quote downloads as a one-page PDF. | datos.gov.co (TRM), Banco de la República (IBR, resident forwards), FRED, New York Fed, ECB |

![Multi-Currency Bond Portfolio](docs/bond_portfolio.png)

Sample output: [Multi-Currency Bond Portfolio one-page PDF](docs/bond_portfolio_report.pdf)

![FX Forward Calculator](docs/fx_forward_calculator.png)

Sample output: [FX Forward Calculator one-page PDF](docs/fx_forward_quote.pdf)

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
tests/                  engine and page tests
scripts/                maintenance scripts
docs/                   screenshots
```

## How the data are produced

- **Multi-Currency Bond Portfolio:** `data/bond_portfolio/` is written by the notebook *A Twelve-Bond Multi-Currency Portfolio* of the notebook portfolio: `portfolio_state.json` (valuation date, zero curves on a common tenor grid, exchange rates, mortgage rate and its beta to the 10-year Treasury, bond terms and calibrated spreads), `history_changes.csv.gz` (the last 750 business days of zero-rate and FX changes) and `reference_valuation.csv` (the notebook's prices, used by the tests).
- **FX Forward Calculator:** `data/fx_forwards/` is written by the notebooks *Pricing USD/COP Forwards Like a Trading Desk* (`usdcop_state.json`, `usdcop_reference_ladder.csv`) and *Pricing EUR/COP Forwards through the Dollar* (`eurcop_state.json`, `eurcop_reference_ladder.csv`); the tests reproduce both notebooks' forward ladders and value dates exactly.

To refresh an app, rerun its notebook and copy the exported files with `python scripts/refresh_app_data.py <app> <notebook>/outputs/app_data`, then run the tests.

## Limitations

- Multi-Currency Bond Portfolio: Curves are official end-of-day data and can lag by a few days (the Bank of England publishes its daily curve with a delay).
- Multi-Currency Bond Portfolio: Bond terms other than the two Bunds are generic; the MBS uses a simple refinancing-incentive prepayment model.
- FX Forward Calculator: The dollar rate is a Treasury-bill proxy, the euro curve is the ECB AAA government curve, and the basis and bid–ask are medians of resident USD/COP trades; for EUR/COP they cover only the peso leg.
- Not investment advice.

## License

MIT. See [LICENSE](LICENSE).
