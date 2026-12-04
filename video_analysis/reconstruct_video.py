
from pathlib import Path
import cv2
import numpy as np
import pandas as pd

# ==========================================
# PROJECT DIRECTORIES
# ==========================================

ROOT = Path(__file__).resolve().parent.parent

VIDEO_DIR = ROOT / "video_analysis"

ORIGINAL_DIR = VIDEO_DIR / "original_frames"

RECEIVED_DIR = VIDEO_DIR / "received_frames"

FRAME_RESULTS = (
    ROOT / "results" / "frame_loss_results"
)

RECEIVED_DIR.mkdir(
    parents=True, exist_ok=True
)

# ==========================================
# VIDEO SETTINGS
# ==========================================

WIDTH = 320
HEIGHT = 180

FRAME_INTERVAL = 0.048
FPS = 1 / FRAME_INTERVAL

CAMERA_COUNTS = [5, 10, 15, 20, 25, 30]

BLACK_FRAME = np.zeros(
    (HEIGHT, WIDTH, 3),
    dtype=np.uint8
)

playback_rows = []
summary_rows = []

# ==========================================
# LOAD FRAME STATUS
# ==========================================

for n in CAMERA_COUNTS:

    print(f"\nProcessing {n} cameras...")

    status_file = (
        FRAME_RESULTS /
        f"frame_status_N{n}.csv"
    )

    if not status_file.exists():
        raise FileNotFoundError(status_file)

    data = pd.read_csv(status_file)

    data["playable"] = (
        data["playable"]
        .astype(str)
        .str.strip()
        .str.lower()
        .map({"true": True, "false": False,
              "1": True, "0": False})
    )

    if data["playable"].isna().any():
        raise ValueError(
            "Invalid playable frame status"
        )

    if sorted(data["camera_id"].unique()) != list(range(n)):
        raise ValueError(
            f"Missing camera records for N={n}"
        )

    # Select the worst-performing camera
    # for the visual preview

    availability = (
        data.groupby("camera_id")["playable"]
        .mean()
        .sort_index()
    )

    preview_camera = int(
        availability.idxmin()
    )

    print(
        "Preview camera:",
        preview_camera
    )

    scenario_dir = (
        RECEIVED_DIR / f"N={n}"
    )

    scenario_dir.mkdir(
        parents=True, exist_ok=True
    )

    # ======================================
    # CREATE RECEIVED VIDEO
    # ======================================

    video_path = (
        VIDEO_DIR /
        f"received_N{n}.mp4"
    )

    fourcc = cv2.VideoWriter_fourcc(
        *"mp4v"
    )

    writer = cv2.VideoWriter(
        str(video_path),
        fourcc,
        FPS,
        (WIDTH, HEIGHT)
    )

    if not writer.isOpened():
        writer.release()
        raise RuntimeError(
            f"Cannot create {video_path}"
        )

    # ======================================
    # RECONSTRUCT ALL CAMERA STREAMS
    # ======================================

    try:

        for camera_id in range(n):

            frames = data[
                data["camera_id"] == camera_id
            ].sort_values("frame_id")

            frame_ids = (
                frames["frame_id"]
                .astype(int)
                .tolist()
            )

            if frame_ids != list(
                range(len(frame_ids))
            ):
                raise ValueError(
                    "Missing or duplicate frame IDs"
                )

            last_displayed_id = -1

            last_frame = BLACK_FRAME.copy()

            frozen_frames = 0
            startup_missing = 0
            fresh_frames = 0

            for row in frames.itertuples():

                frame_id = int(row.frame_id)

                playable = bool(row.playable)

                # Complete and timely frame

                if playable:

                    last_displayed_id = frame_id

                    fresh_frames += 1

                    state = "NORMAL"

                    if camera_id == preview_camera:

                        image_path = (
                            ORIGINAL_DIR /
                            f"frame_{frame_id:05d}.png"
                        )

                        last_frame = cv2.imread(
                            str(image_path)
                        )

                        if last_frame is None:
                            raise RuntimeError(
                                f"Missing {image_path}"
                            )

                # Lost or late frame

                elif last_displayed_id >= 0:

                    frozen_frames += 1

                    state = "FROZEN"

                # No usable frame received yet

                else:

                    startup_missing += 1

                    state = "BLACK"

                # Save playback records
                # for every camera

                playback_rows.append({

                    "Cameras": n,

                    "Camera_ID": camera_id,

                    "Frame_ID": frame_id,

                    "Playback_Time":
                        frame_id * FRAME_INTERVAL,

                    "Displayed_Frame_ID":
                        last_displayed_id,

                    "Playable": playable,

                    "Playback_State": state
                })

                # Export one preview video
                # and PNG sequence per scenario

                if camera_id == preview_camera:

                    output_path = (
                        scenario_dir /
                        f"frame_{frame_id:05d}.png"
                    )

                    if not cv2.imwrite(
                        str(output_path), last_frame
                    ):
                        raise RuntimeError(
                            f"Cannot save {output_path}"
                        )

                    writer.write(last_frame)

            total = len(frames)

            summary_rows.append({

                "Cameras": n,

                "Camera_ID": camera_id,

                "Preview_Camera":
                    camera_id == preview_camera,

                "Total_Frames": total,

                "Normal_Frames": fresh_frames,

                "Frozen_Frames": frozen_frames,

                "Black_Frames": startup_missing,

                "Freeze_Duration_s":
                    frozen_frames * FRAME_INTERVAL,

                "Startup_Blackout_s":
                    startup_missing * FRAME_INTERVAL,

                "Playback_Duration_s":
                    total * FRAME_INTERVAL
            })

    finally:

        writer.release()

    print("Received video saved:", video_path)

# ==========================================
# EXPORT PLAYBACK RESULTS
# ==========================================

playback = pd.DataFrame(playback_rows)

summary = pd.DataFrame(summary_rows)

playback.to_csv(

    FRAME_RESULTS /
    "playback_manifest.csv",

    index=False
)

summary.to_csv(

    FRAME_RESULTS /
    "playback_summary.csv",

    index=False
)

# ==========================================
# FINAL SUMMARY
# ==========================================

print("\n===================================")
print("VIDEO RECONSTRUCTION COMPLETED")
print("===================================")

print("\nGenerated videos:\n")

for n in CAMERA_COUNTS:

    print(f"received_N{n}.mp4")

print("\nPreview camera results:\n")

print(
    summary[
        summary["Preview_Camera"]
    ].round(4).to_string(index=False)
)

print("\nPlayback records:", FRAME_RESULTS)

print("Received frames:", RECEIVED_DIR)
