import requests

_BASE = 'https://www.alphavantage.co/query'
_REDACTED = '***'


class ApiError(Exception):
    '''
    Raised when an Alpha Vantage request fails. The message is scrubbed
    of the API key, so callers may show it in the UI or a log without
    leaking the credential.
    '''


def redactKey(text: str, apiKey: str) -> str:
    '''
    Replaces every occurrence of apiKey in text with a placeholder.
    Requests embeds the full request URL - apikey query parameter
    included - in its error messages, so any string derived from an
    exception must pass through here before it is displayed.
    '''
    if not apiKey:
        return text
    return text.replace(apiKey, _REDACTED)


def _get(params: dict[str, str], apiKey: str) -> dict:
    '''
    Single funnel for every Alpha Vantage call. Network and decoding
    failures are re-raised as ApiError carrying only a redacted
    message. The ApiError is raised after the except block has exited
    so the original exception is not attached as __context__ either -
    it holds the request URL, and with it the key, in both its message
    and its .request attribute.
    '''
    query = dict(params, apikey=apiKey)
    try:
        return requests.get(_BASE, params=query).json()
    except (requests.RequestException, ValueError) as e:
        message = redactKey(str(e), apiKey)
    # Raised out here, not inside the except block, so the original
    # exception is never attached as __context__ - it holds the key in
    # its message and .request. Keep this dedented if you refactor.
    raise ApiError(message)


def getOverview(symbol: str, apiKey: str) -> dict:
    return _get({'function': 'OVERVIEW', 'symbol': symbol}, apiKey)


def getEarnings(symbol: str, apiKey: str) -> dict:
    return _get({'function': 'EARNINGS', 'symbol': symbol}, apiKey)


def getBalanceSheet(symbol: str, apiKey: str) -> dict:
    return _get({'function': 'BALANCE_SHEET', 'symbol': symbol}, apiKey)


def getIncomeStatement(symbol: str, apiKey: str) -> dict:
    return _get(
        {'function': 'INCOME_STATEMENT', 'symbol': symbol}, apiKey
    )


def tryGetIncomeStatement(symbol: str, apiKey: str) -> dict | None:
    '''
    Best-effort income statement fetch. income_statement.json is an
    optional cache file, so a failure here (rate limit, network)
    returns None instead of raising, letting the caller keep the
    six required files it already has.
    '''
    try:
        return getIncomeStatement(symbol, apiKey)
    except ApiError:
        return None


def getPricesWeekly(symbol: str, apiKey: str) -> dict:
    data = _get(
        {'function': 'TIME_SERIES_WEEKLY_ADJUSTED', 'symbol': symbol},
        apiKey,
    )
    return data['Weekly Adjusted Time Series']


def getSplits(symbol: str, apiKey: str) -> dict:
    return _get({'function': 'SPLITS', 'symbol': symbol}, apiKey)


def searchSymbols(keywords: str, apiKey: str) -> list[dict]:
    try:
        data = _get(
            {'function': 'SYMBOL_SEARCH', 'keywords': keywords}, apiKey
        )
    except ApiError:
        return []
    keyMap = {
        '1. symbol': 'symbol', '2. name': 'name',
        '3. type': 'type',     '4. region': 'region',
        '9. matchScore': 'matchScore',
    }
    return [
        {keyMap[k]: v for k, v in m.items() if k in keyMap}
        for m in data.get('bestMatches', [])
    ]
