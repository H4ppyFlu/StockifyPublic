import os
import time
import threading
import tkinter as tk
from tkinter import ttk

from domain import storage
from ui.chartPanel import ChartPanel
from ui.chatPanel import ChatPanel
from domain.config import ALPHAVANTAGE_API_KEY
from domain.calculations import addSplitPrices, calcCapMkt
from domain.collectDataAlphaV import (
    searchSymbols, getOverview, getEarnings, getSplits,
    getBalanceSheet, getPricesWeekly, tryGetIncomeStatement,
)
from domain.seriesData import METRICS, NO_METRIC2

API_KEY = ALPHAVANTAGE_API_KEY


class StockifyApp:
    def __init__(self, root: tk.Tk, apiKey: str) -> None:
        self._root = root
        self._apiKey = apiKey
        self._searchResults: list[dict] = []

        root.columnconfigure(1, weight=1)
        root.columnconfigure(2, weight=0)
        root.rowconfigure(0, weight=1)

        self._buildLeft()
        self._chartPanel = ChartPanel(
            self._root, column=1, onStatus=self._statusVar.set
        )
        self._chatPanel = ChatPanel(self._root, column=2)
        self._refreshCachedList()

    def _buildLeft(self) -> None:
        left = tk.Frame(self._root, padx=6, pady=6)
        left.grid(row=0, column=0, sticky='nsew')

        self._buildSearchPanel(left)
        self._buildCachedPanel(left)
        self._buildMetricRow(left)

        tk.Button(
            left, text='Plot Selected', command=self._onPlot
        ).pack(fill='x')

        self._statusVar = tk.StringVar(value='Ready.')
        tk.Label(
            left, textvariable=self._statusVar,
            anchor='w', wraplength=210,
        ).pack(fill='x', pady=(6, 0))

    def _buildSearchPanel(self, parent: tk.Frame) -> None:
        frame = tk.LabelFrame(
            parent, text='Symbol Search', padx=4, pady=4
        )
        frame.pack(fill='x', pady=(0, 6))

        row = tk.Frame(frame)
        row.pack(fill='x')
        self._entrySearch = tk.Entry(row)
        self._entrySearch.pack(side='left', fill='x', expand=True)
        self._entrySearch.bind('<Return>', lambda _: self._onSearch())
        tk.Button(
            row, text='Search', command=self._onSearch
        ).pack(side='left', padx=(4, 0))

        self._searchBox = tk.Listbox(frame, height=6, width=34)
        self._searchBox.pack(fill='x', pady=(4, 0))

        self._btnFetch = tk.Button(
            frame, text='Fetch & Cache', command=self._onFetch
        )
        self._btnFetch.pack(fill='x', pady=(4, 0))

    def _buildCachedPanel(self, parent: tk.Frame) -> None:
        frame = tk.LabelFrame(
            parent, text='Cached Symbols', padx=4, pady=4
        )
        frame.pack(fill='x', pady=(0, 6))

        self._cachedBox = tk.Listbox(
            frame, height=8, width=34, selectmode='multiple'
        )
        self._cachedBox.pack(fill='x')
        tk.Button(
            frame, text='Refresh List',
            command=self._refreshCachedList,
        ).pack(fill='x', pady=(4, 0))

    def _buildMetricRow(self, parent: tk.Frame) -> None:
        row = tk.Frame(parent)
        row.pack(fill='x', pady=(0, 4))
        tk.Label(row, text='Metric:').pack(side='left')
        self._metricVar = tk.StringVar(value=METRICS[0])
        ttk.Combobox(
            row, textvariable=self._metricVar,
            values=METRICS, state='readonly', width=18,
        ).pack(side='left', padx=(4, 0))

        row2 = tk.Frame(parent)
        row2.pack(fill='x', pady=(0, 4))
        tk.Label(
            row2, text='Metric 2 (single symbol only):'
        ).pack(side='left')
        self._metric2Var = tk.StringVar(value=NO_METRIC2)
        ttk.Combobox(
            row2, textvariable=self._metric2Var,
            values=[NO_METRIC2] + METRICS, state='readonly', width=18,
        ).pack(side='left', padx=(4, 0))

    def _refreshCachedList(self) -> None:
        self._cachedBox.delete(0, 'end')
        if not os.path.isdir(storage.DATA_ROOT):
            return
        for name in sorted(os.listdir(storage.DATA_ROOT)):
            if storage.isCached(name):
                self._cachedBox.insert('end', name)

    def _onSearch(self) -> None:
        keywords = self._entrySearch.get().strip()
        if not keywords:
            return
        self._statusVar.set(f'Searching "{keywords}"...')
        self._root.update_idletasks()
        results = searchSymbols(keywords, self._apiKey)
        self._searchResults = results
        self._searchBox.delete(0, 'end')
        if not results:
            self._statusVar.set('No results.')
            return
        for r in results:
            self._searchBox.insert(
                'end', f"{r['symbol']}  {r['name']}"
            )
        self._statusVar.set(f'{len(results)} result(s).')

    def _onFetch(self) -> None:
        sel = self._searchBox.curselection()
        if not sel:
            self._statusVar.set(
                'Select a symbol from search results first.'
            )
            return
        symbol = self._searchResults[sel[0]]['symbol']
        self._btnFetch.config(state='disabled')
        self._statusVar.set(f'Fetching {symbol}...')
        threading.Thread(
            target=self._fetchThread, args=(symbol,), daemon=True
        ).start()

    def _fetchThread(self, symbol: str) -> None:
        def status(msg: str) -> None:
            self._root.after(0, lambda: self._statusVar.set(msg))

        try:
            status(f'[{symbol}] Fetching overview...')
            overview = getOverview(symbol, self._apiKey)
            time.sleep(2)
            status(f'[{symbol}] Fetching earnings...')
            earnings = getEarnings(symbol, self._apiKey)
            time.sleep(2)
            status(f'[{symbol}] Fetching balance sheet...')
            balanceSheet = getBalanceSheet(symbol, self._apiKey)
            time.sleep(2)
            status(f'[{symbol}] Fetching weekly prices...')
            pricesWeekly = getPricesWeekly(symbol, self._apiKey)
            time.sleep(2)
            status(f'[{symbol}] Fetching splits...')
            splits = getSplits(symbol, self._apiKey)
            sharesOutstanding = int(overview['SharesOutstanding'])
            pricesAdj = addSplitPrices(pricesWeekly, splits)
            capMkt = calcCapMkt(pricesAdj, sharesOutstanding)
            storage.save(symbol, 'overview.json', overview)
            storage.save(symbol, 'earnings.json', earnings)
            storage.save(symbol, 'balance_sheet.json', balanceSheet)
            storage.save(symbol, 'weekly_prices.json', pricesWeekly)
            storage.save(symbol, 'market_cap.json', capMkt)
            storage.save(symbol, 'splits.json', splits)
            time.sleep(2)
            status(f'[{symbol}] Fetching income statement...')
            incomeStatement = tryGetIncomeStatement(symbol, self._apiKey)
            if incomeStatement is not None:
                storage.save(
                    symbol, 'income_statement.json', incomeStatement
                )
            else:
                status(
                    f'[{symbol}] Income statement fetch failed '
                    '(revenue metrics unavailable).'
                )
            self._root.after(
                0, lambda: self._onFetchDone(symbol, None)
            )
        except Exception as e:
            self._root.after(
                0, lambda err=e: self._onFetchDone(symbol, err)
            )

    def _onFetchDone(self, symbol: str, err: Exception | None) -> None:
        self._btnFetch.config(state='normal')
        if err:
            self._statusVar.set(f'Error fetching {symbol}: {err}')
        else:
            self._statusVar.set(f'{symbol} cached successfully.')
            self._refreshCachedList()

    def _onPlot(self) -> None:
        indices = self._cachedBox.curselection()
        if not indices:
            self._statusVar.set('Select one or more symbols to plot.')
            return
        symbols = [self._cachedBox.get(i) for i in indices]
        metric = self._metricVar.get()
        metric2 = self._metric2Var.get()
        self._chartPanel.plotSymbols(symbols, metric, metric2)


def main() -> None:
    root = tk.Tk()
    root.title('Stockify')
    root.geometry('1550x700')
    StockifyApp(root, API_KEY)
    root.mainloop()


if __name__ == '__main__':
    main()
