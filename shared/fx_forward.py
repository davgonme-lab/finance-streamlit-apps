"""FX forward pricing for USD/COP and EUR/COP: holiday calendars, value dates, covered interest parity,
implied devaluation in three conventions, NDF settlement and mark-to-market."""
import datetime as dt

import numpy as np
from dateutil.easter import easter
from dateutil.relativedelta import relativedelta


# --- Holiday calendars built from their rules ------------------------------------------------
def _next_monday(d):
    return d + dt.timedelta(days=(7 - d.weekday()) % 7)


def co_holidays(year):
    """Colombian public holidays (fixed, Ley Emiliani Mondays, Easter-based) plus the year's last weekday,
    when banks do not settle."""
    fixed = [dt.date(year, 1, 1), dt.date(year, 5, 1), dt.date(year, 7, 20), dt.date(year, 8, 7),
             dt.date(year, 12, 8), dt.date(year, 12, 25)]
    emiliani = [_next_monday(dt.date(year, m, d)) for m, d in [(1, 6), (3, 19), (6, 29), (8, 15), (10, 12), (11, 1), (11, 11)]]
    e = easter(year)
    easter_based = [e - dt.timedelta(days=3), e - dt.timedelta(days=2), e + dt.timedelta(days=43),
                    e + dt.timedelta(days=64), e + dt.timedelta(days=71)]
    dec31 = dt.date(year, 12, 31)
    last_weekday = dec31 - dt.timedelta(days=max(dec31.weekday() - 4, 0))
    return set(fixed + emiliani + easter_based + [last_weekday])


def _nth_weekday(year, month, weekday, n):
    d = dt.date(year, month, 1)
    d += dt.timedelta(days=(weekday - d.weekday()) % 7)
    return d + dt.timedelta(weeks=n - 1)


def _last_weekday(year, month, weekday):
    d = dt.date(year, month + 1, 1) - dt.timedelta(days=1)
    return d - dt.timedelta(days=(d.weekday() - weekday) % 7)


def us_holidays(year):
    """Federal Reserve holidays (a Sunday holiday moves to Monday; Saturday holidays are not moved)."""
    days = [dt.date(year, 1, 1), _nth_weekday(year, 1, 0, 3), _nth_weekday(year, 2, 0, 3), _last_weekday(year, 5, 0),
            dt.date(year, 7, 4), _nth_weekday(year, 9, 0, 1), _nth_weekday(year, 10, 0, 2), dt.date(year, 11, 11),
            _nth_weekday(year, 11, 3, 4), dt.date(year, 12, 25)]
    if year >= 2022:
        days.append(dt.date(year, 6, 19))
    return {d + dt.timedelta(days=1) if d.weekday() == 6 else d for d in days}


def target2_holidays(year):
    e = easter(year)
    return {dt.date(year, 1, 1), e - dt.timedelta(days=2), e + dt.timedelta(days=1), dt.date(year, 5, 1),
            dt.date(year, 12, 25), dt.date(year, 12, 26)}


_YEARS = range(2005, 2041)
HOLIDAYS = {"CO": set().union(*[co_holidays(y) for y in _YEARS]), "US": set().union(*[us_holidays(y) for y in _YEARS]),
            "EU": set().union(*[target2_holidays(y) for y in _YEARS])}
CALENDARS = {"USD/COP": ("CO", "US"), "EUR/COP": ("CO", "EU", "US")}


def is_good(d, cals):
    return d.weekday() < 5 and not any(d in HOLIDAYS[c] for c in cals)


def add_business_days(d, n, cals):
    while n > 0:
        d += dt.timedelta(days=1)
        n -= is_good(d, cals)
    return d


def modified_following(d, cals):
    x = d
    while not is_good(x, cals):
        x += dt.timedelta(days=1)
    if x.month != d.month:
        x = d
        while not is_good(x, cals):
            x -= dt.timedelta(days=1)
    return x


def spot_date(trade, cals, lag=2):
    return add_business_days(trade, lag, cals)


def value_date(trade, months, cals, lag=2):
    s = spot_date(trade, cals, lag)
    return modified_following(s + relativedelta(months=months), cals) if months > 0 else s


# --- Rates and pricing --------------------------------------------------------------------------
def rate_at(pillars, days_map, d):
    """Simple rate (decimal) at d days, linear in maturity between pillars (flat beyond the ends)."""
    pts = sorted((days_map[k], v) for k, v in pillars.items() if k in days_map and v is not None)
    x, y = np.array([p[0] for p in pts], float), np.array([p[1] for p in pts], float)
    return float(np.interp(d, x, y)) / 100


def grid_rate(grid, d):
    """Simple rate (decimal) from a daily grid {"1": r1, "2": r2, ...} in percent."""
    keys = np.array(sorted(int(k) for k in grid))
    vals = np.array([grid[str(k)] for k in keys], float)
    return float(np.interp(d, keys, vals)) / 100


def forward(spot, d, i_quote, i_base):
    """Covered interest parity with simple actual/360 rates: quote-currency rate over base-currency rate."""
    return spot * (1 + i_quote * d / 360) / (1 + i_base * d / 360)


def devaluations(fwd, spot, d):
    x = fwd / spot
    return {"nominal": (x - 1) * 360 / d, "effective": x ** (365 / d) - 1, "continuous": np.log(x) * 365 / d}


def forward_from_devaluation(spot, dev, d, convention):
    if convention == "effective":
        return spot * (1 + dev) ** (d / 365)
    if convention == "continuous":
        return spot * np.exp(dev * d / 365)
    return spot * (1 + dev * d / 360)


def ndf_settlement_usd(notional_base, strike, fixing):
    """Cash paid to the buyer of the base currency, in the settlement currency (USD for USD/COP)."""
    return notional_base * (fixing - strike) / fixing


def mark_to_market(notional_base, strike, fwd_now, i_quote, d_left):
    """Value in quote currency of a forward bought at `strike`, discounted at the quote-currency rate."""
    return notional_base * (fwd_now - strike) / (1 + i_quote * d_left / 360)


def bucket_for(days, bucket_days):
    return min(bucket_days, key=lambda b: abs(bucket_days[b] - days))
