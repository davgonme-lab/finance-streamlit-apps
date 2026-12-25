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
| **VaR & ES Backtesting Lab** | A USD 100 million portfolio of eight ETFs (U.S. and international equity, Treasuries, credit, gold). One-day 99% VaR and 97.5% Expected Shortfall from historical simulation, EWMA with normal and Student-t tails, and filtered historical simulation, forecast every day since 2009 and checked against the P&L that followed: Kupiec, Christoffersen and conditional-coverage tests, the Basel traffic light over time, the Acerbi–Székely Z2 test for ES and a stressed VaR. Weights, confidence level and window can be changed; one-page PDF report. | Yahoo Finance (daily total-return closes), with a saved copy for when it does not answer |
| **PD Scorecard with Reason Codes** | A points scorecard built the classic way (monotonic bins, weight of evidence, stepwise logistic regression, 600 points at 50:1 odds) on 30,000 credit-card clients, scored next to a LightGBM challenger with monotonic constraints. Edit an applicant's six-month history and see the points, the PD, the decision and the adverse-action reasons of both models; move the approval rate and read the strategy curve, the bad rate of the approved book and a fair-lending check (adverse impact ratios); see Gini, KS, calibration and the cost of the constraints; score a CSV of applicants with their reasons and the PSI; one-page PDF report. | UCI Machine Learning Repository, *Default of Credit Card Clients* (Yeh, 2009; CC BY 4.0) |
| **SOFR Curve Builder and Portfolio DV01** | SOFR, €STR, SONIA and IBR overnight-index swap curves bootstrapped from the median of public swap trades, with editable par rates and a parallel shift. A book of SOFR swaps (including seasoned and forward-starting ones, valued with the fixings already observed) and fixed-rate bonds, edited in place or uploaded as CSV: value, DV01, key-rate DV01 and the par swaps that hedge it. SOFR compounded in arrears with lookback, observation shift and lockout, the SOFR Index and the New York Fed averages rebuilt from the daily fixings, and a one-page PDF report. | Federal Reserve Bank of New York (SOFR, SOFR Index and averages, live with a saved copy); DTCC public swap data (CFTC rates) |
| **CSA Margin Call Simulator** | A USD 1.4 billion netting set (five dollar swaps and three rolling EUR, JPY and COP forwards) revalued every business day since 2019, with the CSA terms in your hands: threshold, minimum transfer amount, daily or weekly calls, rounding, a schedule independent amount and the margin period of risk. It replays every call and shows the uncollateralised exposure, the exposure left after a default (EPE and 99% PFE), the cheapest-to-deliver collateral by linear programming with editable haircuts, costs and inventory, dispute rates from close-time and stale-data mismatches, and four rules for the cash buffer (historical, EWMA, LightGBM and LightGBM with a conformal add-on). Each trade can be resized or reversed; one-page PDF report. | FRED (Treasury yields, EUR/USD, USD/JPY, VIX, OECD 3-month rates), datos.gov.co (TRM), Banco de la República (IBR), Yahoo Finance (LQD, SPY) |
| **LCR & NSFR Liquidity Monitor** | A regional bank with the asset and funding mix of all U.S. commercial banks (H.8), its Basel III LCR (HQLA by level with haircuts and caps, the 75% inflow cap) and NSFR, with every amount, run-off rate, haircut and ASF/RSF factor editable. The same balance sheet goes through three 30-day deposit runs day by day: the regulatory scenario, a run calibrated on 40 years of weekly deposit data with an AR(1)-GARCH-t model, and an SVB-style run on uninsured deposits with a securities loss, with survival horizons with and without the discount window. A Monte Carlo of 20,000 runs and a tornado of the assumptions that move the LCR; one-page PDF report. | FRED (H.8 assets and liabilities of commercial banks, small-bank deposits) |
| **IRRBB: EVE and NII under the Basel Shocks** | A USD 36 billion development-bank balance sheet reduced to dated cash flows: a USD 4 billion liquidity portfolio of 150 real bonds (Treasuries, agencies, munis, bank and corporate bonds from iShares holdings) with asset swaps, 400 floating and fixed loans, 40 bonds issued and swapped to SOFR, and USD 6 billion of equity invested in a receive-fixed swap ladder. ΔEVE by position under the six BCBS 368 shocks with the 15% outlier test, ΔNII over 12 months or three years, ΔEVE over ten years of 1-year Treasury curve moves with a PCA of level, slope and curvature, and the equity-duration frontier that trades EVE risk against NII risk as the ladder lengthens. Shock sizes, ladder length, the fixed-rate share of loans and the swapped share of the portfolio are inputs; one-page PDF report. | FRED (Treasury par yields, DGS series), iShares holdings files (GOVT, AGZ, MUB, IGIB) |
| **Options Pricer and FX Volatility Smile** | A Black–Scholes and Garman–Kohlhagen pricer for any European option on a stock, an index or a currency pair, with spot, forward and premium-adjusted deltas, gamma, vega, theta, rho, vanna and volga, and the implied volatility of a market price. A book of 84 option legs on twelve U.S. stocks and ETFs (short puts, straddles, call spreads, put spreads) whose strategies and underlyings can be scaled or removed, with dollar Greeks and a spot-and-volatility scenario grid by full revaluation next to the error of the delta–gamma–vega shortcut. The equity smiles behind it, and the EUR/USD and USD/COP smiles rebuilt from about 60,000 option trades reported to the DTCC: daily ATM, risk reversal and butterfly, a smile drawn four ways (flat, quadratic in delta, Vanna–Volga from your own quotes, SABR), the delta conventions, and an out-of-sample test of the smile models against LightGBM. One-page PDF report. | Yahoo Finance (option chains, hourly FX), DTCC public FX option reports, FRED, ECB, Banco de la República |
| **Retirement Spending Simulator** | A 65-year-old with savings and Social Security from 67 spends them under seven strategies: the 4% rule, a constant percentage of wealth, wealth over remaining life expectancy (with a balanced mix and all stocks), Guyton–Klinger guardrails, part of the savings in a life annuity, and a neural-network policy that sets spending and the stock share from age and wealth. Each is tested on block-bootstrapped lifetimes and on every historical retirement since 1928: the chance of running out while alive, mean and bad-case income, income volatility, wealth at death and certainty-equivalent income. Savings, Social Security, mortality, withdrawal rate, stock share, annuity share and load, inflation and risk aversion are inputs; income and wealth fans, the worst retirement years, the network's spending map and a one-page PDF report. | Damodaran (U.S. returns since 1928), Society of Actuaries (2012 IAM, MP-2021), FRED (HQM corporate curve), Social Security Administration |
| **Variable Annuity GLWB Fee Calculator** | A variable annuity on the S&P 500 with a guaranteed lifetime withdrawal benefit: withdrawals of a fixed share of a benefit base for life, an annual step-up, Social Security cohort mortality and lapses that depend on moneyness. It finds the fair rider fee under a stochastic-volatility model fitted to the S&P 500 total return index and the VIX since 1990 (risk-neutral variance scaled by the VIX premium), shows how it moves with volatility, rates, lapses and the withdrawal rate, and when the guarantee pays. A neural proxy of the liability gives the delta hedge; two deep-hedging networks are compared with it on 8,000 real-world scenarios. Every monthly cohort issued 1990–2016 is run on the actual index, and a block written at the end of 2006 is taken through the 2008 crash. Issue age, withdrawal rate, charges, lapses, step-ups, VIX, the 10-year rate and the fee charged are inputs; one-page PDF report. | Yahoo Finance (S&P 500 total return, VIX), FRED (Treasury yields), Social Security Administration (period life tables, 2024 Trustees Report) |
| **Country Risk and Cost of Capital in Latin America** | J.P. Morgan EMBIG spreads for Argentina, Brazil, Chile, Colombia, Ecuador, Mexico and Peru since 2000, the risk-neutral default probabilities they imply at any recovery and horizon, and the equity country risk premium they add to a valuation. How much of country risk is global: a principal-components analysis and each country's regression on the VIX, Treasury yields, the dollar and its main commodity. A fair spread from IMF fundamentals by panel OLS and LightGBM, out of sample, with a what-if for a country's debt, deficit, inflation and growth. A global stress scenario you set (VIX, Treasuries, dollar, commodities) and the next-month forecasts of an AR model, ridge, LightGBM and an LSTM against the random walk. Then the cost of capital of 31 companies listed in New York: the country risk premium measured five ways (rating, CDS, relative volatility, market beta, EMBIG) and applied three ways, in dollars and in local currency. One-page PDF report. | Banco Central de Reserva del Perú (EMBIG), IMF World Economic Outlook, FRED, A. Damodaran (NYU Stern), SEC EDGAR, Yahoo Finance |
| **Counterparty Exposure and XVA** | A development bank's 25 SOFR swaps with five commercial banks, without collateral, simulated on 5,000 Hull–White paths fitted to the SOFR curve and calibrated to three years of Treasury volatility. Exposure profiles by netting set (EE, ENE, 97.5% PFE, EPE, EEPE and Basel IMM exposure at default) against editable credit limits, with the value of netting. CVA, DVA, funding (FCA/FBA) and capital (KVA for counterparty and BA-CVA capital) by bank, with recovery, spreads, funding spread and cost of capital as inputs; wrong-way risk with credit that moves with rates; CVA split across trades (stand-alone, Euler, Shapley) and every adjustment charged to desks. A differential neural network gives CVA and its rate, volatility and credit sensitivities instantly, with a CVA explain for a market move. The book can be resized, flipped or trimmed, the curve shifted and the model set by hand; two valuation dates; one-page PDF report. | U.S. Treasury (par yield curve), FRED (Treasury yields, SOFR, ICE BofA corporate spreads by rating) |
| **CDS Pricer and Credit Curves** | A standard credit default swap priced with the ISDA model: clean upfront, price, accrued rebate, cash at settlement, risky annuity, hazard rate, CS01 and the premium schedule, from a spread or a price, for CDX IG and HY and iTraxx Main and Crossover on any day of the window. The model checked against the cash of 54,000 new index trades the DTCC reported, a 10 million position followed through mark-to-market, variation and initial margin, and what a default does to an index position. Daily five-year spreads and term structures of seven CDX and iTraxx indices since November 2024, their link to cash bonds and equities and the April 2025 shock. A CDS curve for an issuer without quotes (Oracle): a hazard curve fitted to its 45 bonds, CreditGrades on its shares calibrated to one public print, and the market-implied rating against the agency's. One-page PDF report. | DTCC public credit reports (CFTC dissemination), FRED (Treasury yields, ICE BofA spreads, S&P 500, VIX, SOFR, €STR), ECB (AAA yield curve), U.S. Treasury (par yield curve), iShares (LQD holdings), Yahoo Finance |
| **Company Valuation Lab** | A ten-year free-cash-flow DCF with eight inputs whose ranges come from Damodaran's U.S. industry data, and what really drives its value: a tornado chart, Sobol first-order and total indices on 163,840 runs, Shapley effects when the cost of capital moves with terminal growth, and the distribution of value. DCFs of 185 large U.S. companies built from SEC XBRL filings, with next year's growth and margin forecast by walk-forward LightGBM and a Monte Carlo over the forecast ranges, a screen of value against price, and whether these values predicted returns since 2014. 505 all-cash takeovers valued by DCF, trading comparables and precedent transactions against the price paid, with a football field for any deal. One-page PDF report. | SEC EDGAR (XBRL frames, submissions, merger proxies), Yahoo Finance, FRED (10-year Treasury), Damodaran Online |
| **Colombian Bank Treasury** | Funds transfer pricing for the 30 Colombian banks with at least COP 1 trillion of assets: the system's CDT funding curve, replicating portfolios and behavioural maturities of loans and savings, and each bank's net interest margin split into lending, deposit and treasury margins under matched-maturity and overnight FTP. Savings-rate pass-through (error-correction model and LightGBM, out of time since 2024), system margins under any policy-rate move, loan and deposit betas in the 2021–2023 hikes and 2023–2025 cuts, pass-through models with SHAP, each bank's earnings-at-risk from 5,000 rate paths or a single shock, and backtests from December 2021 and December 2023. A pension fund's dollar portfolio hedged with laddered peso forwards priced from resident trades: return, volatility, drawdown and the cash its settlements demand, the minimum-variance ratio and LightGBM and LSTM hedge ratios. One-page PDF report. | Superintendencia Financiera (CUIF and deposit-rate reports, datos.gov.co), Banco de la República (resident forwards, IBR), datos.gov.co (TRM), Yahoo Finance, FRED, EIA, U.S. Treasury |
| **Blended Finance and Guarantees** | A Monte Carlo pricer of partial credit guarantees on emerging-market loans (stochastic default intensity calibrated to each country's sovereign spread curve, wrong-way recoveries, pari-passu or first-loss cover) against a development bank's fee of expected loss plus capital, with the subsidy it implies; fees for 118 countries. GEMs default and recovery statistics for private lending to emerging markets, Vasicek PDs and asset correlations by region and sector, and first-loss, mezzanine and senior sizes for two pools of 40 infrastructure projects from the World Bank PPI database under any correlation, recovery or tenor. Letter-of-credit confirmation fees, forfaiting proceeds and the cheapest payment method by country rating, with shadow ratings for unrated economies. One-page PDF report. | iShares (EMB holdings), U.S. Treasury, GEMs Consortium, World Bank (PPI database, indicators), Damodaran Online |
| **Portfolio Construction Lab** | Twelve asset-class ETFs (U.S. large and small caps, developed and emerging equity, Treasuries, TIPS, investment-grade and high-yield credit, REITs, gold and commodities). Seven allocation methods (1/N, minimum variance, mean-variance, Black–Litterman with a momentum view, equal risk contribution, hierarchical risk parity and minimum CVaR) re-estimated every month since 2010 and compared net of trading costs: wealth, Sharpe ratio, drawdown and turnover. Today's weights and risk contributions under your own window, weight cap, risk aversion and view strength. Risk parity against 60/40: risk budgets, relaxed risk parity with Kalman-filtered expected returns, hidden-Markov regime covariances and the probability of a stressed month ahead. One-page PDF report. | Yahoo Finance (adjusted daily closes), FRED or the U.S. Treasury (3-month bill rate) |
| **IFRS 9 Provisioning** | The quarterly IFRS 9 allowance on 199,254 Fannie Mae mortgages acquired in 2005–2008, at every quarter-end from December 2007 to December 2014. Stage 3 at 90 days past due; Stage 2 under three SICR designs (arrears and modification backstops, a relative lifetime-PD threshold, a LightGBM early-warning score) compared on how many of the next year's defaults they had already caught. 12-month and lifetime ECL from a neural survival model and LightGBM PD and LGD, weighted over baseline, downside and upside scenarios; overlays from realised against predicted defaults; the movement table from opening to closing allowance; and backtests against the losses that followed. Scenario shocks and weights, SICR thresholds and the overlay rule can be changed, and the book is restaged on a one-in-twenty sample of loans. One-page PDF report. | Fannie Mae Single-Family Loan Performance Data (2005–2008 acquisitions), FRED |

![Multi-Currency Bond Portfolio](docs/bond_portfolio.png)

Sample output: [Multi-Currency Bond Portfolio one-page PDF](docs/bond_portfolio_report.pdf)

![FX Forward Calculator](docs/fx_forward_calculator.png)

Sample output: [FX Forward Calculator one-page PDF](docs/fx_forward_quote.pdf)

![Live Market Monitor](docs/market_monitor.png)

Sample output: [Live Market Monitor one-page PDF](docs/market_monitor_report.pdf)

![IRB Capital Calculator](docs/irb.png)

Sample output: [IRB Capital Calculator one-page PDF](docs/irb_report.pdf)

![VaR & ES Backtesting Lab](docs/var_es.png)

Sample output: [VaR & ES Backtesting Lab one-page PDF](docs/var_es_report.pdf)

![PD Scorecard with Reason Codes](docs/pd_scorecard.png)

Sample output: [PD Scorecard with Reason Codes one-page PDF](docs/pd_scorecard_report.pdf)

![SOFR Curve Builder and Portfolio DV01](docs/sofr_book.png)

Sample output: [SOFR Curve Builder and Portfolio DV01 one-page PDF](docs/sofr_dv01_report.pdf)

![CSA Margin Call Simulator](docs/csa.png)

Sample output: [CSA Margin Call Simulator one-page PDF](docs/csa_margin_report.pdf)

![LCR & NSFR Liquidity Monitor](docs/lcr.png)

Sample output: [LCR & NSFR Liquidity Monitor one-page PDF](docs/lcr_nsfr_report.pdf)

![IRRBB: EVE and NII under the Basel Shocks](docs/irrbb.png)

Sample output: [IRRBB: EVE and NII under the Basel Shocks one-page PDF](docs/irrbb_report.pdf)

![Options Pricer and FX Volatility Smile](docs/options.png)

Sample output: [Options Pricer and FX Volatility Smile one-page PDF](docs/options_vol_smile_report.pdf)

![Retirement Spending Simulator](docs/retirement.png)

Sample output: [Retirement Spending Simulator one-page PDF](docs/retirement_spending_report.pdf)

![Variable Annuity GLWB Fee Calculator](docs/va.png)

Sample output: [Variable Annuity GLWB Fee Calculator one-page PDF](docs/va_glwb_report.pdf)

![Country Risk and Cost of Capital in Latin America](docs/crisk.png)

Sample output: [Country Risk and Cost of Capital in Latin America one-page PDF](docs/country_risk_report.pdf)

![Counterparty Exposure and XVA](docs/xva.png)

Sample output: [Counterparty Exposure and XVA one-page PDF](docs/xva_report.pdf)

![CDS Pricer and Credit Curves](docs/cds.png)

Sample output: [CDS Pricer and Credit Curves one-page PDF](docs/cds_report.pdf)

![Company Valuation Lab](docs/val.png)

Sample output: [Company Valuation Lab one-page PDF](docs/valuation_report.pdf)

![Colombian Bank Treasury](docs/treasury.png)

Sample output: [Colombian Bank Treasury one-page PDF](docs/treasury_report.pdf)

![Blended Finance and Guarantees](docs/blended.png)

Sample output: [Blended Finance and Guarantees one-page PDF](docs/blended_report.pdf)

![Portfolio Construction Lab](docs/portfolio.png)

Sample output: [Portfolio Construction Lab one-page PDF](docs/portfolio_report.pdf)

![IFRS 9 Provisioning](docs/ifrs9.png)

Sample output: [IFRS 9 Provisioning one-page PDF](docs/ifrs9_report.pdf)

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
train/<app>/            scripts that retrain those models (extra packages in requirements-train.txt)
tests/                  engine and page tests
scripts/                maintenance scripts
docs/                   screenshots
```

## How the data are produced

- **Multi-Currency Bond Portfolio:** `data/bond_portfolio/` is written by the notebook *A Twelve-Bond Multi-Currency Portfolio* of the notebook portfolio: `portfolio_state.json` (valuation date, zero curves on a common tenor grid, exchange rates, mortgage rate and its beta to the 10-year Treasury, bond terms and calibrated spreads), `history_changes.csv.gz` (the last 750 business days of zero-rate and FX changes) and `reference_valuation.csv` (the notebook's prices, used by the tests).
- **FX Forward Calculator:** `data/fx_forwards/` is written by the notebooks *Pricing USD/COP Forwards Like a Trading Desk* (`usdcop_state.json`, `usdcop_reference_ladder.csv`) and *Pricing EUR/COP Forwards through the Dollar* (`eurcop_state.json`, `eurcop_reference_ladder.csv`); the tests reproduce both notebooks' forward ladders and value dates exactly.
- **Live Market Monitor:** `models/market_monitor/` and `data/market_monitor/demo_*.parquet` are written by `train/market_monitor/train.py` (see its README): two years of hourly bars split by time, scored on the last 30% of hours (volatility R² LightGBM 0.74, LSTM 0.72, HAR 0.68), refitted on everything and saved as LightGBM text files, HAR coefficients and an ONNX LSTM with a parity test. `release_calendar.json` is copied from the agencies' published schedules.
- **IRB Capital Calculator:** `data/irb/` holds the two example books and the reference results of the notebooks *From PD to Risk-Weighted Assets, Step by Step* and *Portfolio Credit Risk – Vasicek, IRB Capital and CreditMetrics*. The tests reproduce the worked example (USD 923,168 of RWA on a USD 1 million loan), the risk-weight table for five asset classes and the 60-corporate book's capital to the cent.
- **VaR & ES Backtesting Lab:** `data/var_es/` holds a snapshot of the eight ETFs' adjusted closes and the reference results of the notebook *VaR & Expected Shortfall Engine with Full Backtesting*. On those prices the tests reproduce the notebook's daily 99% VaR for three methods (within 1e-6), the exception counts, the Z2 statistics and the stressed VaR.
- **PD Scorecard with Reason Codes:** `train/pd_scorecard/train.py` (see its README) downloads the UCI file, repeats the steps of the notebook *PD Scorecard - WoE - IV + Logistic Regression* on the same split and writes the scorecard (`data/pd_scorecard/scorecard.json`), the 9,000 hold-out clients and the challenger (`models/pd_scorecard/`). The tests reproduce the notebook's points table, hold-out Gini of 0.506 and KS of 0.386, the cutoff strategy, the reason-code shares and the fair-lending table exactly, and check that the challenger never moves a PD against its constraints.
- **SOFR Curve Builder and Portfolio DV01:** `scripts/build_sofr_ois_data.py` downloads the SOFR fixings and fifteen business days of DTCC swap reports and writes `data/sofr_ois/` (par rates, trade counts, SOFR history). With `--asof 2026-11-23 --check` it rebuilds the par rates of the notebook *Overnight Index Swaps from the Ground Up* from the raw reports, to 1e-15. The tests reproduce that notebook's zero curves in four currencies, the SOFR Index to within 10⁻⁸, the published 30/90/180-day averages, the convention effects of 31 quarters and the seasoned swap (USD −1,108,586, PV01 −23,310) exactly.
- **CSA Margin Call Simulator:** `scripts/build_csa_data.py` downloads the market data (no API keys) and revalues the netting set trade by trade, writing `data/csa/market.parquet` and `trades_daily.parquet`. On the window of the notebook *Margin Calls under a CSA from Real Market Moves* it reproduces its daily values to the dollar on every day but the last, whose exchange rates FRED published after the notebook ran. From the notebook's netting-set file the tests reproduce its four CSAs, dispute rates, exposure over the margin period of risk, collateral mix and cash-buffer scores exactly.
- **LCR & NSFR Liquidity Monitor:** `scripts/build_lcr_data.py` downloads the H.8 series (no API key) and fits the deposit model with `arch`, writing `data/lcr/`. On the balance sheet of the notebook *LCR & NSFR Engine with Stressed Outflows* the tests reproduce its LCR of 202%, NSFR of 117%, every HQLA and outflow component, the tornado and the Basel and SVB-style scenarios exactly. The history-calibrated run uses the deposit model, and the Fed has revised the H.8 history since the notebook ran, so it is checked within a tolerance (1st percentile −4.19% against −4.31%).
- **IRRBB: EVE and NII under the Basel Shocks:** `scripts/build_irrbb_data.py` downloads the par curve of a chosen day and ten years of key yields from FRED (no API key), bootstraps the Treasury zero curve with QuantLib and picks the liquidity portfolio from the iShares holdings files, writing `data/irrbb/`. The shipped data use the curve of 19 October 2026, the one of the notebook *IRRBB - EVE & NII Under Basel Shock Scenarios*. iShares only serves the latest holdings, so the portfolio comes from a later file; the notebook's own code, run on these files, gives the reference results the tests reproduce to 1e-9, and they stay within 0.05 points of the published ones (worst ΔEVE −9.85% of equity against −9.84%, ΔNII −USD 50.7mm against −50.9mm, historical 1st percentile −USD 902mm against −901mm).
- **Options Pricer and FX Volatility Smile:** The equity book and chain summary are the files exported by the notebook *Equity Options with Black–Scholes and Machine Learning* (chains of 19 October 2026); the tests reproduce its Greeks by leg and by strategy and its scenario grid and Taylor errors exactly. `scripts/build_fx_smile_data.py --asof 2026-11-24` downloads 130 days of DTCC files and the spot and rates without keys and rebuilds the trades of the notebook *The FX Volatility Smile from Reported Option Trades*; the tests reproduce its 396 daily ATM, risk-reversal and butterfly quotes, its delta-convention strikes and its out-of-sample errors (LightGBM included) exactly, and implied against realised volatility to a thousandth of a point.
- **Retirement Spending Simulator:** `scripts/build_retirement_data.py --hqm-month 2026-09` downloads the returns, mortality tables and HQM curve without keys and writes `data/retirement/` (ssa.gov refuses automated requests from some networks, so the SSA parameters are kept in `ssa.json`). `train/retirement/train.py` trains the withdrawal network with PyTorch and exports it to ONNX. The tests reproduce the notebook *Spending in Retirement* exactly for every rule-based strategy on 50,000 bootstrap lifetimes and on every historical start year, and its network results, spending map and worst start years to within 1e-6.
- **Variable Annuity GLWB Fee Calculator:** `scripts/build_va_data.py --asof 2026-10-28 --vix-now 17.10` downloads the index, the VIX and the Treasury yields without keys and writes `data/va/` (the notebook ran during the session of 29 October, when the VIX stood at 17.10; ssa.gov refuses automated requests from some networks, so the cohort death rates are kept in `mortality.csv`). `train/va/train.py` trains the liability proxy and the deep hedges with PyTorch and exports them to ONNX, the proxy with its derivative as a second output. The tests reproduce the notebook *Variable Annuities with a Lifetime Withdrawal Guarantee* exactly for the volatility model, the eight fair fees (base case 0.89%), the timing of payments and the historical cohorts, and to 1e-4 for the hedging results and the 2008 replay.
- **Country Risk and Cost of Capital in Latin America:** `scripts/build_country_risk_data.py` downloads the spreads, the IMF fundamentals and inflation forecasts, the FRED factors, Damodaran's country file, the SEC filings and the prices, and writes `data/country_risk/` (the SEC asks for a contact in `SEC_USER_AGENT`). `train/country_risk/train.py` refits the forecasting models and stores their predictions. The tests reproduce the notebooks *Country Risk in Latin America* (levels, default probabilities, principal components, regressions, fair values, stress, forecast and blow-out scores) and *Cost of Capital in Latin America* (country risk premiums and every company's WACC under the twelve choices, to 1e-6).
- **Counterparty Exposure and XVA:** `scripts/build_xva_data.py` downloads the Treasury par curve (the yearly archive of home.treasury.gov), three years of Treasury yields, the SOFR fixing and the corporate spreads by rating without keys, bootstraps the SOFR curve with QuantLib and writes `data/xva/<date>/`. `train/xva/train.py` trains the CVA networks with PyTorch on single-path CVAs and their pathwise derivatives and exports them to ONNX. The tests reproduce the notebook *XVA Desk - CVA, DVA, FVA, KVA + Desk Attribution* exactly (XVA by bank and desk, the allocations and the wrong-way multipliers) and *IRS Exposure Engine - EE, EPE, PFE, EEPE* to 1e-4 USD mm.
- **CDS Pricer and Credit Curves:** `scripts/build_cds_data.py --lifecycle-end 2026-11-24 --index-end 2026-11-12 --fred-end 2026-11-24 --oracle-asof 2026-10-19` downloads the DTCC credit reports, the curves and the market series without keys, prices every reported trade with the standard model and writes `data/cds/` (Oracle's debt per share is kept in a file, since the SEC asks automated clients for a contact). The tests reproduce the notebooks *The CDS and CDX Trade Lifecycle from Reported Trades* (model against reported cash, positions, messages and index factors) and *Credit Default Swap Indices from Public Trade Reports* (curves, CDS against cash, credit and equities, April 2025) exactly, and *Estimating an Issuer's CDS, OAS and Market-Implied Rating Gap (Oracle)* exactly for the bonds and to 0.001 bp for CreditGrades.
- **Company Valuation Lab:** `scripts/build_valuation_data.py --asof 2026-10-20` downloads the SEC XBRL frames since 2010 and the submissions of the largest filers (the SEC asks for a contact in `SEC_USER_AGENT`), the prices and splits, the 10-year Treasury and Damodaran's industry data, and writes `data/valuation/`; `train/valuation/train.py` fits the walk-forward LightGBM forecasts and values every company-year. The takeover database (505 deals from merger proxies) is the one built by the notebook *Valuing Takeover Targets Three Ways*. The tests reproduce *Global Sensitivity Analysis of a DCF* and the takeover errors exactly, and *A Machine-Learning-Enhanced DCF* within the drift of the SEC frames since the notebook's download (forecast errors to 0.02 points, rank ICs to 0.01).
- **Colombian Bank Treasury:** `scripts/build_treasury_data.py --cuif-end 2026-08 --capt-end 2026-10 --market-end 2026-11-13` downloads the supervisory accounts and deposit-rate reports of every bank from datos.gov.co, Banco de la República's resident forward trades and IBR (its server needs the certificate in `scripts/certs/`), the TRM, the ACWI and AGG ETFs and the market series, and writes `data/treasury/`; when FRED's fredgraph.csv cannot be reached, Brent comes from the EIA (FRED's own source) and the 3-month bill from the Treasury's 13-week rate. `train/treasury/train.py` fits the savings and deposit pass-through models, the LightGBM and LSTM peso forecasts and the earnings-at-risk backtests. The tests reproduce *Funds Transfer Pricing for Colombian Banks* and *Earnings-at-Risk for Colombian Banks* exactly, and *Hedging the Dollar Assets of a Colombian Pension Fund* to 1e-4 points (the LSTM to 1e-3).
- **Blended Finance and Guarantees:** `scripts/build_blended_data.py` downloads the Treasury par curves of 2026, the GEMs Consortium's *Default and Recovery Statistics, Private Lending 1994–2024* (parsed from the PDF), the World Bank PPI database and Damodaran's country ratings, and writes the GEMs calibration, the recovery mixture and the two pools to `data/blended/`. The sovereign spread curves (fitted to the iShares EMB holdings of 19 October 2026, a file iShares replaces daily), the fee surrogate's results and the shadow ratings come from the source notebooks. The tests reproduce *Pricing Partial Credit Guarantees for Blended Finance*, *Blended Finance Tranching for Emerging-Market Loans* and *Pricing Trade Finance from Public Country Risk* exactly.
- **Portfolio Construction Lab:** `scripts/build_portfolio_data.py` downloads the twelve ETFs from 2007 and the 3-month bill rate (FRED, or the Treasury's daily bill rates when FRED does not answer) to `data/portfolio/`. `train/portfolio/train.py` runs both walk-forward tests (about a minute) and saves the monthly weights, the risk-parity returns, the Kalman means and the regime probabilities. The tests reproduce *Portfolio Construction: Mean-Variance, Black–Litterman, HRP, CVaR* and *Risk Parity, Relaxed Risk Parity and Regimes* within the drift of adjusted prices.
- **IFRS 9 Provisioning:** `scripts/build_ifrs9_data.py` reads the Fannie Mae sample files (`sample_2005.zip` to `sample_2008.zip`, which need a free registration and are not redistributed) with DuckDB, adds unemployment, the Case-Shiller index and the 30-year mortgage rate from FRED, and builds 3.8 million loan-quarter snapshots. `train/ifrs9/train.py` (about five minutes) trains the PD, survival, LGD and early-warning models, runs the process on the whole book and saves the models, the quarterly tables and an anonymised one-in-twenty sample of loans to `data/ifrs9/`. The tests reproduce *The IFRS 9 Provisioning Process End to End* within the noise of refitting on other samples of the same loans (allowance within 5% at every quarter-end).

To refresh an app, rerun its notebook and copy the exported files with `python scripts/refresh_app_data.py <app> <notebook>/outputs/app_data`, then run the tests.

## Limitations

- Multi-Currency Bond Portfolio: Curves are official end-of-day data and can lag by a few days (the Bank of England publishes its daily curve with a delay).
- Multi-Currency Bond Portfolio: Bond terms other than the two Bunds are generic; the MBS uses a simple refinancing-incentive prepayment model.
- FX Forward Calculator: The dollar rate is a Treasury-bill proxy, the euro curve is the ECB AAA government curve, and the basis and bid–ask are medians of resident USD/COP trades; for EUR/COP they cover only the peso leg.
- Live Market Monitor: Yahoo Finance data are delayed for most instruments and the free service can rate-limit; the app then shows saved data and says so.
- Live Market Monitor: The direction model is close to a coin toss and is shown to make that point. The implied-volatility range covers more than 80% because it includes overnight risk and a premium.
- IRB Capital Calculator: Standardised risk weights are one per asset class (unrated corporates, regulatory retail, one mortgage weight) and should be set to match the book.
- IRB Capital Calculator: LGD floors, double default, specialised lending and purchased receivables are not modelled.
- VaR & ES Backtesting Lab: Filtered historical simulation uses an EWMA volatility filter rather than the notebook's GARCH(1,1), so it reacts less to volatility clustering and fails Christoffersen's test where the GARCH version passes.
- VaR & ES Backtesting Lab: The portfolio is rebalanced daily to fixed weights, with no transaction costs; the traffic-light zones are defined for 99% VaR and only indicative at other levels.
- PD Scorecard with Reason Codes: "Default" is a missed next payment in 2005 Taiwan, not a 90-days-past-due Basel or IFRS 9 default, and the split is random, so there is no out-of-time test.
- PD Scorecard with Reason Codes: The fair-lending check covers sex, age and marital status only; a U.S. review would also test proxies for race and ethnicity.
- SOFR Curve Builder and Portfolio DV01: Payment dates are not adjusted for holidays and the curves end at ten years; par rates are medians of three weeks of trades.
- SOFR Curve Builder and Portfolio DV01: Bonds are priced at a constant spread over the OIS curve; collateral is cash in dollars, so there is no cross-currency basis.
- CSA Margin Call Simulator: Swaps are valued single-curve off the Treasury curve, and the independent amount uses the regulatory schedule rather than ISDA SIMM.
- CSA Margin Call Simulator: Exposure after default is measured on the realised path, not on simulated scenarios; haircuts, costs and the client's inventory are assumptions.
- LCR & NSFR Liquidity Monitor: The bank is synthetic: H.8 fixes the totals and the splits within them are assumptions shown and editable in the app.
- LCR & NSFR Liquidity Monitor: Runs follow fixed daily rates rather than depositor-level behaviour; the securities loss is a single number and the discount window is assumed open on day 1.
- IRRBB: EVE and NII under the Basel Shocks: The balance sheet is stylised: only the liquidity portfolio holds real bonds, and one SOFR curve (Treasuries plus a fixed swap spread) leaves out basis and credit-spread risk.
- IRRBB: EVE and NII under the Basel Shocks: NII assumes a constant balance sheet with instant pass-through, no prepayment and no floors on loan rates.
- Options Pricer and FX Volatility Smile: Listed stock options are priced as European, and the equity data are one snapshot of delayed quotes.
- Options Pricer and FX Volatility Smile: The FX spot is an hourly close and the rates are money-market curves, not FX-implied rates; packages are treated as single options.
- Retirement Spending Simulator: One U.S. history drives the results, including the network's all-equity choice; no taxes, fees or health shocks.
- Retirement Spending Simulator: The network was trained for the default retiree; with other inputs the page applies the same learned rule.
- Variable Annuity GLWB Fee Calculator: Quarterly model with one flat interest rate: no jumps, no rate risk and no hedge of volatility.
- Variable Annuity GLWB Fee Calculator: Population mortality and a simple lapse rule; no reserves, capital or expenses. The hedging tab uses networks trained for the default contract.
- Country Risk and Cost of Capital in Latin America: IMF fundamentals are today's vintage; politics and elections are outside the models, and one recovery rate is assumed for every country.
- Country Risk and Cost of Capital in Latin America: Company inputs are those of November 2026; betas from two years of weekly returns are noisy and the local-currency WACC assumes equal real rates.
- Counterparty Exposure and XVA: One-factor rates and no collateral; corporate index spreads stand in for the banks' CDS, and the swap-spread curve is an assumption.
- Counterparty Exposure and XVA: Capital is a simplified standardised calculation; the CVA network covers Bank D on the market it was trained on.
- CDS Pricer and Credit Curves: Public reports carry no counterparty names, cap large notionals and do not say which curve each dealer used.
- CDS Pricer and Credit Curves: The issuer curve assumes a zero CDS–bond basis unless the public print is used; the agency rating is entered by hand.
- Not investment advice.
- Company Valuation Lab: A generic DCF for every company: no company-specific margins, buybacks, leases or segment detail.
- Company Valuation Lab: The SEC revises its frames as companies file and amend, so company values move slightly with each download.
- Colombian Bank Treasury: Supervisory accounts give interest income and balances, not contract-level repricing; the same system FTP rates are applied to every bank and balances are held constant in the scenarios.
- Colombian Bank Treasury: Hedge costs are medians of resident trades with no bid–ask or collateral costs; the statistical rate model behind earnings-at-risk extrapolates the latest trend.
- Blended Finance and Guarantees: Guarantee fees assume a private guarantor prices like a bond investor, and GEMs publishes aggregates, so segment counts are rebuilt from rates and shares.
- Blended Finance and Guarantees: Trade-finance costs leave out documentary discrepancies, fraud and the confirming bank's own funding cost.
- Portfolio Construction Lab: Twelve ETFs stand in for asset classes and trading costs are a flat rate per unit of turnover.
- Portfolio Construction Lab: The walk-forward weights are saved; changing the inputs re-optimises today's portfolio only.
- IFRS 9 Provisioning: Undiscounted ECL with flat macro shocks over the horizon; the page restages about 9,100 loans, so quarterly movements are noisier than on the full book.
- IFRS 9 Provisioning: The book is closed: no loans are originated after 2008, so Stage 3 keeps growing while defaulted loans wait to be liquidated.

## License

MIT. See [LICENSE](LICENSE).
