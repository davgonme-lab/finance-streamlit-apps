# Changelog

All notable changes to this repository. Versions follow the apps as they are added.

## [0.5.0]
### Added
- VaR & ES Backtesting Lab: one-day VaR and 97.5% Expected Shortfall of an eight-ETF portfolio from historical simulation, EWMA (normal and Student-t) and filtered historical simulation, backtested daily since 2009 with the Kupiec, Christoffersen and conditional-coverage tests, the Basel traffic light, the Acerbi–Székely Z2 test and a stressed VaR; editable weights, confidence and window; one-page PDF report.

## [0.4.0]
### Added
- IRB Capital Calculator: the Basel IRB chain step by step for one exposure, risk-weight curves for five asset classes, sensitivities, and portfolio capital for two example books or an uploaded CSV with PD and LGD shocks, PD floors, the standardised approach and the 72.5% output floor; one-page PDF report.

### Changed
- The home page lists apps from each page's own description, so adding an app no longer touches shared code.

## [0.3.0]
### Added
- Live Market Monitor: next-six-hour volatility of ten instruments from LightGBM, an LSTM served through ONNX and the HAR benchmark; an 80% price range compared with the VIX- and VXN-implied range; a direction probability with its out-of-sample AUC; a market-regime tab (VIX z-score, Treasury curve, 10Y–3M spread, stock–bond correlation, drawdowns) and the calendar of U.S. data releases; a one-page PDF snapshot.
- `train/market_monitor/train.py` to retrain the models; the LSTM is trained in PyTorch, exported to ONNX and checked against the original with a parity test.
- Offline snapshot of hourly and daily data, used automatically when Yahoo Finance does not answer.

## [0.2.0]
### Added
- FX Forward Calculator: USD/COP and EUR/COP forwards, value dates on the Colombian, U.S. and TARGET2 calendars, implied devaluation in three conventions, two-way quote, NDF settlement, mark-to-market and a one-page PDF quote.
- `scripts/refresh_app_data.py` to copy the data exported by the notebooks.

## [0.1.0]
### Added
- Multipage app skeleton: shared "About this app" section, "What the numbers say" box, numbered figure captions, light and dark theme, test workflow.
- One-page PDF report builder shared by every page (`shared/report.py`).
- Multi-Currency Bond Portfolio: twelve bonds in five currencies, named stress scenarios, curve and FX shocks, key-rate DV01, historical VaR/ES and a scenario PDF report.
