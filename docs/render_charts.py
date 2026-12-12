"""Render the README's charts from the gold tables (docs/img/*.png)."""
from __future__ import annotations

import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
GOLD = Path(os.environ.get("RM_GOLD", ROOT / "data" / "gold"))
IMG = Path(os.environ.get("RM_IMG", ROOT / "docs" / "img"))

INK, INK2, GRID, GREY = "#191919", "#666666", "#e6e6e6", "#b8b8b8"
BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
SEQ = ["#bcd7f5", "#7fb2ec", "#3d8ae0", "#1a5aa8"]  # one hue, light -> dark

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
    "figure.dpi": 150, "savefig.bbox": "tight", "text.color": INK,
})


def title(ax, head: str, sub: str) -> None:
    ax.set_title(head, loc="left", fontsize=12, fontweight="bold", color=INK, pad=22)
    ax.text(0, 1.02, sub, transform=ax.transAxes, fontsize=9, color=INK2, va="bottom")


def source(fig, text: str) -> None:
    fig.text(0.01, -0.02, text, fontsize=7.5, color=INK2, ha="left", va="top")


def rent_to_income(m: pd.DataFrame) -> None:
    d = m.dropna(subset=["rent_to_income_2br"])
    if d.empty:
        return
    year = int(d["year"].max())
    d = d[d["year"] == year].sort_values("rent_to_income_2br")
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    colors = [BLUE if f else GREY for f in d["in_operator_footprint"]]
    ax.barh(d["cma_name"], d["rent_to_income_2br"] * 100, color=colors, height=0.62)
    ax.axvline(30, color=ORANGE, lw=1.5)
    ax.text(30.4, -0.9, "30% of income", color=INK2, fontsize=8, va="bottom")
    for y, v in enumerate(d["rent_to_income_2br"] * 100):
        ax.text(v + 0.4, y, f"{v:.0f}%", va="center", fontsize=8, color=INK)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Average 2-bedroom rent, a year, as a share of median family income (%)")
    title(ax, f"Rent against income, {year}",
          "Blue: the CMAs where the fictional operator owns buildings")
    source(fig, "Sources: CMHC Rental Market Survey (StatCan 34-10-0133); StatCan 11-10-0009 (tax data). "
                "Income is median total income of all census families, before tax; renters earn less.")
    fig.savefig(IMG / "rent_to_income.png")
    plt.close(fig)


def rent_and_vacancy(m: pd.DataFrame) -> None:
    pick = {"Toronto": BLUE, "Vancouver": ORANGE, "Calgary": AQUA, "Montréal": YELLOW}
    d = m[m["cma_name"].isin(pick)].dropna(subset=["avg_rent_2br"])
    if d.empty:
        return
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.9))
    for name, color in pick.items():
        s = d[d["cma_name"] == name].sort_values("year")
        axes[0].plot(s["year"], s["avg_rent_2br"], color=color, lw=2)
        axes[0].annotate(name, (s["year"].iloc[-1], s["avg_rent_2br"].iloc[-1]), xytext=(4, 0),
                         textcoords="offset points", va="center", fontsize=8, color=INK)
        v = s.dropna(subset=["vacancy_rate"])
        axes[1].plot(v["year"], v["vacancy_rate"], color=color, lw=2)
        if len(v):
            axes[1].annotate(name, (v["year"].iloc[-1], v["vacancy_rate"].iloc[-1]), xytext=(4, 0),
                             textcoords="offset points", va="center", fontsize=8, color=INK)
    axes[1].axhline(3, color=INK2, lw=1, ls="--")
    axes[1].text(d["year"].min(), 3.1, "3%: roughly balanced", fontsize=8, color=INK2, va="bottom")
    title(axes[0], "Average 2-bedroom rent", "Dollars a month, October survey")
    title(axes[1], "Vacancy rate", "Percent, purpose-built apartments")
    for ax in axes:
        ax.set_xlim(d["year"].min() - 0.3, d["year"].max() + 1.6)
    fig.tight_layout(w_pad=3)
    source(fig, "Source: CMHC Rental Market Survey (StatCan 34-10-0133 and 34-10-0127).")
    fig.savefig(IMG / "rent_and_vacancy.png")
    plt.close(fig)


def supply(m: pd.DataFrame) -> None:
    m = m.sort_values(["cma_code", "year"]).copy()
    m["new_residents"] = m.groupby("cma_code")["population"].diff()
    d = m.dropna(subset=["completions", "new_residents"])
    if d.empty:
        return
    last = sorted(d["year"].unique())[-3:]
    d = d[d["year"].isin(last)].groupby(["cma_name", "in_operator_footprint"], as_index=False)[
        ["completions", "new_residents"]].sum()
    d = d[d["new_residents"] > 0]
    d["per100"] = d["completions"] / d["new_residents"] * 100
    d = d.sort_values("per100")
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    ax.barh(d["cma_name"], d["per100"], color=[BLUE if f else GREY for f in d["in_operator_footprint"]],
            height=0.62)
    for y, v in enumerate(d["per100"]):
        ax.text(v + 0.4, y, f"{v:.0f}", va="center", fontsize=8)
    ax.axvline(40, color=ORANGE, lw=1.5)
    ax.text(40.5, -0.9, "about 1 home per 2.5 people", fontsize=8, color=INK2, va="bottom")
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Homes completed per 100 added residents")
    title(ax, f"Is supply keeping up? {last[0]}-{last[-1]}",
          "Completions of all dwelling types against population growth, three years combined")
    source(fig, "Sources: CMHC starts and completions (StatCan 34-10-0154); population estimates "
                "(StatCan 17-10-0148). The 2.5 line is average household size, a rule of thumb.")
    fig.savefig(IMG / "supply.png")
    plt.close(fig)


def loss_to_lease(ltl: pd.DataFrame) -> None:
    d = ltl.groupby(["property_name", "rent_controlled"], as_index=False)["annual_mark_to_market"].sum()
    d = d.sort_values("annual_mark_to_market")
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    ax.barh(d["property_name"], d["annual_mark_to_market"] / 1000,
            color=[BLUE if c else AQUA for c in d["rent_controlled"]], height=0.62)
    for y, v in enumerate(d["annual_mark_to_market"] / 1000):
        ax.text(v + 5, y, f"${v:,.0f}K", va="center", fontsize=8)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Annual rent if every occupied unit were at today's market rent, less today's rent ($K)")
    handles = [plt.Rectangle((0, 0), 1, 1, color=BLUE), plt.Rectangle((0, 0), 1, 1, color=AQUA)]
    ax.legend(handles, ["Rent-controlled (first occupied by Nov 2018)", "Exempt (newer)"],
              loc="lower right", frameon=False, fontsize=8)
    title(ax, "Where the rent upside sits (fictional operator)",
          f"Loss-to-lease by building at {ltl['as_of_month'].iloc[0]}; it is only realized when a unit turns over")
    source(fig, "Synthetic data generated by synthetic/generate_portfolio.py.")
    fig.savefig(IMG / "loss_to_lease.png")
    plt.close(fig)


def arrears(pm: pd.DataFrame) -> None:
    d = pm.groupby("month")[["aged_0_30", "aged_31_60", "aged_61_90", "aged_over_90"]].sum() / 1000
    fig, ax = plt.subplots(figsize=(10, 3.6))
    x = pd.to_datetime(d.index + "-01")
    bottom = None
    labels = ["0-30 days", "31-60", "61-90", "Over 90"]
    for col, color, lab in zip(d.columns, SEQ, labels, strict=True):
        ax.bar(x, d[col], width=24, bottom=bottom, color=color, label=lab, edgecolor="white", linewidth=0.6)
        bottom = d[col] if bottom is None else bottom + d[col]
    ax.legend(ncol=4, frameon=False, fontsize=8, loc="upper left")
    ax.set_ylabel("$K owed at month end")
    ax.grid(axis="x", visible=False)
    title(ax, "Rent arrears by age (fictional operator)", "Payments clear the oldest charges first")
    source(fig, "Synthetic data generated by synthetic/generate_portfolio.py.")
    fig.savefig(IMG / "arrears.png")
    plt.close(fig)


def main() -> None:
    IMG.mkdir(parents=True, exist_ok=True)
    market = pd.read_csv(GOLD / "mart_market_cma_year.csv", dtype={"cma_code": str})
    rent_to_income(market)
    rent_and_vacancy(market)
    supply(market)
    loss_to_lease(pd.read_csv(GOLD / "mart_loss_to_lease.csv"))
    arrears(pd.read_csv(GOLD / "mart_portfolio_month.csv"))
    print(f"charts written to {IMG}")


if __name__ == "__main__":
    main()
