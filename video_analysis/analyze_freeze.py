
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

INPUT_FILE = (
    ROOT / "results" /
    "frame_loss_results" /
    "playback_manifest.csv"
)

OUTPUT_DIR = ROOT / "results" / "freeze_results"
GRAPH_DIR = ROOT / "graphs"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
GRAPH_DIR.mkdir(parents=True, exist_ok=True)

# ==========================================
# CONFIGURATION
# ==========================================

CAMERA_COUNTS = [5, 10, 15, 20, 25, 30]

FRAME_INTERVAL = 0.048
FPS = 1 / FRAME_INTERVAL

if not INPUT_FILE.exists():
    raise FileNotFoundError(INPUT_FILE)

data = pd.read_csv(INPUT_FILE)

camera_rows = []
event_rows = []
summary_rows = []

# ==========================================
# ANALYZE EACH CAMERA
# ==========================================

for n in CAMERA_COUNTS:

    print(f"\nAnalyzing {n} cameras...")

    scenario = data[data["Cameras"] == n]

    if sorted(scenario["Camera_ID"].unique()) != list(range(n)):
        raise ValueError(
            f"Missing camera records for N={n}"
        )

    for camera_id in range(n):

        stream = scenario[
            scenario["Camera_ID"] == camera_id
        ].sort_values("Frame_ID")

        if stream.empty:
            raise ValueError("Empty camera stream")

        frame_ids = stream["Frame_ID"].tolist()

        if frame_ids != list(range(len(stream))):
            raise ValueError("Invalid frame sequence")

        states = stream["Playback_State"].to_numpy()

        if not set(states).issubset(
            {"NORMAL", "FROZEN", "BLACK"}
        ):
            raise ValueError("Invalid playback state")

        total_frames = len(states)

        normal_frames = int(
            np.sum(states == "NORMAL")
        )

        frozen_frames = int(
            np.sum(states == "FROZEN")
        )

        black_frames = int(
            np.sum(states == "BLACK")
        )

        # ==================================
        # DETECT INDIVIDUAL FREEZE EVENTS
        # ==================================

        freeze_lengths = []

        current_length = 0
        start_frame = 0

        for i, state in enumerate(states):

            if state == "FROZEN":

                if current_length == 0:
                    start_frame = i

                current_length += 1

            elif current_length > 0:

                duration = (
                    current_length * FRAME_INTERVAL
                )

                freeze_lengths.append(duration)

                event_rows.append({
                    "Cameras": n,
                    "Camera_ID": camera_id,
                    "Start_Frame": start_frame,
                    "End_Frame": i - 1,
                    "Duration_s": duration
                })

                current_length = 0

        # Record freeze continuing until
        # the end of the video

        if current_length > 0:

            duration = (
                current_length * FRAME_INTERVAL
            )

            freeze_lengths.append(duration)

            event_rows.append({
                "Cameras": n,
                "Camera_ID": camera_id,
                "Start_Frame": start_frame,
                "End_Frame": total_frames - 1,
                "Duration_s": duration
            })

        # ==================================
        # CALCULATE FREEZING METRICS
        # ==================================

        total_duration = (
            total_frames * FRAME_INTERVAL
        )

        freeze_duration = (
            frozen_frames * FRAME_INTERVAL
        )

        blackout_duration = (
            black_frames * FRAME_INTERVAL
        )

        interruption_duration = (
            freeze_duration + blackout_duration
        )

        freeze_events = len(freeze_lengths)

        average_freeze = (
            np.mean(freeze_lengths)
            if freeze_lengths else 0
        )

        longest_freeze = (
            max(freeze_lengths)
            if freeze_lengths else 0
        )

        camera_rows.append({

            "Cameras": n,

            "Camera_ID": camera_id,

            "Total_Frames": total_frames,

            "Normal_Frames": normal_frames,

            "Frozen_Frames": frozen_frames,

            "Black_Frames": black_frames,

            "Playback_Duration_s": total_duration,

            "Freeze_Events": freeze_events,

            "Freeze_Duration_s": freeze_duration,

            "Average_Freeze_s": average_freeze,

            "Longest_Freeze_s": longest_freeze,

            "Startup_Blackout_s": blackout_duration,

            "Interruption_Duration_s":
                interruption_duration,

            "Freeze_Percent":
                100 * frozen_frames / total_frames,

            "Blackout_Percent":
                100 * black_frames / total_frames,

            "Interruption_Percent":
                100 * (frozen_frames + black_frames)
                / total_frames
        })

# ==========================================
# CREATE FINAL RESULTS TABLE
# ==========================================

per_camera = pd.DataFrame(camera_rows)

events = pd.DataFrame(
    event_rows,
    columns=[
        "Cameras",
        "Camera_ID",
        "Start_Frame",
        "End_Frame",
        "Duration_s"
    ]
)

for n in CAMERA_COUNTS:

    s = per_camera[per_camera["Cameras"] == n]

    e = events[events["Cameras"] == n]

    total_frames = s["Total_Frames"].sum()

    total_frozen = s["Frozen_Frames"].sum()

    total_black = s["Black_Frames"].sum()

    summary_rows.append({

        "Cameras": n,

        "Total_Freeze_Events":
            s["Freeze_Events"].sum(),

        "Average_Freeze_Events":
            s["Freeze_Events"].mean(),

        "Average_Freeze_Duration_s":
            s["Freeze_Duration_s"].mean(),

        "Average_Blackout_s":
            s["Startup_Blackout_s"].mean(),

        "Average_Interruption_s":
            s["Interruption_Duration_s"].mean(),

        "Average_Event_Duration_s":
            e["Duration_s"].mean()
            if not e.empty else 0,

        "Longest_Freeze_s":
            s["Longest_Freeze_s"].max(),

        "Freeze_Percent":
            100 * total_frozen / total_frames,

        "Blackout_Percent":
            100 * total_black / total_frames,

        "Interruption_Percent":
            100 * (total_frozen + total_black)
            / total_frames,

        "Normal_Playback_Percent":
            100 * s["Normal_Frames"].sum()
            / total_frames,

        "Fully_Unavailable_Cameras":
            int((s["Normal_Frames"] == 0).sum())
    })

summary = pd.DataFrame(summary_rows)

# ==========================================
# SAVE CSV RESULTS
# ==========================================

per_camera.to_csv(
    OUTPUT_DIR / "per_camera_freeze.csv",
    index=False
)

events.to_csv(
    OUTPUT_DIR / "freeze_events.csv",
    index=False
)

summary.to_csv(
    OUTPUT_DIR / "freeze_results.csv",
    index=False
)

print("\nFINAL FREEZING RESULTS\n")

print(summary.round(4).to_string(index=False))

# ==========================================
# GRAPH 1: FREEZE AND BLACKOUT DURATION
# ==========================================

fig, ax = plt.subplots(figsize=(10, 6))

x = summary["Cameras"]

ax.bar(
    x,
    summary["Average_Freeze_Duration_s"],
    width=3,
    color="darkorange",
    label="Frozen playback"
)

ax.bar(
    x,
    summary["Average_Blackout_s"],
    bottom=summary["Average_Freeze_Duration_s"],
    width=3,
    color="dimgray",
    label="Startup blackout"
)

ax.set_title("CCTV Playback Interruption Duration")
ax.set_xlabel("Number of CCTV Cameras")
ax.set_ylabel("Average Duration per Camera (s)")
ax.set_xticks(CAMERA_COUNTS)
ax.legend()
ax.grid(axis="y", alpha=0.3)

fig.tight_layout()

fig.savefig(
    GRAPH_DIR / "freeze_duration.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)

# ==========================================
# GRAPH 2: FREEZE EVENTS
# ==========================================

fig, ax = plt.subplots(figsize=(10, 6))

ax.bar(
    x,
    summary["Average_Freeze_Events"],
    width=3,
    color="steelblue"
)

ax.set_title("Video Freeze Events")
ax.set_xlabel("Number of CCTV Cameras")
ax.set_ylabel("Average Freeze Events per Camera")
ax.set_xticks(CAMERA_COUNTS)
ax.grid(axis="y", alpha=0.3)

fig.tight_layout()

fig.savefig(
    GRAPH_DIR / "freeze_events.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)

# ==========================================
# GRAPH 3: PLAYBACK INTERRUPTION PERCENTAGE
# ==========================================

fig, ax = plt.subplots(figsize=(10, 6))

ax.plot(
    x,
    summary["Freeze_Percent"],
    "-o",
    label="Frozen Playback"
)

ax.plot(
    x,
    summary["Blackout_Percent"],
    "--s",
    label="Startup Blackout"
)

ax.plot(
    x,
    summary["Interruption_Percent"],
    "-^",
    color="red",
    linewidth=2.5,
    label="Total Interruption"
)

ax.set_title("Video Playback Interruption")
ax.set_xlabel("Number of CCTV Cameras")
ax.set_ylabel("Playback Interruption (%)")
ax.set_xticks(CAMERA_COUNTS)
ax.set_ylim(0, 105)
ax.legend()
ax.grid(alpha=0.3)

fig.tight_layout()

fig.savefig(
    GRAPH_DIR / "freeze_percentage.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)

# ==========================================
# GRAPH 4: LONGEST FREEZE
# ==========================================

fig, ax = plt.subplots(figsize=(10, 6))

ax.plot(
    x,
    summary["Longest_Freeze_s"],
    "-o",
    color="darkred",
    linewidth=2.5
)

ax.set_title("Longest Video Freeze Event")
ax.set_xlabel("Number of CCTV Cameras")
ax.set_ylabel("Longest Freeze Duration (s)")
ax.set_xticks(CAMERA_COUNTS)
ax.grid(alpha=0.3)

fig.tight_layout()

fig.savefig(
    GRAPH_DIR / "longest_freeze.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)

# ==========================================
# COMPLETION MESSAGE
# ==========================================

print("\n===================================")
print("FREEZE ANALYSIS COMPLETED")
print("===================================")

print("Camera streams:", len(per_camera))
print("CSV results:", OUTPUT_DIR)
print("Graphs:", GRAPH_DIR)
