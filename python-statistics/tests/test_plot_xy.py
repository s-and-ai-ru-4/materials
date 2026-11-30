"""Focused tests for ``main`` in ``python-statistics/plot_xy.py``.

Preconditions established by source lines in ``python-statistics/plot_xy.py``:
- Line 10: ``plt.style.use("ggplot")`` configures the matplotlib style at import.
- Line 13: ``def main():`` defines the zero-argument public entry point.
- Line 39: ``np.random.seed(seed=0)`` seeds NumPy's legacy RNG deterministically.
- Line 40: ``x = np.arange(21)`` defines the 21-point domain ``[0, ..., 20]``.
- Line 41: ``y = 5 + 2 * x + 2 * np.random.randn(21)`` defines noisy targets.
- Line 43: ``slope, intercept, r, *__ = scipy.stats.linregress(x, y)`` is the
  decisive state transition from ``(x, y)`` arrays to OLS parameters.
- Line 44: ``line = f"Regression line: y={intercept:.2f}+{slope:.2f}x, r={r:.2f}"``
  formats the legend string from the fitted scalars.
- Lines 46-52: plot data points, plot ``intercept + slope * x``, label axes
  ``"x"`` and ``"y"``, create white-faced legend, and call ``plt.show()``.
"""

import doctest
from unittest.mock import patch

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import scipy.stats

import plot_xy


def test_smallest_valid_regression_and_main_call():
    """Smallest valid 2-point regression and smallest valid zero-arg ``main()`` call."""
    # Smallest non-degenerate linear regression input (2 distinct x points)
    # matching plot_xy.py line 18 (scipy.stats.linregress) and line 19 (format).
    x_small = [0.0, 1.0]
    y_small = [5.0, 7.0]
    slope, intercept, r, *_ = scipy.stats.linregress(x_small, y_small)
    label = f"Regression line: y={intercept:.2f}+{slope:.2f}x, r={r:.2f}"
    assert (slope, intercept, r) == (2.0, 5.0, 1.0)
    assert label == "Regression line: y=5.00+2.00x, r=1.00"

    # Smallest (and only) valid call to main() takes 0 arguments (line 13).
    plt.close("all")
    with patch.object(plt, "show") as mock_show:
        result = plot_xy.main()
    assert result is None
    assert mock_show.call_count == 1
    plt.close("all")


def test_main_ordinary_execution_intermediate_and_final_state():
    """Verify intermediate arrays, regression scalars, and plot state in ``main()``."""
    plt.close("all")
    with patch.object(plt, "show") as mock_show:
        plot_xy.main()

    mock_show.assert_called_once_with()
    fig = plt.gcf()
    assert len(fig.axes) == 1
    ax = fig.axes[0]

    # Axis labels from lines 24-25
    assert ax.get_xlabel() == "x"
    assert ax.get_ylabel() == "y"

    # Series labels from lines 19, 22, 23
    lines = ax.get_lines()
    assert len(lines) == 2
    assert lines[0].get_label() == "Data points"
    assert lines[1].get_label() == "Regression line: y=7.69+1.82x, r=0.99"

    # Independently verified x and y data from lines 14-16
    expected_x = list(range(21))
    np.testing.assert_array_equal(lines[0].get_xdata(), expected_x)
    y_data = lines[0].get_ydata()
    assert len(y_data) == 21
    assert round(float(y_data[0]), 6) == 8.528105
    assert round(float(y_data[-1]), 6) == 39.89402

    # Regression line endpoints from line 18 + line 23 (intercept + slope * x)
    expected_slope = 1.815516496054567
    expected_intercept = 7.686139995938007
    reg_y = lines[1].get_ydata()
    assert abs(float(reg_y[0]) - expected_intercept) < 1e-12
    assert (
        abs(float(reg_y[-1]) - (expected_intercept + expected_slope * 20))
        < 1e-12
    )

    # Legend entries match plotted series
    legend_texts = [t.get_text() for t in ax.get_legend().get_texts()]
    assert legend_texts == [
        "Data points",
        "Regression line: y=7.69+1.82x, r=0.99",
    ]
    plt.close("all")


def test_main_docstring_example_executes():
    """Execute the worked docstring example on ``plot_xy.main`` via doctest."""
    results = doctest.testmod(plot_xy, verbose=False)
    assert results.attempted > 0, (
        "Expected at least one doctest example in plot_xy"
    )
    assert results.failed == 0, f"Doctest failures: {results}"
