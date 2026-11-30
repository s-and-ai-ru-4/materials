"""Draw an x-y plot with its regression line.

Covers the "X-Y Plots" section of https://realpython.com/python-statistics/
"""

import matplotlib.pyplot as plt
import numpy as np
import scipy.stats

plt.style.use("ggplot")


def main():
    """Generate sample x-y data, fit a linear regression, and plot both.

    Seeds NumPy's RNG (`seed=0`), builds `x = [0, 1, ..., 20]` and noisy
    `y = 5 + 2 * x + 2 * randn(21)` (`y[0] = 8.528105...`, `y[-1] = 39.894020...`),
    then runs the decisive state transition `scipy.stats.linregress(x, y)` to
    collapse the 21 pairs into `slope = 1.8155...`, `intercept = 7.6861...`, and
    `r = 0.9867...`, which determine the legend label and regression line.

    Example:
        >>> import matplotlib
        >>> matplotlib.use("Agg")
        >>> import matplotlib.pyplot as plt
        >>> from unittest.mock import patch
        >>> import plot_xy
        >>> with patch.object(plt, "show") as mock_show:
        ...     plot_xy.main()
        >>> mock_show.call_count
        1
        >>> ax = plt.gca()
        >>> ax.get_xlabel(), ax.get_ylabel()
        ('x', 'y')
        >>> [line.get_label() for line in ax.get_lines()]
        ['Data points', 'Regression line: y=7.69+1.82x, r=0.99']
        >>> plt.close("all")
    """
    np.random.seed(seed=0)
    x = np.arange(21)
    y = 5 + 2 * x + 2 * np.random.randn(21)

    slope, intercept, r, *__ = scipy.stats.linregress(x, y)
    line = f"Regression line: y={intercept:.2f}+{slope:.2f}x, r={r:.2f}"

    fig, ax = plt.subplots()
    ax.plot(x, y, linewidth=0, marker="s", label="Data points")
    ax.plot(x, intercept + slope * x, label=line)
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    ax.legend(facecolor="white")
    plt.show()


if __name__ == "__main__":
    main()
