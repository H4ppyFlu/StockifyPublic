import math
from datetime import datetime


def calcCapMkt(pricesWeekly: dict, sharesOutstanding: int) -> dict:
    '''
    Calculates weekly historical market cap from pre-fetched price data.
    Accepts sharesOutstanding to avoid a redundant getOverview() API call.
    '''
    capMkt = {}
    for date, weekData in pricesWeekly.items():
        closePrice = float(weekData['4. close'])
        capMkt[date] = closePrice * sharesOutstanding
    return capMkt


def _getClosestCapMkt(
    targetDate: datetime, capMktDict: dict
) -> float | None:
    minDiff = float('inf')
    closestVal = None
    for dateStr, val in capMktDict.items():
        dateObj = datetime.strptime(dateStr, '%Y-%m-%d')
        diff = abs((dateObj - targetDate).days)
        if diff < minDiff:
            minDiff = diff
            closestVal = val
    return closestVal

def addSplitPrices(pricesWeekly: dict, splits: dict) -> dict:
    '''
    Returns a new dict with '4. close' divided by the cumulative split
    factor for all splits whose effective_date is after each price date.
    '''
    splitData = splits.get('data')
    if not splitData:
        return pricesWeekly

    splitEvents: list[tuple[datetime, float]] = []
    for s in splitData:
        splitDate = datetime.strptime(s['effective_date'], '%Y-%m-%d')
        factor = float(s['split_factor'])
        splitEvents.append((splitDate, factor))

    adjusted: dict = {}
    for dateStr, weekData in pricesWeekly.items():
        priceDate = datetime.strptime(dateStr, '%Y-%m-%d')
        cumFactor = 1.0
        for splitDate, factor in splitEvents:
            if priceDate < splitDate:
                cumFactor *= factor
        entry = dict(weekData)
        if cumFactor != 1.0:
            entry['4. close'] = str(
                float(weekData['4. close']) / cumFactor
            )
        adjusted[dateStr] = entry

    return adjusted



def getClosestPriceWeekly(
    targetDate: datetime, pricesWeeklyDict: dict
) -> dict | None:
    minDiff = float('inf')
    closestVal = None
    for dateStr, val in pricesWeeklyDict.items():
        dateObj = datetime.strptime(dateStr, '%Y-%m-%d')
        diff = abs((dateObj - targetDate).days)
        if diff < minDiff:
            minDiff = diff
            closestVal = val
    return closestVal


def calcEpsValsAnnual(
    earnings: dict
) -> tuple[list[datetime], list[float]]:
    if 'annualEarnings' not in earnings:
        raise KeyError('annualEarnings')
    datesAnnual: list[datetime] = []
    epsValsAnnual: list[float] = []
    for entry in earnings['annualEarnings']:
        try:
            date = datetime.strptime(
                entry['fiscalDateEnding'], '%Y-%m-%d'
            )
            eps = float(entry['reportedEPS'])
            datesAnnual.append(date)
            epsValsAnnual.append(eps)
        except (KeyError, ValueError) as e:
            print(f'Error parsing annual entry: {entry}, error: {e}')
    return datesAnnual, epsValsAnnual


def calcPeQuart(
    earnings: dict, pricesWeekly: dict
) -> tuple[list[datetime], list[float]]:
    epsQuarterly = earnings.get('quarterlyEarnings', [])
    datesQuart: list[datetime] = []
    epsValsQuart: list[float] = []
    for entry in epsQuarterly:
        try:
            date = datetime.strptime(
                entry['fiscalDateEnding'], '%Y-%m-%d'
            )
            eps = float(entry['reportedEPS'])
            datesQuart.append(date)
            epsValsQuart.append(eps)
        except (KeyError, ValueError) as e:
            print(
                f'Error parsing quarterly entry: {entry}, error: {e}'
            )

    peVals: list[float | None] = []
    for j, date in enumerate(datesQuart):
        priceEntry = getClosestPriceWeekly(date, pricesWeekly)
        if priceEntry is not None and priceEntry != 0:
            epsSum = sum(
                epsValsQuart[j:min(len(epsValsQuart), j + 4)]
            )
            if epsSum > 0:
                peVals.append(
                    float(priceEntry['4. close']) / epsSum
                )
            else:
                peVals.append(None)
        else:
            peVals.append(None)

    peQuart = [v if v is not None else float('nan') for v in peVals]
    return datesQuart, peQuart

def calcRevenueAnnual(
    incomeStatement: dict
) -> tuple[list[datetime], list[float]]:
    if 'annualReports' not in incomeStatement:
        raise KeyError('annualReports')
    datesAnnual: list[datetime] = []
    revenueValsAnnual: list[float] = []
    for entry in incomeStatement['annualReports']:
        try:
            date = datetime.strptime(
                entry['fiscalDateEnding'], '%Y-%m-%d'
            )
            revenue = float(entry['totalRevenue'])
            datesAnnual.append(date)
            revenueValsAnnual.append(revenue)
        except (KeyError, ValueError) as e:
            print(f'Error parsing annual entry: {entry}, error: {e}')
    return datesAnnual, revenueValsAnnual


def calcRevenueQuart(
    incomeStatement: dict
) -> tuple[list[datetime], list[float]]:
    revenueQuarterly = incomeStatement.get('quarterlyReports', [])
    datesQuart: list[datetime] = []
    revenueValsQuart: list[float] = []
    for entry in revenueQuarterly:
        try:
            date = datetime.strptime(
                entry['fiscalDateEnding'], '%Y-%m-%d'
            )
            revenue = float(entry['totalRevenue'])
            datesQuart.append(date)
            revenueValsQuart.append(revenue)
        except (KeyError, ValueError) as e:
            print(
                f'Error parsing quarterly entry: {entry}, error: {e}'
            )
    return datesQuart, revenueValsQuart


def calcPriceToSalesQuart(
    incomeStatement: dict, capMkt: dict
) -> tuple[list[datetime], list[float]]:
    datesQuart, revenueValsQuart = calcRevenueQuart(incomeStatement)

    ratioVals: list[float | None] = []
    for j, date in enumerate(datesQuart):
        capMktVal = _getClosestCapMkt(date, capMkt)
        revenueSum = sum(
            revenueValsQuart[j:min(len(revenueValsQuart), j + 4)]
        )
        if capMktVal is not None and revenueSum > 0:
            ratioVals.append(capMktVal / revenueSum)
        else:
            ratioVals.append(None)

    priceToSales = [
        v if v is not None else float('nan') for v in ratioVals
    ]
    return datesQuart, priceToSales


def calcPEG(
    earnings: dict, peQuart: list[float]
) -> tuple[list[datetime], list[float]]:
    '''
    PEG = trailing P/E divided by YoY TTM (trailing-4-quarter) EPS
    growth, so both halves of the ratio use the same trailing-twelve-
    month earnings basis as calcPeQuart (rather than mixing TTM
    earnings with a single quarter's YoY growth). NaN whenever growth
    is zero or negative, since PEG has no standard meaning for flat
    or shrinking earnings.
    '''
    epsQuarterly = earnings.get('quarterlyEarnings', [])
    datesQuart: list[datetime] = []
    epsValsQuart: list[float] = []
    for entry in epsQuarterly:
        try:
            date = datetime.strptime(
                entry['fiscalDateEnding'], '%Y-%m-%d'
            )
            eps = float(entry['reportedEPS'])
            datesQuart.append(date)
            epsValsQuart.append(eps)
        except (KeyError, ValueError) as e:
            print(
                f'Error parsing quarterly entry: {entry}, error: {e}'
            )

    pegVals: list[float] = []
    for j in range(len(epsValsQuart)):
        pe = peQuart[j] if j < len(peQuart) else float('nan')
        if j + 8 > len(epsValsQuart) or math.isnan(pe):
            pegVals.append(float('nan'))
            continue
        ttmNow = sum(epsValsQuart[j:j + 4])
        ttmYearAgo = sum(epsValsQuart[j + 4:j + 8])
        if ttmYearAgo <= 0:
            pegVals.append(float('nan'))
            continue
        growth = (ttmNow - ttmYearAgo) / ttmYearAgo * 100
        pegVals.append(pe / growth if growth > 0 else float('nan'))

    return datesQuart, pegVals


def calcEpsGrowth(
    earnings: dict
) -> tuple[list[datetime], list[float]]:
    epsQuarterly = earnings.get('quarterlyEarnings', [])
    datesQuart: list[datetime] = []
    epsValsQuart: list[float] = []
    for entry in epsQuarterly:
        try:
            date = datetime.strptime(
                entry['fiscalDateEnding'], '%Y-%m-%d'
            )
            eps = float(entry['reportedEPS'])
            datesQuart.append(date)
            epsValsQuart.append(eps)
        except (KeyError, ValueError) as e:
            print(
                f'Error parsing quarterly entry: {entry}, error: {e}'
            )

    growthVals: list[float] = []
    for j in range(len(epsValsQuart)):
        if j + 4 >= len(epsValsQuart) or epsValsQuart[j + 4] == 0:
            growthVals.append(float('nan'))
            continue
        growth = (
            (epsValsQuart[j] - epsValsQuart[j + 4])
            / epsValsQuart[j + 4] * 100
        )
        growthVals.append(growth)

    return datesQuart, growthVals

def calcRevenueGrowth(
    incomeStatement: dict
) -> tuple[list[datetime], list[float]]:
    datesQuart, revenueValsQuart = calcRevenueQuart(incomeStatement)

    growthVals: list[float] = []
    for j in range(len(revenueValsQuart)):
        if j + 4 >= len(revenueValsQuart) or revenueValsQuart[j + 4] == 0:
            growthVals.append(float('nan'))
            continue
        growth = (
            (revenueValsQuart[j] - revenueValsQuart[j + 4])
            / revenueValsQuart[j + 4] * 100
        )
        growthVals.append(growth)

    return datesQuart, growthVals