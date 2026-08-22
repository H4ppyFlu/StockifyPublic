from dataclasses import dataclass
from datetime import datetime
from typing import Callable

from domain import storage
from domain.calculations import (
    addSplitPrices, calcEpsValsAnnual, calcPeQuart, calcPEG,
    calcRevenueAnnual, calcRevenueQuart, calcPriceToSalesQuart,
    calcEpsGrowth, calcRevenueGrowth,
)

METRICS = [
    'epsValsAnnual', 'peQuart', 'PEG', 'priceAdj',
    'revenueAnnual', 'revenueQuart', 'priceToSales', 'epsGrowth',
    'revenueGrowth',
]
NO_METRIC2 = 'None'
Y_LABELS: dict[str, str] = {
    'epsValsAnnual': 'Reported EPS',
    'peQuart': 'P/E Quarterly (Split-Adjusted)',
    'PEG': 'PEG Ratio (Split-Adjusted)',
    'priceAdj': 'Split-Adjusted Close Price',
    'revenueAnnual': 'Total Revenue (Annual)',
    'revenueQuart': 'Total Revenue (Quarterly)',
    'priceToSales': 'Price-to-Sales Quarterly',
    'epsGrowth': 'EPS YoY Growth % (Quarterly)',
    'revenueGrowth': 'Revenue YoY Growth % (Quarterly)',
}


@dataclass
class SeriesContext:
    symbol: str
    data: dict
    pricesAdj: dict


def loadSeriesContext(symbol: str) -> SeriesContext:
    data = storage.loadAll(symbol)
    pricesAdj = addSplitPrices(data['pricesWeekly'], data['splits'])
    return SeriesContext(symbol, data, pricesAdj)


def computeSeries(
    metric: str,
    ctx: SeriesContext,
    onStatus: Callable[[str], None] | None = None,
) -> tuple[list[datetime], list[float]] | None:
    if metric == 'epsValsAnnual':
        return calcEpsValsAnnual(ctx.data['earnings'])
    if metric == 'peQuart':
        return calcPeQuart(ctx.data['earnings'], ctx.pricesAdj)
    if metric == 'PEG':
        _, peQuart = calcPeQuart(ctx.data['earnings'], ctx.pricesAdj)
        return calcPEG(ctx.data['earnings'], peQuart)
    if metric == 'epsGrowth':
        return calcEpsGrowth(ctx.data['earnings'])
    if metric in (
        'revenueAnnual', 'revenueQuart', 'priceToSales',
        'revenueGrowth',
    ):
        return computeRevenueSeries(metric, ctx, onStatus)
    return computeAdjPriceSeries(ctx.pricesAdj)


def computeRevenueSeries(
    metric: str,
    ctx: SeriesContext,
    onStatus: Callable[[str], None] | None = None,
) -> tuple[list[datetime], list[float]] | None:
    if ctx.data['incomeStatement'] is None:
        if onStatus is not None:
            onStatus(
                f'{ctx.symbol}: no income statement cached, '
                're-fetch to enable, skipped.'
            )
        return None
    if metric == 'revenueAnnual':
        return calcRevenueAnnual(ctx.data['incomeStatement'])
    if metric == 'revenueQuart':
        return calcRevenueQuart(ctx.data['incomeStatement'])
    if metric == 'priceToSales':
        return calcPriceToSalesQuart(
            ctx.data['incomeStatement'], ctx.data['capMkt']
        )
    return calcRevenueGrowth(ctx.data['incomeStatement'])


def computeAdjPriceSeries(
    pricesAdj: dict,
) -> tuple[list[datetime], list[float]]:
    rows = sorted(
        (datetime.strptime(d, '%Y-%m-%d'), v['4. close'])
        for d, v in pricesAdj.items()
    )
    dates = [row[0] for row in rows]
    vals = [float(row[1]) for row in rows]
    return dates, vals
