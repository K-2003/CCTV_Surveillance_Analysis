
from pathlib import Path
import pandas as pd
import numpy as np

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ==========================================
# PROJECT DIRECTORIES
# ==========================================

ROOT = Path(__file__).resolve().parent.parent

RESULTS = ROOT / "results"
GRAPHS = ROOT / "graphs"

LOGS = (
    ROOT / "simulations" /
    "results" / "video_logs"
)

FINAL_DIR = RESULTS / "final_results"

FINAL_DIR.mkdir(parents=True, exist_ok=True)
GRAPHS.mkdir(parents=True, exist_ok=True)

CAMERA_COUNTS = [5, 10, 15, 20, 25, 30]

# ==========================================
# LOAD PREVIOUS ANALYSIS RESULTS
# ==========================================

network = pd.read_csv(
    RESULTS / "network_results" /
    "network_results.csv"
)

frames = pd.read_csv(
    RESULTS / "frame_loss_results" /
    "frame_loss_results.csv"
)

freeze = pd.read_csv(
    RESULTS / "freeze_results" /
    "freeze_results.csv"
)

quality = pd.read_csv(
    RESULTS / "quality_results" /
    "quality_results.csv"
)

# ==========================================
# VALIDATE EXPERIMENTS
# ==========================================

for table in [network, frames, freeze, quality]:

    if sorted(table["Cameras"].tolist()) != CAMERA_COUNTS:

        raise ValueError(
            "Expected all six camera configurations"
        )

required = [
    "Average_Queue_Length",
    "Maximum_Queue_Length",
    "Average_Queueing_Delay_ms",
    "Buffer_Overflow_Drops"
]

for column in required:

    if not np.isfinite(network[column]).all():

        raise ValueError(
            f"Missing queue statistics: {column}"
        )

# ==========================================
# CALCULATE PACKET PERFORMANCE
# FROM ADVANCED VIDEO LOGS
# ==========================================

packet_rows = []

for n in CAMERA_COUNTS:

    print(f"Analyzing {n} cameras...")

    folder = LOGS / f"N={n}" / "rep=0"

    sent_count = 0
    received_count = 0

    delays = []
    jitter_values = []

    for camera_id in range(n):

        sent = pd.read_csv(
            folder / f"camera_{camera_id}_sent.csv"
        )

        received = pd.read_csv(
            folder / f"server_{camera_id}_received.csv"
        )

        received = (
            received
            .sort_values("receive_time")
            .drop_duplicates(
                ["camera_id", "sequence_number"]
            )
        )

        sent_count += len(sent)

        received_count += len(received)

        if not received["sequence_number"].isin(
            sent["sequence_number"]
        ).all():

            raise ValueError(
                "Unmatched received packets"
            )

        received = received.sort_values(
            "sequence_number"
        )

        delay = (
            received["receive_time"] -
            received["send_time"]
        ).to_numpy() * 1000

        delays.extend(delay)

        # Absolute delay variation
        # between successive received packets

        if len(delay) > 1:

            jitter_values.extend(
                np.abs(np.diff(delay))
            )

    if sent_count == 0:

        raise ValueError("No transmitted packets")

    lost = sent_count - received_count

    packet_rows.append({

        "Cameras": n,

        "Packets_Sent": sent_count,

        "Packets_Received": received_count,

        "Packets_Lost": lost,

        "Packet_Loss_Percent":
            100 * lost / sent_count,

        "PDR_Percent":
            100 * received_count / sent_count,

        "End_to_End_Delay_ms":
            np.mean(delays) if delays else np.nan,

        "Jitter_ms":
            np.mean(jitter_values)
            if jitter_values else np.nan

    })

packet_results = pd.DataFrame(packet_rows)

# ==========================================
# MERGE ALL PERFORMANCE METRICS
# ==========================================

df = network.merge(
    packet_results,
    on="Cameras",
    validate="one_to_one"
)

df = df.merge(

    frames[[
        "Cameras",
        "Frame_Loss_Percent",
        "Frame_Delivery_Ratio",
        "Unplayable_Percent"
    ]],

    on="Cameras",
    validate="one_to_one"
)

df = df.merge(

    freeze[[
        "Cameras",
        "Average_Freeze_Duration_s",
        "Average_Blackout_s",
        "Average_Interruption_s",
        "Interruption_Percent",
        "Longest_Freeze_s",
        "Fully_Unavailable_Cameras"
    ]],

    on="Cameras",
    validate="one_to_one"
)

df = df.merge(

    quality[[
        "Cameras",
        "PSNR_dB",
        "Mean_SSIM",
        "Mean_MSE",
        "Perfect_Frame_Percent"
    ]],

    on="Cameras",
    validate="one_to_one"
)

df = df.sort_values("Cameras")

df.to_csv(
    FINAL_DIR / "CCTV_Final_Results.csv",
    index=False
)

x = df["Cameras"]

# ==========================================
# TASK 18: QUEUEING DELAY GRAPH
# ==========================================

fig, ax = plt.subplots(figsize=(10, 6))

ax.plot(

    x,
    df["Average_Queueing_Delay_ms"],

    "-o",
    color="darkorange",
    linewidth=2.5,
    markersize=8
)

for n, value in zip(
    x, df["Average_Queueing_Delay_ms"]
):

    ax.annotate(
        f"{value:.3f}",
        (n, value),
        xytext=(0, 8),
        textcoords="offset points",
        ha="center"
    )

ax.set_title(
    "Average Switch Queueing Delay",
    fontsize=15,
    fontweight="bold"
)

ax.set_xlabel("Number of CCTV Cameras")
ax.set_ylabel("Queueing Delay (ms)")
ax.set_xticks(CAMERA_COUNTS)
ax.grid(alpha=0.3)
ax.margins(y=0.2)

fig.tight_layout()

fig.savefig(
    GRAPHS / "queueing_delay.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)

# ==========================================
# TASK 19: BUFFER OVERFLOW GRAPH
# ==========================================

fig, ax = plt.subplots(figsize=(10, 6))

bars = ax.bar(

    x,
    df["Buffer_Overflow_Drops"],

    width=3,
    color="indianred",
    edgecolor="black"
)

for bar, value in zip(
    bars, df["Buffer_Overflow_Drops"]
):

    ax.annotate(

        f"{value:,.0f}",

        (
            bar.get_x() + bar.get_width() / 2,
            value
        ),

        xytext=(0, 5),
        textcoords="offset points",
        ha="center"
    )

ax.set_title(
    "Switch Buffer Overflow and Packet Drops",
    fontsize=15,
    fontweight="bold"
)

ax.set_xlabel("Number of CCTV Cameras")
ax.set_ylabel("Packets Dropped Due to Overflow")
ax.set_xticks(CAMERA_COUNTS)
ax.grid(axis="y", alpha=0.3)
ax.margins(y=0.2)

fig.tight_layout()

fig.savefig(
    GRAPHS / "buffer_overflow.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)

# ==========================================
# TASK 20: FINAL PERFORMANCE DASHBOARD
# ==========================================

fig, axes = plt.subplots(
    4, 3,
    figsize=(19, 19)
)

fig.suptitle(

    "CCTV SURVEILLANCE NETWORK\n"
    "Complete Network and Video Quality Analysis",

    fontsize=23,
    fontweight="bold"
)

# ==========================================
# COMMON GRAPH FUNCTION
# ==========================================

def draw_graph(
    ax, column, title, ylabel,
    color="steelblue", kind="line"
):

    values = df[column]

    if kind == "bar":

        ax.bar(
            x, values,
            width=3,
            color=color
        )

    else:

        ax.plot(
            x, values,
            "-o",
            color=color,
            linewidth=2,
            markersize=6
        )

    ax.set_title(
        title,
        fontsize=12,
        fontweight="bold"
    )

    ax.set_xlabel("Number of Cameras")
    ax.set_ylabel(ylabel)
    ax.set_xticks(CAMERA_COUNTS)
    ax.grid(alpha=0.25)

# ==========================================
# ROW 1: NETWORK PERFORMANCE
# ==========================================

draw_graph(

    axes[0, 0],
    "Throughput_Mbps",
    "Received Throughput",
    "Mbps"
)

draw_graph(

    axes[0, 1],
    "Packet_Loss_Percent",
    "Packet Loss",
    "Loss (%)",
    "indianred",
    "bar"
)

draw_graph(

    axes[0, 2],
    "End_to_End_Delay_ms",
    "End-to-End Delay",
    "Delay (ms)"
)

# ==========================================
# ROW 2: NETWORK CONGESTION
# ==========================================

draw_graph(

    axes[1, 0],
    "Jitter_ms",
    "Network Delay Variation",
    "Jitter (ms)",
    "purple"
)

draw_graph(

    axes[1, 1],
    "Payload_Utilization_Percent",
    "Payload Bandwidth Utilization",
    "Utilization (%)",
    "seagreen"
)

axes[1, 1].axhline(
    100,
    linestyle="--",
    color="red",
    alpha=0.6
)

draw_graph(

    axes[1, 2],
    "Average_Queue_Length",
    "Average Queue Length",
    "Packets",
    "darkorange",
    "bar"
)

# ==========================================
# ROW 3: QUEUE AND FRAME LOSS
# ==========================================

draw_graph(

    axes[2, 0],
    "Average_Queueing_Delay_ms",
    "Queueing Delay",
    "Delay (ms)",
    "darkorange"
)

draw_graph(

    axes[2, 1],
    "Buffer_Overflow_Drops",
    "Buffer Overflow",
    "Dropped Packets",
    "firebrick",
    "bar"
)

draw_graph(

    axes[2, 2],
    "Frame_Loss_Percent",
    "Video Frame Loss",
    "Frame Loss (%)",
    "indianred",
    "bar"
)

# ==========================================
# ROW 4: VIDEO PLAYBACK QUALITY
# ==========================================

draw_graph(

    axes[3, 0],
    "Interruption_Percent",
    "Playback Interruption",
    "Interruption (%)",
    "darkred"
)

# PSNR: preserve infinite values

ax = axes[3, 1]

finite = df[
    np.isfinite(df["PSNR_dB"])
]

perfect = df[
    np.isposinf(df["PSNR_dB"])
]

if not finite.empty:

    ax.plot(
        finite["Cameras"],
        finite["PSNR_dB"],
        "-o",
        color="royalblue",
        linewidth=2
    )

    ax.set_ylim(
        0,
        max(10, finite["PSNR_dB"].max() * 1.4)
    )

else:

    ax.set_ylim(0, 60)

for row in perfect.itertuples():

    ax.text(
        row.Cameras,
        0.94,
        "∞",
        transform=ax.get_xaxis_transform(),
        ha="center",
        va="top",
        fontsize=16,
        color="seagreen"
    )

ax.set_title(
    "Video Quality - PSNR",
    fontweight="bold"
)

ax.set_xlabel("Number of Cameras")
ax.set_ylabel("PSNR (dB)")
ax.set_xticks(CAMERA_COUNTS)
ax.grid(alpha=0.25)

draw_graph(

    axes[3, 2],
    "Mean_SSIM",
    "Video Quality - SSIM",
    "SSIM",
    "seagreen"
)

axes[3, 2].set_ylim(
    min(0, df["Mean_SSIM"].min() - 0.05),
    1.1
)

# ==========================================
# EXPORT FINAL DASHBOARD
# ==========================================

fig.tight_layout(
    rect=[0, 0, 1, 0.94],
    pad=3
)

fig.savefig(

    GRAPHS / "CCTV_Complete_Dashboard.png",

    dpi=300,
    bbox_inches="tight"
)

fig.savefig(

    GRAPHS / "CCTV_Complete_Dashboard.svg",

    bbox_inches="tight"
)

plt.close(fig)

# ==========================================
# PRINT FINAL RESULTS
# ==========================================

print("\nFINAL CCTV PERFORMANCE RESULTS\n")

print(
    df.round(4).to_string(index=False)
)

print("\n===================================")
print("FINAL CCTV ANALYSIS COMPLETED")
print("===================================")

print("Final results:", FINAL_DIR)
print("Graphs:", GRAPHS)
