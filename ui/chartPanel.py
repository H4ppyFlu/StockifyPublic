import tkinter as tk
from dataclasses import dataclass
from datetime import datetime
from tkinter import ttk
from typing import Callable

import matplotlib.pyplot as plt
import numpy as np
from dateutil.relativedelta import relativedelta
from matplotlib.axes import Axes
from matplotlib.backends.backend_tkagg import (
    FigureCanvasTkAgg, NavigationToolbar2Tk,
)

from domain.seriesData import (
    NO_METRIC2, Y_LABELS, loadSeriesContext, computeSeries,
)

RANGE_OPTIONS: dict[str, relativedelta | None] = {
    '6M': relativedelta(months=6),
    '1Y': relativedelta(years=1),
    '3Y': relativedelta(years=3),
    '5Y': relativedelta(years=5),
    'All': None,
}


@dataclass
class PlotOutcome:
    metric: str
    metric2: str
    plotted: list[str]
    metric2Note: str


class ChartPanel:
    """Owns the right-hand figure/axes/canvas/toolbar, the range
    radiobuttons, and the full zoom/range state machine. StockifyApp's
    only entry point is plotSymbols(); everything else is internal.
    """

    def __init__(
        self, master: tk.Misc, column: int,
        onStatus: Callable[[str], None],
    ) -> None:
        self._onStatus = onStatus
        self._buildRight(master, column)

    def _buildRight(self, master: tk.Misc, column: int) -> None:
        right = tk.Frame(master)
        right.grid(row=0, column=column, sticky='nsew')
        right.rowconfigure(0, weight=0)
        right.rowconfigure(1, weight=1)
        right.columnconfigure(0, weight=1)

        self._buildRangeRow(right)

        self._fig, self._ax = plt.subplots(figsize=(9, 6))
        self._ax2: Axes | None = None
        self._settingRangeProgrammatically = False
        # The actual xlim_changed connection is (re)made in
        # plotSymbols, since Axes.clear() resets the axes' callback
        # registry.
        self._canvas = FigureCanvasTkAgg(self._fig, master=right)
        self._canvas.get_tk_widget().grid(
            row=1, column=0, sticky='nsew'
        )

        toolbar = NavigationToolbar2Tk(
            self._canvas, right, pack_toolbar=False
        )
        toolbar.update()
        toolbar.grid(row=2, column=0, sticky='ew')

    def _buildRangeRow(self, parent: tk.Frame) -> None:
        row = tk.Frame(parent)
        row.grid(row=0, column=0, sticky='ew')
        self._rangeVar = tk.StringVar(value='All')
        self._rangeButtons: list[ttk.Radiobutton] = []
        for label in RANGE_OPTIONS:
            btn = ttk.Radiobutton(
                row, text=label, value=label, variable=self._rangeVar,
                style='Toolbutton', command=self._onRangeSelect,
                state='disabled',
            )
            btn.pack(side='left', padx=(0, 4))
            self._rangeButtons.append(btn)

    def plotSymbols(
        self, symbols: list[str], metric: str, metric2: str,
    ) -> None:
        if self._ax2 is not None:
            self._ax2.remove()
            self._ax2 = None
        self._ax.clear()
        # Axes.clear() resets the axes' internal callback registry, so
        # the xlim_changed connection from _buildRight must be redone
        # on every plot, not just once at startup.
        self._ax.callbacks.connect('xlim_changed', self._onXlimChanged)

        # ax.plot()'s own implicit autoscale (and _finalizePlot's/
        # _applyRange's draws) must not be mistaken for a manual
        # toolbar zoom, which would wrongly deselect the active range.
        self._settingRangeProgrammatically = True
        plotted = self._plotPrimaryMetric(symbols, metric)
        metric2Note = self._handleSecondaryMetric(symbols, metric2)
        self._finalizePlot(
            PlotOutcome(metric, metric2, plotted, metric2Note)
        )
        self._settingRangeProgrammatically = False

    def _plotPrimaryMetric(
        self, symbols: list[str], metric: str,
    ) -> list[str]:
        plotted: list[str] = []
        for symbol in symbols:
            try:
                ctx = loadSeriesContext(symbol)
                result = computeSeries(
                    metric, ctx, onStatus=self._onStatus
                )
                if result is None:
                    continue
                dates, vals = result
                if not dates:
                    self._onStatus(
                        f'{symbol}: no data for {metric}, skipped.'
                    )
                    continue
                self._ax.plot(
                    dates, vals, marker='o',
                    linestyle='-', label=symbol,
                )
                plotted.append(symbol)
            except Exception as e:
                self._onStatus(f'Error plotting {symbol}: {e}')
        return plotted

    def _plotSecondaryMetric(self, symbol: str, metric: str) -> str:
        try:
            ctx = loadSeriesContext(symbol)
            result = computeSeries(
                metric, ctx, onStatus=self._onStatus
            )
        except Exception as e:
            return f'Metric 2 error: {e}'

        if result is None:
            return f'Metric 2 ({metric}) unavailable, skipped.'
        dates, vals = result
        if not dates:
            return f'Metric 2 ({metric}): no data, skipped.'

        self._ax2 = self._ax.twinx()
        self._ax2.plot(
            dates, vals, marker='s', linestyle='--',
            color='tab:orange', label=f'{metric} (right axis)',
        )
        self._ax2.set_ylabel(Y_LABELS.get(metric, metric))
        return f'Metric 2: {metric} (right axis).'

    def _handleSecondaryMetric(
        self, symbols: list[str], metric2: str,
    ) -> str:
        if metric2 == NO_METRIC2:
            return ''
        if len(symbols) != 1:
            return 'Metric 2 ignored (select exactly one symbol).'
        return self._plotSecondaryMetric(symbols[0], metric2)

    def _applyLegend(self) -> None:
        handles, labels = self._ax.get_legend_handles_labels()
        if self._ax2 is not None:
            handles2, labels2 = self._ax2.get_legend_handles_labels()
            handles = handles + handles2
            labels = labels + labels2
        self._ax.legend(handles, labels)

    def _onRangeSelect(self) -> None:
        self._applyRange(self._rangeVar.get())

    def _activeAxes(self) -> list[Axes]:
        return [ax for ax in (self._ax, self._ax2) if ax is not None]

    def _hasPlot(self) -> bool:
        return any(ax.get_lines() for ax in self._activeAxes())

    def _setRangeButtonsEnabled(self, enabled: bool) -> None:
        state = 'normal' if enabled else 'disabled'
        for btn in self._rangeButtons:
            btn.config(state=state)

    def _onXlimChanged(self, _ax: Axes) -> None:
        if not self._settingRangeProgrammatically:
            self._rangeVar.set('')

    def _applyRange(self, rangeKey: str) -> None:
        if not self._hasPlot():
            return
        self._settingRangeProgrammatically = True
        delta = RANGE_OPTIONS.get(rangeKey)
        if delta is None:
            self._applyFullRange()
        else:
            self._applyWindowedRange(rangeKey, delta)
        # autoscale()'s limit recompute (and thus its xlim_changed
        # event) is deferred until draw(), so draw() must happen
        # before the flag is cleared, not after.
        self._canvas.draw()
        self._settingRangeProgrammatically = False

    def _applyFullRange(self) -> None:
        for ax in self._activeAxes():
            ax.relim()
            ax.autoscale()

    def _applyWindowedRange(
        self, rangeKey: str, delta: relativedelta,
    ) -> None:
        xMax = datetime.now()
        xMin = xMax - delta
        self._ax.set_xlim(xMin, xMax)
        inWindow = sum(
            self._rescaleYToWindow(ax, xMin, xMax)
            for ax in self._activeAxes()
        )
        if inWindow == 0:
            self._onStatus(
                f'No data in the last {rangeKey} for the current plot.'
            )

    def _rescaleYToWindow(
        self, ax: Axes, xMin: datetime, xMax: datetime,
    ) -> int:
        yVals = np.concatenate([
            np.asarray(line.get_ydata())[
                (np.asarray(line.get_xdata()) >= xMin)
                & (np.asarray(line.get_xdata()) <= xMax)
            ]
            for line in ax.get_lines()
        ] or [np.array([])])
        yVals = yVals[~np.isnan(yVals)]
        if yVals.size == 0:
            return 0
        yLo, yHi = float(yVals.min()), float(yVals.max())
        span = yHi - yLo
        if span == 0:
            span = abs(yHi) or 1.0
        pad = span * 0.05
        ax.set_ylim(yLo - pad, yHi + pad)
        return yVals.size

    def _finalizePlot(self, outcome: PlotOutcome) -> None:
        if not outcome.plotted and self._ax2 is None:
            self._setRangeButtonsEnabled(False)
            self._onStatus(' '.join(filter(None, [
                f'No data plotted for {outcome.metric}.',
                outcome.metric2Note,
            ])))
            return

        hasSecondary = self._ax2 is not None
        title = (
            outcome.metric if not hasSecondary
            else f'{outcome.metric} vs {outcome.metric2}'
        )
        self._ax.set_title(title)
        self._ax.set_xlabel('Fiscal Date Ending')
        if outcome.plotted:
            self._ax.set_ylabel(
                Y_LABELS.get(outcome.metric, outcome.metric)
            )
        self._ax.grid(True)
        self._applyLegend()
        self._fig.autofmt_xdate()
        # No canvas.draw() here: _applyRange() below always redraws
        # once (it's unconditionally reached whenever we get this far,
        # since _hasPlot() is guaranteed true), so an earlier draw
        # here would just be discarded, unseen, work.

        plottedMsg = (
            f'Plotted: {", ".join(outcome.plotted)}.' if outcome.plotted
            else f'{outcome.metric}: no data plotted.'
        )
        self._onStatus(' '.join(filter(None, [
            plottedMsg, outcome.metric2Note,
        ])))

        self._setRangeButtonsEnabled(True)
        self._applyRange(self._rangeVar.get() or 'All')
