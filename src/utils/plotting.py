"""
Publication-Quality Plotting Utilities
========================================

Creates matplotlib/seaborn plots for the research paper/notebook.
All plots follow academic publication standards:
- Clear axis labels with units
- Legend positioning
- Error bars with confidence intervals
- Consistent color scheme
- High DPI for publication
"""

from __future__ import annotations
import numpy as np
import matplotlib.pyplot as plt
import matplotlib as mpl
import seaborn as sns
from dataclasses import dataclass
from typing import Optional
from pathlib import Path


@dataclass
class PlotConfig:
    """Global plot configuration."""
    figsize: tuple = (10, 7)
    dpi: int = 150
    style: str = "seaborn-v0_8-whitegrid"
    font_size: int = 12
    title_size: int = 14
    save_dir: str = "results/figures"
    palette: str = "deep"

    def apply(self):
        """Apply plot configuration globally."""
        plt.style.use(self.style)
        mpl.rcParams.update({
            'font.size': self.font_size,
            'axes.titlesize': self.title_size,
            'axes.labelsize': self.font_size,
            'xtick.labelsize': self.font_size - 1,
            'ytick.labelsize': self.font_size - 1,
            'legend.fontsize': self.font_size - 1,
            'figure.figsize': self.figsize,
            'figure.dpi': self.dpi,
            'savefig.dpi': self.dpi * 2,
            'savefig.bbox': 'tight',
        })
        sns.set_palette(self.palette)


def create_revenue_plot(
    results: list,
    title: str = "Attacker Revenue vs Hashrate Fraction",
    xlabel: str = "Attacker Hashrate Fraction (α)",
    ylabel: str = "Relative Revenue (REV)",
    save_path: Optional[str] = None,
    show_honest_line: bool = True,
    config: Optional[PlotConfig] = None,
) -> plt.Figure:
    """Create revenue vs alpha plot with CIs.

    Reproduces Figure 1 from Sapirshtein et al.

    Args:
        results: List of SimulationResult objects.
        save_path: If provided, save figure to this path.
        show_honest_line: If True, show REV=α line (honest baseline).
    """
    cfg = config or PlotConfig()
    cfg.apply()

    fig, ax = plt.subplots(figsize=cfg.figsize)

    # Group results by strategy
    strategies = {}
    for r in results:
        name = r.strategy_name if hasattr(r, 'strategy_name') else r.get('strategy_name', 'Unknown')
        if name not in strategies:
            strategies[name] = {'alphas': [], 'revs': [], 'ci_lo': [], 'ci_hi': []}

        alpha = r.alpha if hasattr(r, 'alpha') else r.get('alpha', 0)
        mean = r.mean_revenue if hasattr(r, 'mean_revenue') else r.get('mean_revenue', 0)
        ci_l = r.ci_lower if hasattr(r, 'ci_lower') else r.get('ci_lower', mean)
        ci_h = r.ci_upper if hasattr(r, 'ci_upper') else r.get('ci_upper', mean)

        strategies[name]['alphas'].append(alpha)
        strategies[name]['revs'].append(mean)
        strategies[name]['ci_lo'].append(ci_l)
        strategies[name]['ci_hi'].append(ci_h)

    colors = sns.color_palette("deep", len(strategies) + 1)

    for idx, (name, data) in enumerate(strategies.items()):
        alphas = np.array(data['alphas'])
        revs = np.array(data['revs'])
        ci_lo = np.array(data['ci_lo'])
        ci_hi = np.array(data['ci_hi'])

        sort_idx = np.argsort(alphas)
        alphas, revs, ci_lo, ci_hi = alphas[sort_idx], revs[sort_idx], ci_lo[sort_idx], ci_hi[sort_idx]

        ax.plot(alphas, revs, 'o-', color=colors[idx], label=name, markersize=4, linewidth=2)
        ax.fill_between(alphas, ci_lo, ci_hi, alpha=0.15, color=colors[idx])

    if show_honest_line:
        alpha_range = np.linspace(0, 0.5, 100)
        ax.plot(alpha_range, alpha_range, '--', color='gray', alpha=0.7,
                label='Honest (REV = α)', linewidth=1.5)

    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.legend(loc='upper left', framealpha=0.9)
    ax.set_xlim(0, 0.5)
    ax.grid(True, alpha=0.3)

    if save_path:
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path)

    return fig


def create_heatmap(
    data_matrix: np.ndarray,
    x_labels: np.ndarray,
    y_labels: np.ndarray,
    title: str = "Revenue Heatmap: REV = f(α, delay)",
    xlabel: str = "Network Delay d_{a,h} (seconds)",
    ylabel: str = "Attacker Hashrate (α)",
    save_path: Optional[str] = None,
    annotate: bool = True,
    config: Optional[PlotConfig] = None,
) -> plt.Figure:
    """Create a 2D heatmap of revenue across (α, delay) grid."""
    cfg = config or PlotConfig()
    cfg.apply()

    fig, ax = plt.subplots(figsize=(12, 8))

    fmt = '.3f' if annotate and data_matrix.shape[0] <= 15 else ''
    sns.heatmap(
        data_matrix,
        xticklabels=[f"{d:.1f}" for d in x_labels],
        yticklabels=[f"{a:.2f}" for a in y_labels],
        cmap='YlOrRd',
        annot=annotate and data_matrix.shape[0] <= 15,
        fmt=fmt,
        ax=ax,
        cbar_kws={'label': 'Relative Revenue (REV)'},
    )

    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.set_title(title)

    if save_path:
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path)

    return fig


def create_3d_surface(
    alpha_range: np.ndarray,
    delay_range: np.ndarray,
    revenue_matrix: np.ndarray,
    title: str = "Revenue Surface: REV = f(α, delay)",
    save_path: Optional[str] = None,
    config: Optional[PlotConfig] = None,
) -> plt.Figure:
    """Create a 3D surface plot of revenue."""
    cfg = config or PlotConfig()
    cfg.apply()

    fig = plt.figure(figsize=(12, 9))
    ax = fig.add_subplot(111, projection='3d')

    X, Y = np.meshgrid(delay_range, alpha_range)
    surf = ax.plot_surface(X, Y, revenue_matrix, cmap='viridis',
                           alpha=0.8, edgecolor='none')

    ax.set_xlabel('Delay d_{a,h} (s)')
    ax.set_ylabel('Hashrate α')
    ax.set_zlabel('Revenue (REV)')
    ax.set_title(title)
    fig.colorbar(surf, ax=ax, shrink=0.5, label='REV')

    if save_path:
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path)

    return fig
