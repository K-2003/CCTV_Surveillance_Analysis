
from pathlib import Path
from functools import lru_cache

import cv2
import numpy as np
import pandas as pd

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from skimage.metrics import structural_similarity

# ==========================================
# PROJECT DIRECTORIES
# ==========================================

ROOT = Path(__file__).resolve().parent.parent

ORIGINAL_DIR = (
    ROOT / "video_analysis" /
    "original_frames"
)

INPUT_FILE = (
    ROOT / "results" /
    "frame_loss_results" /
    "playback_manifest.csv"
)

OUTPUT_DIR = (
    ROOT / "results" / "quality_results"
)

GRAPH_DIR = ROOT / "graphs"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
GRAPH_DIR.mkdir(parents=True, exist_ok=True)

# ==========================================
# VIDEO CONFIGURATION
# ==========================================

CAMERA_COUNTS = [5, 10, 15, 20, 25, 30]

WIDTH = 320
HEIGHT = 180

BLACK_FRAME = np.zeros(
    (HEIGHT, WIDTH, 3),
    dtype=np.uint8
)

# ==========================================
# LOAD PLAYBACK MANIFEST
# ==========================================

if not INPUT_FILE.exists():
    raise FileNotFoundError(INPUT_FILE)

data = pd.read_csv(INPUT_FILE)

if data.empty:
    raise ValueError("Empty playback manifest")

required_columns = [
    "Cameras",
    "Camera_ID",
    "Frame_ID",
    "Displayed_Frame_ID",
    "Playback_State"
]

for column in required_columns:

    if column not in data.columns:

        raise ValueError(
            f"Missing column: {column}"
        )

# ==========================================
# LOAD ORIGINAL FRAME
# ==========================================

@lru_cache(maxsize=256)
def load_frame(frame_id):

    if frame_id == -1:

        return BLACK_FRAME

    path = (
        ORIGINAL_DIR /
        f"frame_{frame_id:05d}.png"
    )

    image = cv2.imread(str(path))

    if image is None:

        raise RuntimeError(
            f"Cannot load frame: {path}"
        )

    if image.shape != (HEIGHT, WIDTH, 3):

        raise ValueError(
            f"Invalid image size: {path}"
        )

    return image

# ==========================================
# CALCULATE PSNR
# ==========================================

def calculate_psnr(mse):

    if mse == 0:

        return float("inf")

    return 10 * np.log10(
        (255.0 ** 2) / mse
    )

# ==========================================
# CALCULATE FRAME QUALITY
# ==========================================

@lru_cache(maxsize=None)
def calculate_quality(
    original_id,
    displayed_id
):

    original = load_frame(original_id)

    # Identical reconstructed frame

    if original_id == displayed_id:

        return 0.0, 1.0

    received = load_frame(displayed_id)

    # Mean Squared Error

    difference = (
        original.astype(np.float32) -
        received.astype(np.float32)
    )

    mse = float(
        np.mean(difference ** 2)
    )

    # Structural Similarity Index

    ssim_value = structural_similarity(
        original,
        received,
        channel_axis=-1,
        data_range=255
    )

    return mse, float(ssim_value)

# ==========================================
# ANALYZE ALL SIX EXPERIMENTS
# ==========================================

summary_rows = []
camera_rows = []
quality_records = []

for n in CAMERA_COUNTS:

    print(f"\nAnalyzing {n} cameras...")

    scenario = data[
        data["Cameras"] == n
    ].copy()

    if sorted(
        scenario["Camera_ID"].unique()
    ) != list(range(n)):

        raise ValueError(
            f"Missing camera records for N={n}"
        )

    if scenario.duplicated(
        ["Camera_ID", "Frame_ID"]
    ).any():

        raise ValueError(
            f"Duplicate frame records for N={n}"
        )

    # Calculate only unique image pairs.
    # This avoids repeating expensive
    # image comparisons across cameras.

    pairs = scenario[
        ["Frame_ID", "Displayed_Frame_ID"]
    ].drop_duplicates()

    pair_results = []

    for row in pairs.itertuples(index=False):

        original_id = int(row.Frame_ID)

        displayed_id = int(
            row.Displayed_Frame_ID
        )

        if (
            original_id < 0 or
            displayed_id < -1 or
            displayed_id > original_id
        ):

            raise ValueError(
                "Invalid playback frame ID"
            )

        mse, ssim_value = calculate_quality(
            original_id,
            displayed_id
        )

        pair_results.append({

            "Frame_ID": original_id,

            "Displayed_Frame_ID":
                displayed_id,

            "MSE": mse,

            "SSIM": ssim_value
        })

    pair_df = pd.DataFrame(pair_results)

    scenario = scenario.merge(

        pair_df,

        on=[
            "Frame_ID",
            "Displayed_Frame_ID"
        ],

        how="left",

        validate="many_to_one"
    )

    scenario["PSNR_dB"] = (
        scenario["MSE"].map(calculate_psnr)
    )

    # ======================================
    # PER-CAMERA QUALITY RESULTS
    # ======================================

    for camera_id in range(n):

        stream = scenario[
            scenario["Camera_ID"] == camera_id
        ]

        mean_mse = float(
            stream["MSE"].mean()
        )

        mean_ssim = float(
            stream["SSIM"].mean()
        )

        pooled_psnr = calculate_psnr(
            mean_mse
        )

        perfect_frames = int(
            stream["MSE"].eq(0).sum()
        )

        camera_rows.append({

            "Cameras": n,

            "Camera_ID": camera_id,

            "Total_Frames": len(stream),

            "Mean_MSE": mean_mse,

            "PSNR_dB": pooled_psnr,

            "Mean_SSIM": mean_ssim,

            "Perfect_Frame_Percent":
                100 * perfect_frames /
                len(stream)
        })

    # ======================================
    # OVERALL SCENARIO QUALITY
    # ======================================

    mean_mse = float(
        scenario["MSE"].mean()
    )

    mean_ssim = float(
        scenario["SSIM"].mean()
    )

    pooled_psnr = calculate_psnr(
        mean_mse
    )

    perfect_frames = int(
        scenario["MSE"].eq(0).sum()
    )

    summary_rows.append({

        "Cameras": n,

        "Total_Frames": len(scenario),

        "Mean_MSE": mean_mse,

        "PSNR_dB": pooled_psnr,

        "Mean_SSIM": mean_ssim,

        "Perfect_Frame_Percent":
            100 * perfect_frames /
            len(scenario)
    })

    quality_records.append(scenario)

    print(
        "Frames analyzed:",
        len(scenario)
    )

    print(
        "PSNR:",
        round(pooled_psnr, 4),
        "dB"
    )

    print(
        "SSIM:",
        round(mean_ssim, 6)
    )

# ==========================================
# CREATE FINAL RESULTS TABLE
# ==========================================

summary = pd.DataFrame(summary_rows)

per_camera = pd.DataFrame(camera_rows)

all_quality = pd.concat(
    quality_records,
    ignore_index=True
)

# ==========================================
# EXPORT CSV FILES
# ==========================================

summary.to_csv(
    OUTPUT_DIR / "quality_results.csv",
    index=False
)

per_camera.to_csv(
    OUTPUT_DIR / "per_camera_quality.csv",
    index=False
)

all_quality.to_csv(
    OUTPUT_DIR / "per_frame_quality.csv",
    index=False
)

print("\nFINAL VIDEO QUALITY RESULTS\n")

print(
    summary.round(6).to_string(index=False)
)

# ==========================================
# GRAPH 1: PSNR
# ==========================================

fig, ax = plt.subplots(figsize=(10, 6))

finite = summary[
    np.isfinite(summary["PSNR_dB"])
]

perfect = summary[
    np.isinf(summary["PSNR_dB"])
]

if not finite.empty:

    ax.plot(

        finite["Cameras"],

        finite["PSNR_dB"],

        "-o",

        color="royalblue",

        linewidth=2.5,

        markersize=7,

        label="Measured PSNR"
    )

    for row in finite.itertuples():

        ax.annotate(
            f"{row.PSNR_dB:.2f}",
            (row.Cameras, row.PSNR_dB),
            xytext=(0, 8),
            textcoords="offset points",
            ha="center"
        )

    ymax = max(
        10,
        finite["PSNR_dB"].max() * 1.25
    )

else:

    ymax = 60

ax.set_ylim(0, ymax)

# Infinite PSNR is annotated rather
# than replaced with a fake dB value.

for row in perfect.itertuples():

    ax.text(
        row.Cameras,
        0.94,
        "∞\nPerfect",
        transform=ax.get_xaxis_transform(),
        ha="center",
        va="top",
        color="seagreen",
        fontweight="bold"
    )

ax.set_title(
    "CCTV Video Quality - PSNR",
    fontsize=15,
    fontweight="bold"
)

ax.set_xlabel("Number of CCTV Cameras")

ax.set_ylabel("Pooled PSNR (dB)")

ax.set_xticks(CAMERA_COUNTS)

ax.grid(alpha=0.3)

fig.tight_layout()

fig.savefig(
    GRAPH_DIR / "psnr.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)

# ==========================================
# GRAPH 2: SSIM
# ==========================================

fig, ax = plt.subplots(figsize=(10, 6))

ax.plot(

    summary["Cameras"],

    summary["Mean_SSIM"],

    "-o",

    color="seagreen",

    linewidth=2.5,

    markersize=8
)

for row in summary.itertuples():

    ax.annotate(

        f"{row.Mean_SSIM:.4f}",

        (row.Cameras, row.Mean_SSIM),

        xytext=(0, 8),

        textcoords="offset points",

        ha="center"
    )

ax.set_title(
    "CCTV Video Quality - SSIM",
    fontsize=15,
    fontweight="bold"
)

ax.set_xlabel("Number of CCTV Cameras")

ax.set_ylabel("Mean SSIM")

ax.set_xticks(CAMERA_COUNTS)

ax.set_ylim(
    min(0, summary["Mean_SSIM"].min() - 0.05),
    1.10
)

ax.grid(alpha=0.3)

fig.tight_layout()

fig.savefig(
    GRAPH_DIR / "ssim.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)

# ==========================================
# GRAPH 3: MEAN SQUARED ERROR
# ==========================================

fig, ax = plt.subplots(figsize=(10, 6))

ax.bar(

    summary["Cameras"],

    summary["Mean_MSE"],

    width=3,

    color="indianred"
)

ax.set_title(
    "Video Reconstruction Error",
    fontsize=15,
    fontweight="bold"
)

ax.set_xlabel("Number of CCTV Cameras")

ax.set_ylabel("Mean Squared Error (MSE)")

ax.set_xticks(CAMERA_COUNTS)

ax.grid(axis="y", alpha=0.3)

fig.tight_layout()

fig.savefig(
    GRAPH_DIR / "mse.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)

# ==========================================
# GRAPH 4: PERFECT FRAME PERCENTAGE
# ==========================================

fig, ax = plt.subplots(figsize=(10, 6))

ax.bar(

    summary["Cameras"],

    summary["Perfect_Frame_Percent"],

    width=3,

    color="steelblue"
)

ax.set_title(
    "Perfectly Reconstructed Video Frames",
    fontsize=15,
    fontweight="bold"
)

ax.set_xlabel("Number of CCTV Cameras")

ax.set_ylabel("Perfect Frames (%)")

ax.set_xticks(CAMERA_COUNTS)

ax.set_ylim(0, 110)

ax.grid(axis="y", alpha=0.3)

fig.tight_layout()

fig.savefig(
    GRAPH_DIR / "perfect_frames.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)

# ==========================================
# FINAL MESSAGE
# ==========================================

print("\n===================================")
print("VIDEO QUALITY ANALYSIS COMPLETED")
print("===================================")

print("Camera streams:", len(per_camera))

print("Total frames:", len(all_quality))

print("Results:", OUTPUT_DIR)

print("Graphs:", GRAPH_DIR)
