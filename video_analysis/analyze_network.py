
from pathlib import Path
import shlex

import pandas as pd
import numpy as np

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ==========================================
# PROJECT DIRECTORIES
# ==========================================

ROOT = Path(__file__).resolve().parent.parent

SIM_RESULTS = (
    ROOT / "simulations" /
    "results" / "video_scalability"
)

LOG_DIR = (
    ROOT / "simulations" /
    "results" / "video_logs"
)

NETWORK_DIR = (
    ROOT / "results" / "network_results"
)

QUEUE_DIR = (
    ROOT / "results" / "queue_results"
)

GRAPH_DIR = ROOT / "graphs"

for folder in [
    NETWORK_DIR, QUEUE_DIR, GRAPH_DIR
]:
    folder.mkdir(parents=True, exist_ok=True)

# ==========================================
# SIMULATION SETTINGS
# ==========================================

CAMERA_COUNTS = [5, 10, 15, 20, 25, 30]

LINK_CAPACITY = 100_000_000

SIM_TIME = 60.0

BUFFER_CAPACITY = 50

summary_rows = []
queue_series = {}

# ==========================================
# READ SCALAR RESULTS
# ==========================================

def read_scalars(path):

    values = {}

    with path.open(
        "r", encoding="utf-8"
    ) as file:

        for line in file:

            if line.startswith("scalar "):

                parts = shlex.split(line)

                if len(parts) >= 4:

                    module = parts[1]
                    name = parts[2]

                    values[(module, name)] = (
                        float(parts[3])
                    )

    return values

# ==========================================
# READ A SPECIFIC OMNET++ VECTOR
# ==========================================

def read_vector(path, target_module, target_name):

    vector_ids = {}

    times = []
    values = []

    if not path.exists():
        return np.array([]), np.array([])

    with path.open(
        "r", encoding="utf-8"
    ) as file:

        for line in file:

            if line.startswith("vector "):

                parts = shlex.split(line)

                if (
                    len(parts) >= 4 and
                    parts[2] == target_module and
                    parts[3] == target_name
                ):

                    columns = (
                        parts[4]
                        if len(parts) >= 5
                        else "TV"
                    )

                    vector_ids[parts[1]] = columns

            elif line and line[0].isdigit():

                parts = line.split()

                vector_id = parts[0]

                if vector_id in vector_ids:

                    columns = vector_ids[vector_id]

                    time_index = columns.index("T") + 1

                    value_index = columns.index("V") + 1

                    times.append(
                        float(parts[time_index])
                    )

                    values.append(
                        float(parts[value_index])
                    )

    t = np.asarray(times, dtype=float)
    v = np.asarray(values, dtype=float)

    order = np.argsort(t, kind="stable")

    return t[order], v[order]

# ==========================================
# TIME-WEIGHTED QUEUE ANALYSIS
# ==========================================

def calculate_queue_average(times, values):

    if len(times) == 0:
        return np.nan, np.nan, None

    if not (
        np.isfinite(times).all() and
        np.isfinite(values).all()
    ):
        raise ValueError("Invalid queue vector")

    if times.min() < 0 or times.max() > SIM_TIME:
        raise ValueError("Unexpected simulation time")

    # Queue length is a sample-and-hold value.
    # Weight each queue length by its duration.

    t = np.concatenate(
        ([0.0], times, [SIM_TIME])
    )

    v = np.concatenate(
        ([0.0], values)
    )

    durations = np.diff(t)

    cumulative_area = np.concatenate(
        ([0.0], np.cumsum(v * durations))
    )

    average = (
        cumulative_area[-1] / SIM_TIME
    )

    maximum = float(values.max())

    # Generate readable 100 ms intervals
    # without losing the time-weighted average.

    edges = np.linspace(
        0, SIM_TIME,
        int(SIM_TIME / 0.1) + 1
    )

    area_at_edges = np.interp(
        edges, t, cumulative_area
    )

    bin_average = (
        np.diff(area_at_edges) /
        np.diff(edges)
    )

    binned = pd.DataFrame({

        "Time_s": edges[:-1],

        "Queue_Length": bin_average

    })

    return average, maximum, binned

# ==========================================
# ANALYZE ALL CAMERA CONFIGURATIONS
# ==========================================


for n in CAMERA_COUNTS:

    print(f"\nAnalyzing {n} cameras...")

    prefix = f"VideoScalabilityTest-N={n}-rep0"

    scalar_file = (
        SIM_RESULTS / f"{prefix}.sca"
    )

    vector_file = (
        SIM_RESULTS / f"{prefix}.vec"
    )

    if not scalar_file.exists():

        raise FileNotFoundError(scalar_file)

    scalars = read_scalars(scalar_file)

    # Server-facing output queue

    queue_module = (
        f"CCTVNetwork.switch.eth[{n}].queue"
    )

    channel_module = (
        f"CCTVNetwork.switch.ethg$o[{n}].channel"
    )

    # ======================================
    # TASK 15: BANDWIDTH UTILIZATION
    # ======================================

    folder = LOG_DIR / f"N={n}" / "rep=0"

    total_sent_bytes = 0
    total_received_bytes = 0

    for camera_id in range(n):

        sent_file = (
            folder /
            f"camera_{camera_id}_sent.csv"
        )

        received_file = (
            folder /
            f"server_{camera_id}_received.csv"
        )

        sent = pd.read_csv(sent_file)

        received = pd.read_csv(received_file)

        received = received.drop_duplicates(
            ["camera_id", "sequence_number"]
        )

        total_sent_bytes += (
            sent["payload_size"].sum()
        )

        total_received_bytes += (
            received["payload_size"].sum()
        )

    offered_mbps = (
        total_sent_bytes * 8 /
        SIM_TIME / 1e6
    )

    throughput_mbps = (
        total_received_bytes * 8 /
        SIM_TIME / 1e6
    )

    payload_utilization = (
        total_received_bytes * 8 /
        SIM_TIME / LINK_CAPACITY * 100
    )

    # Read measured channel busy fraction

    busy_fraction = scalars.get(
        (channel_module, "busy:timeavg"),
        np.nan
    )

    utilization_source = "busy:timeavg"

    if not np.isfinite(busy_fraction):

        busy_fraction = scalars.get(
            (channel_module, "utilization:last"),
            np.nan
        )

        utilization_source = "utilization:last"

    if (
        np.isfinite(busy_fraction) and
        0 <= busy_fraction <= 1
    ):

        link_utilization = busy_fraction * 100

    else:

        link_utilization = np.nan

        utilization_source = "Unavailable"

    # ======================================
    # TASK 16: QUEUE LENGTH VS TIME
    # ======================================

    times, values = read_vector(

        vector_file,

        queue_module,

        "queueLength:vector"

    )

    avg_queue, max_queue, binned = (
        calculate_queue_average(
            times, values
        )
    )

    if binned is not None:

        queue_series[n] = binned

        binned.to_csv(

            QUEUE_DIR /
            f"queue_length_N{n}.csv",

            index=False
        )

    else:

        print(
            "WARNING: Queue vector not found:",
            queue_module
        )

    # ======================================
    # TASK 17: AVERAGE QUEUE LENGTH
    # ======================================

    if not np.isfinite(avg_queue):

        avg_queue = scalars.get(
            (queue_module, "queueLength:timeavg"),
            np.nan
        )

    if not np.isfinite(max_queue):

        max_queue = scalars.get(
            (queue_module, "queueLength:max"),
            np.nan
        )

    # Additional statistics for later analysis

    queue_delay = scalars.get(
        (queue_module, "queueingTime:mean"),
        np.nan
    )

    overflow_drops = scalars.get(
        (
            queue_module,
            "droppedPacketsQueueOverflow:count"
        ),
        np.nan
    )

    summary_rows.append({

        "Cameras": n,

        "Offered_Load_Mbps": offered_mbps,

        "Throughput_Mbps": throughput_mbps,

        "Payload_Utilization_Percent":
            payload_utilization,

        "Link_Utilization_Percent":
            link_utilization,

        "Utilization_Source":
            utilization_source,

        "Average_Queue_Length": avg_queue,

        "Maximum_Queue_Length": max_queue,

        "Average_Queueing_Delay_ms":
            queue_delay * 1000,

        "Buffer_Overflow_Drops":
            overflow_drops

    })

    print(
        "Received payload utilization:",
        round(payload_utilization, 4), "%"
    )

    print(
        "Measured link utilization:",
        round(link_utilization, 4), "%"
    )

    print(
        "Average queue length:",
        round(avg_queue, 4)
    )

    print(
        "Maximum queue length:",
        max_queue
    )

# ==========================================
# EXPORT RESULTS
# ==========================================

summary = pd.DataFrame(summary_rows)

summary.to_csv(

    NETWORK_DIR / "network_results.csv",

    index=False
)

summary[[
    "Cameras",
    "Average_Queue_Length",
    "Maximum_Queue_Length",
    "Average_Queueing_Delay_ms",
    "Buffer_Overflow_Drops"
]].to_csv(

    QUEUE_DIR / "queue_results.csv",

    index=False
)

print("\nFINAL NETWORK RESULTS\n")

print(summary.round(4).to_string(index=False))

# ==========================================
# GRAPH 1: BANDWIDTH UTILIZATION
# ==========================================

fig, ax = plt.subplots(figsize=(10, 6))

ax.plot(

    summary["Cameras"],

    summary["Payload_Utilization_Percent"],

    "-o",

    linewidth=2.5,

    color="royalblue",

    label="Received UDP payload / link capacity"

)

if summary[
    "Link_Utilization_Percent"
].notna().any():

    ax.plot(

        summary["Cameras"],

        summary["Link_Utilization_Percent"],

        "-s",

        color="seagreen",

        linewidth=2,

        label="Recorded channel utilization"

    )

ax.axhline(

    100,

    color="red",

    linestyle="--",

    label="Full link capacity"

)

ax.set_title("CCTV Bandwidth Utilization")
ax.set_xlabel("Number of CCTV Cameras")
ax.set_ylabel("Utilization (%)")
ax.set_xticks(CAMERA_COUNTS)
ax.set_ylim(0, 110)
ax.legend()
ax.grid(alpha=0.3)

fig.tight_layout()

fig.savefig(

    GRAPH_DIR / "bandwidth_utilization.png",

    dpi=300,

    bbox_inches="tight"

)

plt.close(fig)

# ==========================================
# GRAPH 2: QUEUE LENGTH VS TIME
# ==========================================

if queue_series:

    fig, ax = plt.subplots(figsize=(12, 6))

    for n, q in queue_series.items():

        ax.step(

            q["Time_s"],

            q["Queue_Length"],

            where="post",

            label=f"N={n}",

            linewidth=1.5

        )

    ax.axhline(

        BUFFER_CAPACITY,

        color="black",

        linestyle="--",

        label="Configured buffer capacity"

    )

    ax.set_title(
        "Switch Output Queue Length vs Time"
    )

    ax.set_xlabel("Simulation Time (s)")

    ax.set_ylabel(
        "Time-averaged Queue Length (packets)"
    )

    ax.set_xlim(0, SIM_TIME)

    ax.legend()

    ax.grid(alpha=0.3)

    fig.tight_layout()

    fig.savefig(

        GRAPH_DIR / "queue_length.png",

        dpi=300,

        bbox_inches="tight"

    )

    plt.close(fig)

# ==========================================
# GRAPH 3: AVERAGE QUEUE LENGTH
# ==========================================

if summary[
    "Average_Queue_Length"
].notna().any():

    fig, ax = plt.subplots(figsize=(10, 6))

    ax.bar(

        summary["Cameras"],

        summary["Average_Queue_Length"],

        width=3,

        color="darkorange",

        label="Average queue length"

    )

    ax.plot(

        summary["Cameras"],

        summary["Maximum_Queue_Length"],

        "-o",

        color="darkred",

        label="Maximum queue length"

    )

    ax.axhline(

        BUFFER_CAPACITY,

        color="black",

        linestyle="--",

        label="Configured buffer capacity"

    )

    ax.set_title(
        "Average and Maximum Switch Queue Length"
    )

    ax.set_xlabel("Number of CCTV Cameras")
    ax.set_ylabel("Queue Length (packets)")
    ax.set_xticks(CAMERA_COUNTS)
    ax.legend()
    ax.grid(axis="y", alpha=0.3)

    fig.tight_layout()

    fig.savefig(

        GRAPH_DIR / "average_queue_length.png",

        dpi=300,

        bbox_inches="tight"

    )

    plt.close(fig)

# ==========================================
# CHECK MISSING STATISTICS
# ==========================================

missing = summary.loc[
    summary["Average_Queue_Length"].isna(),
    "Cameras"
].tolist()

if missing:

    print(
        "\nWARNING: Queue statistics missing for:",
        missing
    )

missing_vectors = [
    n for n in CAMERA_COUNTS
    if n not in queue_series
]

if missing_vectors:

    print(
        "\nWARNING: Queue vectors missing for:",
        missing_vectors
    )

if summary[
    "Link_Utilization_Percent"
].isna().any():

    print(
        "\nWARNING: Some physical channel "
        "utilization statistics are missing."
    )

    print(
        "UDP payload utilization is still available."
    )

# ==========================================
# FINAL MESSAGE
# ==========================================

print("\n===================================")
print("NETWORK ANALYSIS FINISHED")
print("===================================")

print("Network results:", NETWORK_DIR)

print("Queue results:", QUEUE_DIR)

print("Graphs:", GRAPH_DIR)
