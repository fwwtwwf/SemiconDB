import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator

from database import OUT, sql

HOSTS = ["InGaAs", "InP", "GaAs", "InAs"]


def band_gap(db):
    rows = db.execute(sql("q_materials")).fetchall()
    fig, ax = plt.subplots(figsize=(7, 4.7), layout="constrained")
    ax.set_yscale("log")
    for row in rows:
        point = row["Eg_eV"], row["ni_ref_cm3"]
        ax.scatter(*point, s=48, zorder=3, color=f'C{HOSTS.index(row["host"])}')
        left = row["Eg_eV"] > 1
        ax.annotate(
            row["host"],
            point,
            xytext=(-9 if left else 9, 0),
            textcoords="offset points",
            va="center",
            ha="right" if left else "left",
        )
    ax.set(
        title="Собственная концентрация носителей при 300 К",
        xlabel="Ширина запрещённой зоны, эВ",
        ylabel="Собственная концентрация, см⁻³",
    )
    ax.set_ylim(5e5, 4e15)
    ax.yaxis.set_major_locator(FixedLocator([10**k for k in range(6, 16)]))
    ax.grid(alpha=0.3)
    fig.savefig(OUT / "band_gap.png", dpi=180)
    plt.close(fig)


def mobility(db):
    rows = db.execute(sql("q_transport")).fetchall()
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.6), layout="constrained")
    for ax, field, title in zip(axes, ["mu_n", "mu_p"], ["Электроны", "Дырки"]):
        for host, style in zip(HOSTS, ["-", "--", "-.", ":"]):
            points = [(r["density_cm3"], r[field]) for r in rows if r["host"] == host]
            ax.semilogx(*zip(*points), style, label=host, linewidth=2)
        ax.set(title=title, xlabel="Концентрация примеси, см⁻³", xlim=(1e14, 1e19))
        ax.grid(alpha=0.3)
        ax.ticklabel_format(axis="y", style="plain")
        ax.set_ylim(bottom=0)
    axes[0].legend(loc="upper right")
    fig.suptitle("Подвижность носителей заряда при 300 К")
    fig.supylabel("Подвижность, см²/(В·с)", fontsize=10)
    fig.savefig(OUT / "mobility.png", dpi=180)
    plt.close(fig)


def ionization(db):
    rows = db.execute(sql("q_curves")).fetchall()
    fig, ax = plt.subplots(figsize=(7, 4.7), layout="constrained")
    for symbol, style in zip(["Zn", "Mg", "Cd", "Mn"], ["-", "--", "-.", ":"]):
        points = [
            (r["density_cm3"], 100 * r["ionized_fraction"])
            for r in rows
            if r["symbol"] == symbol
        ]
        ax.semilogx(*zip(*points), style, label=symbol, linewidth=2)
    ax.set(
        title="Ионизация акцепторов в In₀.₅₃Ga₀.₄₇As при 300 К",
        xlabel="Концентрация акцепторов, см⁻³",
        ylabel="Доля ионизованных акцепторов, %",
        xlim=(1e15, 1e17),
        ylim=(77, 101),
    )
    ax.legend(loc="lower left")
    ax.grid(alpha=0.3)
    fig.savefig(OUT / "ionization.png", dpi=180)
    plt.close(fig)


def plot_all(db):
    OUT.mkdir(exist_ok=True)
    band_gap(db)
    mobility(db)
    ionization(db)
