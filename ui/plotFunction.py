import sys
import matplotlib.pyplot as plt

from domain import storage
from domain.calculations import (
    calcEpsValsAnnual, calcPeQuart, addSplitPrices
)

symbol = sys.argv[1] if len(sys.argv) > 1 else 'PFE'
data = storage.loadAll(symbol)

earnings = data['earnings']
pricesAdj = addSplitPrices(data['pricesWeekly'], data['splits'])

try:
    datesAnnual, epsValsAnnual = calcEpsValsAnnual(earnings)
except KeyError as e:
    print(f'No annual EPS for {symbol}: {e}')
    sys.exit(1)

datesQuart, peQuart = calcPeQuart(earnings, pricesAdj)
if datesQuart:
    plt.figure(figsize=(10, 6))
    plt.plot(datesQuart, peQuart, marker='o', linestyle='-')
    plt.title(f'P/E Quarterly Approx for {symbol}')
    plt.xlabel('Fiscal Date Ending')
    plt.ylabel('P/E (Quarterly Approx)')
    plt.grid(True)
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.show()

if datesAnnual:
    plt.figure(figsize=(10, 6))
    plt.plot(datesAnnual, epsValsAnnual, marker='o', linestyle='-')
    plt.title(f'Annual Earnings for {symbol}')
    plt.xlabel('Fiscal Date Ending')
    plt.ylabel('Reported EPS')
    plt.grid(True)
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.show()
