# Changelog

All notable changes to this repository. Versions follow the apps as they are added.

## [1.8.0]
### Added
- IFRS 9 Provisioning: staging under three SICR designs, scenario-weighted 12-month and lifetime ECL from a neural survival model and LightGBM PD and LGD, overlays, the quarterly movement table and backtests on 2005–2008 Fannie Mae mortgages from 2007 to 2014; one-page PDF report.
- `scripts/build_ifrs9_data.py` and `train/ifrs9/train.py` for the loan-quarter panel, the models and the quarterly tables.
- DuckDB for the training scripts.

## [1.7.0]
### Added
- Portfolio Construction Lab: seven allocation methods raced out of sample on twelve ETFs net of costs, today's weights and risk contributions under your own inputs, and risk parity with Kalman-filtered expected returns and hidden-Markov regimes; one-page PDF report.
- `scripts/build_portfolio_data.py` and `train/portfolio/train.py` for the prices, the bill rate and the walk-forward weights.
- CVXPY with the Clarabel and HiGHS solvers, and scikit-learn, in the app requirements; hmmlearn for training.

## [1.6.0]
### Added
- Blended Finance and Guarantees: Monte Carlo pricing of partial credit guarantees against development-bank cost pricing, fees across 118 countries, GEMs default and recovery calibration, first-loss, mezzanine and senior sizing for two infrastructure pools, and letter-of-credit confirmation, forfaiting and payment-method costs by country rating; one-page PDF report.
- `scripts/build_blended_data.py` for the Treasury curve, the GEMs statistics, the PPI database and Damodaran's ratings.

## [1.5.0]
### Added
- Colombian Bank Treasury: funds transfer pricing on the CDT funding curve with replicating portfolios and each bank's margin split, savings pass-through and rate scenarios, loan and deposit betas, pass-through models with SHAP, earnings-at-risk by bank with backtests, and a pension fund's dollar assets hedged with laddered peso forwards (minimum-variance, LightGBM and LSTM ratios); one-page PDF report.
- `scripts/build_treasury_data.py` for the supervisory accounts, deposit-rate reports, resident forwards, IBR, TRM, ETFs and market series; `train/treasury/train.py` for the pass-through models, peso forecasts and backtests.

## [1.4.0]
### Added
- Company Valuation Lab: a ten-year DCF with industry ranges and its drivers (tornado, Sobol indices, Shapley effects with correlated inputs, value distribution); DCFs of 185 large U.S. companies from SEC filings with LightGBM growth and margin forecasts, Monte Carlo ranges, a value-to-price screen and a backtest of the signal; 505 takeover targets valued three ways against the price paid, with a football field; one-page PDF report.
- `scripts/build_valuation_data.py` for the SEC frames and submissions, prices, Treasury yield and Damodaran's industry data; `train/valuation/train.py` for the forecasts and valuations.

## [1.3.0]
### Added
- CDS Pricer and Credit Curves: a standard CDS priced with the ISDA model from a spread or a price (clean upfront, accrued rebate, cash at settlement, RPV01, hazard, CS01, premium schedule); the model checked against the cash of 54,000 reported index trades; a position followed through mark-to-market, variation and initial margin and a credit event; daily CDX and iTraxx curves since November 2024 with their link to cash bonds and equities; a CDS curve for an issuer without quotes from its bonds and its shares, with market-implied ratings; one-page PDF report.
- `scripts/build_cds_data.py` for the DTCC credit reports, the discount curves, the market series and the issuer's bonds and shares.

## [1.2.0]
### Added
- Counterparty Exposure and XVA: a book of SOFR swaps with five banks simulated under Hull–White; EE, PFE, EEPE and exposure at default against credit limits; CVA, DVA, FCA, FBA and KVA by bank with wrong-way risk; CVA allocated to trades (stand-alone, Euler, Shapley) and every adjustment charged to desks; a differential neural network for CVA sensitivities with a CVA explain; an editable book, curve shift and model parameters; one-page PDF report.
- `scripts/build_xva_data.py` for the Treasury curve, Treasury volatility, SOFR and corporate spreads; `train/xva/train.py` for the CVA networks (exported to ONNX).

## [1.1.0]
### Added
- Country Risk and Cost of Capital in Latin America: EMBIG spreads for seven countries since 2000 with the default probabilities they imply, the share of country risk explained by global factors, a fundamental fair value by panel OLS and LightGBM with a what-if, a global stress scenario, next-month spread forecasts (AR, ridge, LightGBM, LSTM) and blow-out classification, and the dollar and local-currency WACC of 31 listed companies under five country-risk-premium measures and three conventions; one-page PDF report.
- `scripts/build_country_risk_data.py` for the spreads, IMF data, global factors, Damodaran's country file, SEC filings and prices; `train/country_risk/train.py` for the forecasting models.

## [1.0.0]
### Added
- Variable Annuity GLWB Fee Calculator: the fair rider fee of a lifetime withdrawal guarantee under a stochastic-volatility model of the S&P 500, its sensitivity to volatility, rates, lapses and the withdrawal rate, when the guarantee pays, a neural liability proxy with delta and deep hedges, every monthly cohort since 1990 and a block taken through the 2008 crash; one-page PDF report.
- `scripts/build_va_data.py` for the index, VIX, Treasury yields and cohort mortality; `train/va/train.py` for the proxy and the hedging networks (exported to ONNX).

## [0.12.0]
### Added
- Retirement Spending Simulator: seven ways to spend savings in retirement (the 4% rule, a constant percentage, actuarial rules, guardrails, a life annuity and a neural-network policy) on block-bootstrapped and historical U.S. returns since 1928, with annuitant mortality, Social Security and an annuity priced on the HQM curve; probability of running out, income and wealth paths, certainty-equivalent income, the worst retirement years, the network's spending map and a one-page PDF report.
- `scripts/build_retirement_data.py` for the returns, mortality tables, HQM curve and Social Security parameters; `train/retirement/train.py` for the network (exported to ONNX).

## [0.11.0]
### Added
- Options Pricer and FX Volatility Smile: a Black–Scholes and Garman–Kohlhagen pricer with spot, forward and premium-adjusted deltas and higher-order Greeks, and implied volatility from a price; a book of equity options with scalable strategies, dollar Greeks and a spot-and-volatility scenario grid against the delta–gamma–vega approximation; equity smiles by expiry; the EUR/USD and USD/COP smiles rebuilt from DTCC trades with daily ATM, risk reversal and butterfly, Vanna–Volga from editable quotes, SABR and the delta conventions; an out-of-sample test of the smile models against LightGBM; one-page PDF report.
- `scripts/build_fx_smile_data.py` to rebuild the FX trades, quotes and model test from public data.

## [0.10.0]
### Added
- IRRBB: EVE and NII under the Basel Shocks: a development-bank balance sheet in cash flows (a liquidity portfolio of real bonds with asset swaps, floating and fixed loans, swapped bonds issued and an equity swap ladder); ΔEVE by position under the six BCBS 368 shocks with the outlier test; ΔNII over 12 months or three years; ΔEVE over ten years of 1-year Treasury curve moves with a PCA; the equity-duration frontier between EVE risk and NII risk; editable shock sizes, ladder length and hedge shares; one-page PDF report.
- `scripts/build_irrbb_data.py` to download the par curve and yield history from FRED, bootstrap the zero curve and pick the portfolio from iShares holdings; `QuantLib` added to `requirements-train.txt`.

## [0.9.0]
### Added
- LCR & NSFR Liquidity Monitor: Basel III LCR and NSFR for a regional bank in the shape of the U.S. system (H.8), with an editable balance sheet; day-by-day survival under the regulatory, a GARCH-calibrated and an SVB-style deposit run, with and without the discount window; a Monte Carlo of 20,000 runs, a tornado of the LCR assumptions and a one-page PDF report.
- `scripts/build_lcr_data.py` to download the H.8 series and fit the deposit model; `arch` added to `requirements-train.txt`.

## [0.8.0]
### Added
- CSA Margin Call Simulator: a swaps and FX forwards netting set revalued daily since 2019 under user-set CSA terms (threshold, MTA, call frequency, rounding, schedule independent amount, margin period of risk), with uncollateralised exposure, EPE and PFE after a default, cheapest-to-deliver collateral, dispute rates, cash-buffer rules including LightGBM, resizable trades and a one-page PDF report.
- `scripts/build_csa_data.py` to download the market data without API keys and revalue the netting set trade by trade.

## [0.7.0]
### Added
- SOFR Curve Builder and Portfolio DV01: OIS curves in dollars, euros, sterling and pesos bootstrapped from public swap trades, with editable par rates and a parallel shift; a book of SOFR swaps and fixed-rate bonds (edited in place or uploaded) with value, DV01, key-rate DV01 and a par-swap hedge; SOFR compounded in arrears with lookback, observation shift and lockout, and the SOFR Index and averages rebuilt from the fixings; one-page PDF report.
- `scripts/build_sofr_ois_data.py` to refresh the SOFR fixings and the par rates from the New York Fed and DTCC.

## [0.6.0]
### Added
- PD Scorecard with Reason Codes: a WoE/logistic points scorecard on the UCI credit-card data next to a monotonic LightGBM challenger with Platt-scaled PDs; an editable applicant with points, PD, decision and adverse-action reasons from both models (scorecard shortfalls, TreeSHAP contributions grouped by theme); approval-rate policy with the strategy curve, reason-code shares and adverse impact ratios; Gini, KS, calibration, PSI and an ICE check of the constraints; batch scoring of a CSV; one-page PDF report.
- `train/pd_scorecard/train.py` to rebuild the scorecard and the challenger from the UCI file.

### Changed
- `requirements-train.txt` covers every training script; `.gitignore` ignores every training cache.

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
