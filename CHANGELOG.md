# Changelog

All notable changes to this repository. Versions follow the apps as they are added.

## [0.2.0]
### Added
- FX Forward Calculator: USD/COP and EUR/COP forwards, value dates on the Colombian, U.S. and TARGET2 calendars, implied devaluation in three conventions, two-way quote, NDF settlement, mark-to-market and a one-page PDF quote.
- `scripts/refresh_app_data.py` to copy the data exported by the notebooks.

## [0.1.0]
### Added
- Multipage app skeleton: shared "About this app" section, "What the numbers say" box, numbered figure captions, light and dark theme, test workflow.
- One-page PDF report builder shared by every page (`shared/report.py`).
- Multi-Currency Bond Portfolio: twelve bonds in five currencies, named stress scenarios, curve and FX shocks, key-rate DV01, historical VaR/ES and a scenario PDF report.
