
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# ==========================================
# PROJECT DIRECTORIES
# ==========================================

ROOT = Path(__file__).resolve().parent.parent

LOG_DIR = (
    ROOT / "simulations" /
    "results" / "video_logs"
)

OUTPUT_DIR = (
    ROOT / "results" / "frame_loss_results"
)

GRAPH_DIR = ROOT / "graphs"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
GRAPH_DIR.mkdir(parents=True, exist_ok=True)

# ==========================================
# SIMULATION SETTINGS
# ==========================================

CAMERA_COUNTS = [5, 10, 15, 20, 25, 30]

FRAGMENTS_PER_FRAME = 20

FRAME_INTERVAL = 0.048

PLAYBACK_DEADLINE = 0.100

KEYS = [
    "camera_id",
    "frame_id",
    "fragment_index"
]

summary_rows = []
camera_rows = []
all_frames = []

# ==========================================
# ANALYZE ALL SIX EXPERIMENTS
# ==========================================

for n in CAMERA_COUNTS:

    print(f"\nAnalyzing {n} cameras...")

    folder = LOG_DIR / f"N={n}" / "rep=0"

    scenario_frames = []
    excluded_frames = 0

    for camera_id in range(n):

        sent_file = (
            folder /
            f"camera_{camera_id}_sent.csv"
        )

        received_file = (
            folder /
            f"server_{camera_id}_received.csv"
        )

        if not sent_file.exists():
            raise FileNotFoundError(sent_file)

        if not received_file.exists():
            raise FileNotFoundError(received_file)

        sent = pd.read_csv(sent_file)

        received = pd.read_csv(received_file)

        if sent.empty:
            raise ValueError(
                f"Empty sender log: {sent_file}"
            )

        if not sent["camera_id"].eq(camera_id).all():
            raise ValueError(
                f"Unexpected camera ID: {sent_file}"
            )

        if not received["camera_id"].eq(camera_id).all():
            raise ValueError(
                f"Unexpected camera ID: {received_file}"
            )

        if sent.duplicated(KEYS).any():
            raise ValueError(
                f"Duplicate sent fragments: {sent_file}"
            )

        if not sent["fragment_count"].eq(
            FRAGMENTS_PER_FRAME
        ).all():
            raise ValueError("Unexpected frame size")

        if not sent["fragment_index"].between(
            0, FRAGMENTS_PER_FRAME - 1
        ).all():
            raise ValueError("Invalid fragment index")

        # Keep the earliest received copy
        # of each fragment

        received = (
            received
            .sort_values("receive_time")
            .drop_duplicates(KEYS)
        )

        # Compare sent and received fragments

        merged = sent.merge(
            received[
                KEYS + ["receive_time"]
            ],
            on=KEYS,
            how="left",
            validate="one_to_one"
        )

        merged["received_ok"] = (
            merged["receive_time"].notna()
        )

        # Check playback deadline

        merged["on_time"] = (
            merged["received_ok"] &
            (
                merged["receive_time"] <=
                merged["capture_time"] +
                PLAYBACK_DEADLINE
            )
        )

        # ==================================
        # GROUP FRAGMENTS INTO VIDEO FRAMES
        # ==================================

        frames = merged.groupby(
            ["camera_id", "frame_id"],
            as_index=False
        ).agg(

            capture_time=(
                "capture_time", "min"
            ),

            expected_fragments=(
                "fragment_count", "max"
            ),

            sent_fragments=(
                "fragment_index", "count"
            ),

            received_fragments=(
                "received_ok", "sum"
            ),

            on_time_fragments=(
                "on_time", "sum"
            ),

            completion_time=(
                "receive_time", "max"
            )
        )

        # Exclude frames that were not fully
        # transmitted before simulation stop

        fully_sent = (
            frames["sent_fragments"] ==
            frames["expected_fragments"]
        )

        excluded_frames += int(
            (~fully_sent).sum()
        )

        frames = frames[
            fully_sent
        ].copy()

        # ==================================
        # CLASSIFY FRAME STATUS
        # ==================================

        frames["complete"] = (
            frames["received_fragments"] ==
            frames["expected_fragments"]
        )

        frames["playable"] = (
            frames["on_time_fragments"] ==
            frames["expected_fragments"]
        )

        frames["missing_fragments"] = (
            frames["expected_fragments"] -
            frames["received_fragments"]
        )

        frames["status"] = np.select(

            [
                frames["complete"],
                frames["received_fragments"].eq(0)
            ],

            [
                "COMPLETE",
                "COMPLETELY_LOST"
            ],

            default="INCOMPLETE"
        )

        # Completion time is valid only
        # when all fragments were received

        frames.loc[
            ~frames["complete"],
            "completion_time"
        ] = np.nan

        frames["frame_delay_ms"] = (
            frames["completion_time"] -
            frames["capture_time"]
        ) * 1000

        frames["num_cameras"] = n

        # ==================================
        # PER-CAMERA RESULTS
        # ==================================

        total = len(frames)

        if total == 0:
            raise ValueError(
                "No fully transmitted frames"
            )

        complete = int(
            frames["complete"].sum()
        )

        lost = total - complete

        playable = int(
            frames["playable"].sum()
        )

        camera_rows.append({

            "Cameras": n,

            "Camera_ID": camera_id,

            "Total_Frames": total,

            "Complete_Frames": complete,

            "Lost_Frames": lost,

            "Frame_Loss_Percent":
                100 * lost / total,

            "Playable_Frames": playable,

            "Unplayable_Percent":
                100 * (total - playable) / total
        })

        scenario_frames.append(frames)

    # ======================================
    # COMBINE ALL CAMERAS IN THIS EXPERIMENT
    # ======================================

    scenario = pd.concat(
        scenario_frames,
        ignore_index=True
    )

    total_frames = len(scenario)

    complete_frames = int(
        scenario["complete"].sum()
    )

    incomplete_frames = int(
        scenario["status"].eq(
            "INCOMPLETE"
        ).sum()
    )

    completely_lost = int(
        scenario["status"].eq(
            "COMPLETELY_LOST"
        ).sum()
    )

    lost_frames = (
        incomplete_frames + completely_lost
    )

    playable_frames = int(
        scenario["playable"].sum()
    )

    frame_loss = (
        100 * lost_frames / total_frames
    )

    delivery_ratio = (
        100 * complete_frames / total_frames
    )

    summary_rows.append({

        "Cameras": n,

        "Total_Frames": total_frames,

        "Complete_Frames": complete_frames,

        "Incomplete_Frames": incomplete_frames,

        "Completely_Lost_Frames": completely_lost,

        "Lost_Frames": lost_frames,

        "Frame_Loss_Percent": frame_loss,

        "Frame_Delivery_Ratio": delivery_ratio,

        "Playable_Frames": playable_frames,

        "Unplayable_Percent":
            100 * (total_frames - playable_frames)
            / total_frames,

        "Average_Frame_Delay_ms":
            scenario["frame_delay_ms"].mean(),

        "Excluded_Partial_Frames": excluded_frames
    })

    # Save detailed frame records

    scenario.to_csv(
        OUTPUT_DIR /
        f"frame_status_N{n}.csv",
        index=False
    )

    all_frames.append(scenario)

    print("Total frames:", total_frames)

    print("Complete frames:", complete_frames)

    print("Lost frames:", lost_frames)

    print(
        "Frame loss:",
        f"{frame_loss:.4f}%"
    )

# ==========================================
# EXPORT FINAL CSV FILES
# ==========================================

summary = pd.DataFrame(summary_rows)

per_camera = pd.DataFrame(camera_rows)

combined = pd.concat(
    all_frames,
    ignore_index=True
)

summary.to_csv(
    OUTPUT_DIR / "frame_loss_results.csv",
    index=False
)

per_camera.to_csv(
    OUTPUT_DIR / "per_camera_frame_loss.csv",
    index=False
)

combined.to_csv(
    OUTPUT_DIR / "all_frame_status.csv",
    index=False
)

print("\nFINAL FRAME LOSS RESULTS\n")

print(
    summary.round(4).to_string(index=False)
)

# ==========================================
# GRAPH 1: FRAME LOSS
# ==========================================

fig, ax = plt.subplots(figsize=(10, 6))

bars = ax.bar(
    summary["Cameras"],
    summary["Frame_Loss_Percent"],
    width=3,
    color="indianred",
    edgecolor="black"
)

for bar, value in zip(
    bars,
    summary["Frame_Loss_Percent"]
):

    ax.text(
        bar.get_x() + bar.get_width() / 2,
        value + 1,
        f"{value:.2f}%",
        ha="center"
    )

ax.set_title(
    "CCTV Frame Loss vs Number of Cameras",
    fontsize=14,
    fontweight="bold"
)

ax.set_xlabel("Number of CCTV Cameras")
ax.set_ylabel("Frame Loss (%)")

ax.set_xticks(CAMERA_COUNTS)
ax.set_ylim(0, 110)

ax.grid(axis="y", alpha=0.3)

fig.tight_layout()

fig.savefig(
    GRAPH_DIR / "frame_loss.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)

# ==========================================
# GRAPH 2: FRAME DELIVERY RATIO
# ==========================================

fig, ax = plt.subplots(figsize=(10, 6))

ax.plot(
    summary["Cameras"],
    summary["Frame_Delivery_Ratio"],
    marker="o",
    linewidth=2.5,
    color="seagreen"
)

ax.set_title(
    "CCTV Frame Delivery Ratio",
    fontsize=14,
    fontweight="bold"
)

ax.set_xlabel("Number of CCTV Cameras")
ax.set_ylabel("Frame Delivery Ratio (%)")

ax.set_xticks(CAMERA_COUNTS)
ax.set_ylim(0, 105)

ax.grid(alpha=0.3)

fig.tight_layout()

fig.savefig(
    GRAPH_DIR / "frame_delivery_ratio.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)

# ==========================================
# GRAPH 3: PLAYBACK DEADLINE FAILURES
# ==========================================

fig, ax = plt.subplots(figsize=(10, 6))

ax.plot(
    summary["Cameras"],
    summary["Frame_Loss_Percent"],
    "-o",
    label="Network Frame Loss"
)

ax.plot(
    summary["Cameras"],
    summary["Unplayable_Percent"],
    "--s",
    label="Unplayable Frames (100 ms deadline)"
)

ax.set_title(
    "Video Playback Availability",
    fontsize=14,
    fontweight="bold"
)

ax.set_xlabel("Number of CCTV Cameras")
ax.set_ylabel("Unavailable Frames (%)")

ax.set_xticks(CAMERA_COUNTS)
ax.set_ylim(0, 105)

ax.legend()
ax.grid(alpha=0.3)

fig.tight_layout()

fig.savefig(
    GRAPH_DIR / "playback_availability.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)

# ==========================================
# COMPLETION MESSAGE
# ==========================================

print("\n===================================")
print("FRAME LOSS ANALYSIS COMPLETED")
print("===================================")

print("CSV results:", OUTPUT_DIR)
print("Graphs:", GRAPH_DIR)
