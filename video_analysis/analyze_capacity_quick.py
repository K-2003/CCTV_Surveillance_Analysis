
from analyze_capacity import (
    ROOT,
    analyze_run,
    check_inputs,
    METRICS
)

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ==========================================
# FOUR REQUIRED EXPERIMENTS
# ==========================================

CASES = [
    (30, 2, 100, 0),
    (30, 4, 100, 0),
    (30, 6, 100, 0),
    (30, 4, 1000, 0)
]

LABELS = [
    "2 Mbps\n100 Mbps",
    "4 Mbps\n100 Mbps",
    "6 Mbps\n100 Mbps",
    "4 Mbps\n1 Gbps"
]

# ==========================================
# OUTPUT DIRECTORIES
# ==========================================

OUT = ROOT / "results" / "quick_capacity_results"

GRAPHS = ROOT / "graphs" / "quick_capacity"

OUT.mkdir(parents=True, exist_ok=True)
GRAPHS.mkdir(parents=True, exist_ok=True)

# ==========================================
# CHECK REQUIRED SIMULATION FILES
# ==========================================

print("Checking simulation files...", flush=True)

check_inputs(CASES)

records = []
per_camera = []

# ==========================================
# ANALYZE FOUR SIMULATIONS
# ==========================================

for i, (n, rate, bw, rep) in enumerate(CASES, 1):

    print(
        f"\nAnalyzing {i}/4: "
        f"Cameras={n}, "
        f"Bitrate={rate} Mbps, "
        f"Link={bw} Mbps",
        flush=True
    )

    result, rows = analyze_run(
        n, rate, bw, rep
    )

    result["Loss_And_Interruption_Free"] = (
        result["Packets_Sent"] ==
        result["Packets_Received"]
        and result["Interruption_Percent"] == 0
    )

    records.append(result)
    per_camera.extend(rows)

    print(
        "Throughput:",
        result["Throughput_Mbps"]
    )

    print(
        "Packet loss:",
        result["Packet_Loss_Percent"]
    )

    print(
        "Frame loss:",
        result["Frame_Loss_Percent"]
    )

    print(
        "PSNR:",
        result["PSNR_dB"]
    )

    print(
        "SSIM:",
        result["Mean_SSIM"]
    )

# ==========================================
# SAVE CSV RESULTS
# ==========================================

df = pd.DataFrame(records)

df.to_csv(
    OUT / "quick_capacity_runs.csv",
    index=False
)

pd.DataFrame(per_camera).to_csv(
    OUT / "quick_capacity_per_camera.csv",
    index=False
)

# ==========================================
# PERFORMANCE METRICS
# ==========================================

metrics = METRICS[:10] + [

    (
        "PSNR_dB",
        "Video Quality - PSNR",
        "dB"
    ),

    (
        "Mean_SSIM",
        "Video Quality - SSIM",
        "SSIM"
    )
]

# ==========================================
# GRAPH FUNCTION
# ==========================================

def draw_graph(ax, metric, title, unit):

    values = df[metric].to_numpy(dtype=float)

    x = np.arange(len(values))

    finite = np.isfinite(values)

    colors = np.array([
        "steelblue",
        "darkorange",
        "indianred",
        "seagreen"
    ])

    ax.bar(
        x[finite],
        values[finite],
        color=colors[finite],
        width=0.6
    )

    # Handle infinite PSNR correctly

    for j in x[np.isposinf(values)]:

        ax.text(
            j, 0.9,
            "∞",
            transform=ax.get_xaxis_transform(),
            ha="center",
            fontsize=15
        )

    ax.set_title(
        title,
        fontweight="bold"
    )

    ax.set_ylabel(unit)

    ax.set_xticks(x)
    ax.set_xticklabels(LABELS)

    ax.tick_params(
        axis="x",
        labelsize=8
    )

    ax.grid(
        axis="y",
        alpha=0.25
    )

# ==========================================
# INDIVIDUAL GRAPHS
# ==========================================

for metric, title, unit in metrics:

    fig, ax = plt.subplots(
        figsize=(9, 6)
    )

    draw_graph(
        ax, metric, title, unit
    )

    fig.tight_layout()

    fig.savefig(
        GRAPHS / f"quick_{metric.lower()}.png",
        dpi=200,
        bbox_inches="tight"
    )

    plt.close(fig)

# ==========================================
# FINAL COMPARATIVE DASHBOARD
# ==========================================

fig, axes = plt.subplots(
    4, 3,
    figsize=(18, 16)
)

fig.suptitle(
    "CCTV CAPACITY PLANNING\n"
    "Bitrate and Link Bandwidth Comparison\n"
    "30 Cameras - Single Seed per Configuration",
    fontsize=20,
    fontweight="bold"
)

for ax, (metric, title, unit) in zip(
    axes.flat, metrics
):

    draw_graph(
        ax, metric, title, unit
    )

fig.tight_layout(
    rect=[0, 0, 1, 0.93],
    pad=3
)

fig.savefig(
    GRAPHS / "Quick_Capacity_Dashboard.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)

# ==========================================
# FINAL RESULTS
# ==========================================

print("\nFINAL CAPACITY PLANNING RESULTS\n")

columns = [
    "Cameras",
    "Bitrate_Mbps",
    "Link_Mbps",
    "Throughput_Mbps",
    "Packet_Loss_Percent",
    "Frame_Loss_Percent",
    "Interruption_Percent",
    "PSNR_dB",
    "Mean_SSIM",
    "Loss_And_Interruption_Free"
]

print(
    df[columns].round(4).to_string(index=False)
)

print("\n===================================")
print("QUICK CAPACITY ANALYSIS COMPLETED")
print("===================================")

print("Results:", OUT)
print("Graphs:", GRAPHS)

print(
    "Note: One seed per configuration. "
    "No confidence intervals calculated."
)
