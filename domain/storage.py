import os
import json

# Anchored to the project root, NOT to this file's directory, so the
# cache stays at <root>/data no matter how deep this module is
# nested. Deriving it from __file__ alone would silently relocate
# the cache on any move and orphan every already-fetched symbol.
# STOCKIFY_DATA_DIR overrides it outright.
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(_THIS_DIR)
DATA_ROOT = os.environ.get(
    'STOCKIFY_DATA_DIR', os.path.join(PROJECT_ROOT, 'data')
)


def dirSymbol(symbol: str) -> str:
    return os.path.join(DATA_ROOT, symbol.upper())


def _path(symbol: str, name: str) -> str:
    return os.path.join(dirSymbol(symbol), name)


def isCached(symbol: str) -> bool:
    '''
    Returns True only when all six required data files exist for the
    symbol. Requires all six so a partially failed fetch is retried in
    full. income_statement.json is a separate, optional seventh file
    and is intentionally not part of this check, so older cached
    symbols remain valid without it.
    '''
    files = (
        'overview.json', 'earnings.json', 'balance_sheet.json',
        'weekly_prices.json', 'market_cap.json', 'splits.json',
    )
    return all(os.path.exists(_path(symbol, f)) for f in files)


def save(symbol: str, name: str, data: dict) -> None:
    os.makedirs(dirSymbol(symbol), exist_ok=True)
    with open(_path(symbol, name), 'w') as f:
        json.dump(data, f)


def load(symbol: str, name: str) -> dict:
    with open(_path(symbol, name), 'r') as f:
        return json.load(f)


def loadOptional(symbol: str, name: str) -> dict | None:
    try:
        return load(symbol, name)
    except FileNotFoundError:
        return None


def loadAll(symbol: str) -> dict:
    return {
        'overview':       load(symbol, 'overview.json'),
        'earnings':       load(symbol, 'earnings.json'),
        'balanceSheet':   load(symbol, 'balance_sheet.json'),
        'pricesWeekly':   load(symbol, 'weekly_prices.json'),
        'capMkt':         load(symbol, 'market_cap.json'),
        'splits':         load(symbol, 'splits.json'),
        'incomeStatement': loadOptional(
            symbol, 'income_statement.json'
        ),
    }
