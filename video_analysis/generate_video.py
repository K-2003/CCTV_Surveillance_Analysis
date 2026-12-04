
from pathlib import Path
import cv2
import numpy as np
import pandas as pd

# ==========================================
# PROJECT DIRECTORIES
# ==========================================

ROOT = Path(__file__).resolve().parent.parent

VIDEO_DIR = ROOT / "video_analysis"

FRAME_DIR = VIDEO_DIR / "original_frames"

LOG_DIR = ROOT / "simulations" / "results" / "video_logs"

FRAME_DIR.mkdir(parents=True, exist_ok=True)

# ==========================================
# VIDEO CONFIGURATION
# ==========================================

WIDTH = 320
HEIGHT = 180

PACKET_INTERVAL = 0.0024
FRAGMENTS_PER_FRAME = 20

FRAME_INTERVAL = (
    PACKET_INTERVAL * FRAGMENTS_PER_FRAME
)

FPS = 1 / FRAME_INTERVAL

CAMERA_COUNTS = [5, 10, 15, 20, 25, 30]

# ==========================================
# DETERMINE NUMBER OF FRAMES
# FROM ACTUAL SIMULATION LOGS
# ==========================================

max_frame_id = -1

for n in CAMERA_COUNTS:

    folder = LOG_DIR / f"N={n}" / "rep=0"

    files = sorted(folder.glob("camera_*_sent.csv"))

    if len(files) != n:
        raise RuntimeError(
            f"Expected {n} camera logs in {folder}, "
            f"but found {len(files)}"
        )

    for file in files:

        data = pd.read_csv(
            file,
            usecols=["frame_id"]
        )

        if data.empty:
            raise RuntimeError(
                f"Empty transmission log: {file}"
            )

        max_frame_id = max(
            max_frame_id,
            int(data["frame_id"].max())
        )

TOTAL_FRAMES = max_frame_id + 1

# ==========================================
# CREATE BACKGROUND
# ==========================================

def create_background():

    img = np.zeros(
        (HEIGHT, WIDTH, 3),
        dtype=np.uint8
    )

    # Sky
    img[:65, :] = (210, 190, 150)

    # Grass
    img[65:, :] = (65, 125, 60)

    # Buildings
    cv2.rectangle(
        img, (15, 22), (85, 95),
        (145, 145, 150), -1
    )

    cv2.rectangle(
        img, (105, 10), (185, 95),
        (180, 175, 165), -1
    )

    cv2.rectangle(
        img, (220, 30), (305, 95),
        (140, 155, 180), -1
    )

    # Building windows
    for x in range(23, 80, 20):
        for y in range(30, 85, 22):

            cv2.rectangle(
                img,
                (x, y),
                (x + 10, y + 14),
                (65, 65, 60),
                -1
            )

    for x in range(115, 180, 20):
        for y in range(20, 85, 22):

            cv2.rectangle(
                img,
                (x, y),
                (x + 10, y + 14),
                (75, 80, 85),
                -1
            )

    # Pavement
    cv2.rectangle(
        img, (0, 95), (WIDTH, 110),
        (170, 170, 170), -1
    )

    # Road
    cv2.rectangle(
        img, (0, 111), (WIDTH, 163),
        (55, 55, 55), -1
    )

    # Road markings
    for x in range(0, WIDTH, 45):

        cv2.line(
            img,
            (x, 137),
            (x + 25, 137),
            (220, 220, 220),
            2
        )

    # Trees
    for x in [95, 205, 310]:

        cv2.rectangle(
            img,
            (x - 3, 72),
            (x + 3, 98),
            (55, 75, 105),
            -1
        )

        cv2.circle(
            img, (x, 62), 17,
            (35, 100, 35), -1
        )

    return img

BACKGROUND = create_background()

# ==========================================
# DRAW MOVING VEHICLES
# ==========================================

def draw_car(img, x, y, color):

    cv2.rectangle(
        img,
        (x, y),
        (x + 35, y + 12),
        color, -1
    )

    cv2.rectangle(
        img,
        (x + 8, y - 7),
        (x + 26, y),
        color, -1
    )

    cv2.rectangle(
        img,
        (x + 10, y - 5),
        (x + 24, y),
        (180, 200, 210), -1
    )

    cv2.circle(
        img, (x + 7, y + 13),
        4, (15, 15, 15), -1
    )

    cv2.circle(
        img, (x + 28, y + 13),
        4, (15, 15, 15), -1
    )

# ==========================================
# DRAW MOVING PEDESTRIANS
# ==========================================

def draw_person(img, x, y, frame_id):

    # Head
    cv2.circle(
        img, (x, y - 15),
        3, (140, 180, 210), -1
    )

    # Body
    cv2.line(
        img,
        (x, y - 12),
        (x, y - 5),
        (40, 50, 190), 3
    )

    # Walking movement
    movement = int(
        3 * np.sin(frame_id * 0.3)
    )

    cv2.line(
        img,
        (x, y - 5),
        (x + movement, y),
        (30, 30, 30), 2
    )

    cv2.line(
        img,
        (x, y - 5),
        (x - movement, y),
        (30, 30, 30), 2
    )

# ==========================================
# CREATE VIDEO FILE
# ==========================================

video_path = VIDEO_DIR / "original_video.mp4"

fourcc = cv2.VideoWriter_fourcc(*"mp4v")

writer = cv2.VideoWriter(
    str(video_path),
    fourcc,
    FPS,
    (WIDTH, HEIGHT)
)

if not writer.isOpened():

    print(
        "Warning: MP4 writer unavailable. "
        "PNG frames will still be generated."
    )

# ==========================================
# GENERATE ORIGINAL CCTV FRAMES
# ==========================================

print("Generating CCTV video...")
print("Resolution:", WIDTH, "x", HEIGHT)
print("Frame rate:", round(FPS, 4))
print("Total frames:", TOTAL_FRAMES)

for frame_id in range(TOTAL_FRAMES):

    frame = BACKGROUND.copy()

    # Moving vehicles
    car1_x = int(
        (frame_id * 1.8) % (WIDTH + 60)
    ) - 40

    car2_x = WIDTH - int(
        (frame_id * 1.2 + 100) % (WIDTH + 60)
    )

    draw_car(
        frame, car1_x, 118,
        (40, 70, 210)
    )

    draw_car(
        frame, car2_x, 144,
        (210, 100, 40)
    )

    # Moving pedestrians
    person1_x = int(
        (frame_id * 0.35 + 25) % WIDTH
    )

    person2_x = WIDTH - int(
        (frame_id * 0.25 + 50) % WIDTH
    )

    draw_person(
        frame, person1_x, 106, frame_id
    )

    draw_person(
        frame, person2_x, 104, frame_id
    )

    # CCTV information overlay
    timestamp = frame_id * FRAME_INTERVAL

    cv2.rectangle(
        frame, (0, 0), (WIDTH, 19),
        (20, 20, 20), -1
    )

    cv2.putText(
        frame,
        "CCTV | SURVEILLANCE",
        (6, 13),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.35,
        (255, 255, 255),
        1
    )

    cv2.putText(
        frame,
        f"REC {timestamp:06.2f}s",
        (220, 13),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.30,
        (0, 0, 255),
        1
    )

    cv2.putText(
        frame,
        f"FRAME: {frame_id:05d}",
        (5, HEIGHT - 5),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.35,
        (255, 255, 255),
        1
    )

    # Save lossless reference image
    frame_path = (
        FRAME_DIR /
        f"frame_{frame_id:05d}.png"
    )

    if not cv2.imwrite(str(frame_path), frame):

        raise RuntimeError(
            f"Cannot save {frame_path}"
        )

    # Save video preview
    if writer.isOpened():
        writer.write(frame)

    if frame_id % 100 == 0:

        print(
            f"Generated {frame_id + 1}"
            f"/{TOTAL_FRAMES} frames"
        )

video_created = writer.isOpened()

writer.release()

# ==========================================
# FINAL SUMMARY
# ==========================================

print("\n===================================")
print("VIDEO GENERATION COMPLETED")
print("===================================")

print("Total frames:", TOTAL_FRAMES)
print("FPS:", round(FPS, 4))

print(
    "Duration:",
    round(TOTAL_FRAMES / FPS, 2),
    "seconds"
)

print("Original frames:", FRAME_DIR)

if video_created:
    print("Original video:", video_path)
