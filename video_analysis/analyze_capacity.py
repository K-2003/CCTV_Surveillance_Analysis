"""CCTV research gap 2: run with --mode bitrate or --mode bandwidth.
Uses completed simulation logs, never modifies them. Full 60s rates.
Quality is synthetic frame-hold/blackout reconstruction, not codec quality.
"""
from pathlib import Path
from functools import lru_cache
import math
import argparse
import shlex

import cv2
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from skimage.metrics import structural_similarity

ROOT = Path(__file__).resolve().parent.parent
SIM_RESULTS = ROOT / 'simulations' / 'results'
ORIGINAL = ROOT / 'video_analysis' / 'original_frames'
CAMERAS = [20, 25, 30]
SEEDS = list(range(5))
SIM_TIME = 60.0
FRAME_INTERVAL = 0.048
DEADLINE = 0.100
T_CRITICAL = 2.776445105  # two-sided 95% Student t, df=4
BLACK = np.zeros((180, 320, 3), dtype=np.uint8)

SENT_COLUMNS = ['camera_id', 'frame_id', 'fragment_index', 'fragment_count',
                'sequence_number', 'payload_size', 'capture_time', 'send_time']
RECV_COLUMNS = ['camera_id', 'frame_id', 'fragment_index', 'fragment_count',
                'sequence_number', 'payload_size', 'receive_time']


def read_scalars(path):
    values = {}
    with path.open(encoding='utf-8') as f:
        for line in f:
            if line.startswith('scalar '):
                parts = shlex.split(line)
                if len(parts) >= 4:
                    values[(parts[1], parts[2])] = float(parts[3])
    return values


def scalar_required(values, module, statistic, path):
    value = values.get((module, statistic), np.nan)
    if not np.isfinite(value):
        matches = [f'{m}: {s}' for m, s in values if s == statistic]
        raise ValueError(f'{path.name}: missing {module} {statistic}. '
                         f'Other matching modules: {matches[:8]}')
    return value


@lru_cache(maxsize=256)
def load_frame(frame_id):
    if frame_id == -1:
        return BLACK
    path = ORIGINAL / f'frame_{frame_id:05d}.png'
    im = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if im is None or im.shape != BLACK.shape:
        raise ValueError(f'Missing or incorrectly sized reference frame: {path}')
    return im


def psnr(mse):
    return math.inf if mse == 0 else 10 * math.log10(255.0 ** 2 / mse)


@lru_cache(maxsize=100000)
def quality_pair(frame_id, displayed_id):
    a = load_frame(frame_id)
    if frame_id == displayed_id:
        return 0.0, 1.0
    b = load_frame(displayed_id)
    mse = cv2.norm(a, b, cv2.NORM_L2SQR) / a.size
    score = structural_similarity(a, b, channel_axis=-1, data_range=255)
    return float(mse), float(score)


def analyze_camera(folder, c, rate):
    FRAGMENTS = 5 * rate
    EXPECTED_PACKETS = 5625 * rate
    sent = pd.read_csv(folder / f'camera_{c}_sent.csv', usecols=SENT_COLUMNS)
    recv = pd.read_csv(folder / f'server_{c}_received.csv', usecols=RECV_COLUMNS)
    if abs(len(sent) - EXPECTED_PACKETS) > 1:
        raise ValueError(f'{folder}, camera {c}: unexpected sent count {len(sent)}; '
                         'check whether the run finished and settings match.')
    if sent.isna().any().any() or recv.isna().any().any():
        raise ValueError(f'{folder}, camera {c}: missing log fields')
    if not sent['camera_id'].eq(c).all() or not recv['camera_id'].eq(c).all():
        raise ValueError(f'{folder}, camera {c}: incorrect camera ID')
    if not sent['fragment_count'].eq(FRAGMENTS).all() or not recv['fragment_count'].eq(FRAGMENTS).all():
        raise ValueError(f'{folder}, camera {c}: expected {FRAGMENTS} fragments per frame')
    if not sent['payload_size'].eq(1200).all() or not recv['payload_size'].eq(1200).all():
        raise ValueError(f'{folder}, camera {c}: expected 1200-byte payloads')
    if sent.duplicated('sequence_number').any() or sent.duplicated(['frame_id', 'fragment_index']).any():
        raise ValueError(f'{folder}, camera {c}: duplicate transmitted fragment')
    if not sent['fragment_index'].between(0, FRAGMENTS - 1).all():
        raise ValueError(f'{folder}, camera {c}: invalid fragment index')

    # First arrival only; duplicate packets are not counted as extra goodput.
    recv = recv.sort_values('receive_time').drop_duplicates('sequence_number')
    matched = sent.merge(recv[['sequence_number', 'frame_id', 'fragment_index',
                               'receive_time']], on='sequence_number', how='left',
                         suffixes=('', '_received'), validate='one_to_one')
    arrived = matched['receive_time'].notna()
    if arrived.sum() != len(recv):
        raise ValueError(f'{folder}, camera {c}: received sequence not present in sent log')
    if not (matched.loc[arrived, 'frame_id'] == matched.loc[arrived, 'frame_id_received']).all() or not (
            matched.loc[arrived, 'fragment_index'] == matched.loc[arrived, 'fragment_index_received']).all():
        raise ValueError(f'{folder}, camera {c}: fragment metadata mismatch')
    delivered = matched.loc[arrived].sort_values('sequence_number')
    delay = (delivered['receive_time'] - delivered['send_time']).to_numpy() * 1000
    if np.any(delay < -1e-6):
        raise ValueError(f'{folder}, camera {c}: negative network delay')

    # An eligible frame has all configured fragments transmitted. Partial final
    # frames are excluded, just as in the original video analysis.
    grouped = matched.groupby('frame_id', sort=True)
    matched['frame_capture'] = grouped['capture_time'].transform('min')
    matched['arrived'] = arrived
    matched['on_time'] = arrived & (matched['receive_time'] <= matched['frame_capture'] + DEADLINE + 1e-10)
    frame_table = matched.groupby('frame_id', sort=True).agg(
        sent=('sequence_number', 'size'), received=('arrived', 'sum'),
        on_time=('on_time', 'sum'))
    full = frame_table[frame_table['sent'] == FRAGMENTS]
    if full.empty:
        raise ValueError(f'{folder}, camera {c}: no complete transmitted frames')
    ids = full.index.to_numpy(dtype=int)
    if not np.array_equal(ids, np.arange(len(ids))):
        raise ValueError(f'{folder}, camera {c}: noncontiguous full frames')
    if len(full) > EXPECTED_PACKETS // FRAGMENTS:
        raise ValueError(f'{folder}, camera {c}: reference video is too short')
    complete = full['received'].to_numpy() == FRAGMENTS
    playable = full['on_time'].to_numpy() == FRAGMENTS
    displayed = np.maximum.accumulate(np.where(playable, ids, -1))
    black = displayed == -1
    frozen = (~playable) & (~black)
    freeze_starts = frozen & ~np.r_[False, frozen[:-1]]
    transitions = np.diff(np.r_[False, frozen, False].astype(int))
    lengths = np.flatnonzero(transitions == -1) - np.flatnonzero(transitions == 1)
    mse_sum = 0.0
    ssim_sum = 0.0
    for frame, shown in zip(ids, displayed):
        mse, ssim = quality_pair(int(frame), int(shown))
        mse_sum += mse
        ssim_sum += ssim
    return {
        'Camera_ID': c, 'Sent': len(sent), 'Received': len(recv),
        'Sent_Bytes': int(sent['payload_size'].sum()),
        'Received_Bytes': int(recv['payload_size'].sum()),
        'Delay_Sum_ms': float(delay.sum()), 'Delay_Count': len(delay),
        'Jitter_Sum_ms': float(np.abs(np.diff(delay)).sum()),
        'Jitter_Count': max(0, len(delay) - 1),
        'Frames': len(full), 'Lost_Frames': int((~complete).sum()),
        'Unplayable_Frames': int((~playable).sum()),
        'Frozen_Frames': int(frozen.sum()), 'Black_Frames': int(black.sum()),
        'Freeze_Events': int(freeze_starts.sum()),
        'Longest_Freeze_s': float(lengths.max() * FRAME_INTERVAL) if lengths.size else 0.0,
        'MSE_Sum': mse_sum, 'SSIM_Sum': ssim_sum,
        'Mean_MSE': mse_sum / len(full), 'PSNR_dB': psnr(mse_sum / len(full)),
        'Mean_SSIM': ssim_sum / len(full),
        'Freeze_Duration_s': float(frozen.sum() * FRAME_INTERVAL),
        'Blackout_s': float(black.sum() * FRAME_INTERVAL),
        'Frame_Loss_Percent': 100 * (~complete).mean(),
        'Interruption_Percent': 100 * (~playable).mean(),
        'Fully_Unavailable': int(not playable.any())
    }


def input_paths(n, rate, bandwidth, rep):
    if bandwidth == 100:
        path = SIM_RESULTS / 'bitrate_comparison' / f'Bitrate-N={n}-R={rate}-rep{rep}.sca'
        folder = SIM_RESULTS / 'bitrate_logs' / f'N={n}' / f'R={rate}' / f'rep={rep}'
    else:
        path = SIM_RESULTS / 'bandwidth_comparison' / f'Bandwidth-N={n}-B=1000-rep{rep}.sca'
        folder = SIM_RESULTS / 'bandwidth_logs' / f'N={n}' / 'B=1000' / f'rep={rep}'
    return path, folder


def analyze_run(n, rate, bandwidth, rep):
    path, folder = input_paths(n, rate, bandwidth, rep)
    LINK_BPS = bandwidth * 1_000_000
    values = read_scalars(path)
    root = 'CCTVNetwork' if bandwidth == 100 else 'CCTVBandwidthNetwork'
    q = f'{root}.switch.eth[{n}].queue'
    channel = f'{root}.switch.ethg$o[{n}].channel'
    avg_q = scalar_required(values, q, 'queueLength:timeavg', path)
    max_q = scalar_required(values, q, 'queueLength:max', path)
    q_delay = scalar_required(values, q, 'queueingTime:mean', path) * 1000
    drops = scalar_required(values, q, 'droppedPacketsQueueOverflow:count', path)
    busy = scalar_required(values, channel, 'busy:timeavg', path)
    if not (0 <= busy <= 1 and 0 <= avg_q <= max_q + 1e-9 and max_q <= 50 and drops >= 0):
        raise ValueError(f'{path.name}: unexpected queue or channel values')
    rows = []
    for c in range(n):
        record = analyze_camera(folder, c, rate)
        record.update(Cameras=n, Bitrate_Mbps=rate, Link_Mbps=bandwidth, Repetition=rep, Seed_Set=rep)
        rows.append(record)
    d = pd.DataFrame(rows)
    sums = d.select_dtypes(include='number').sum()
    if sums['Delay_Count'] <= 0 or sums['Jitter_Count'] <= 0:
        raise ValueError(f'{path.name}: insufficient received packets for delay analysis')
    total_frames = sums['Frames']
    mean_mse = sums['MSE_Sum'] / total_frames
    result = {
        'Cameras': n, 'Bitrate_Mbps': rate, 'Link_Mbps': bandwidth, 'Repetition': rep, 'Seed_Set': rep,
        'Packets_Sent': int(sums['Sent']), 'Packets_Received': int(sums['Received']),
        'Offered_Load_Mbps': sums['Sent_Bytes'] * 8 / SIM_TIME / 1e6,
        'Throughput_Mbps': sums['Received_Bytes'] * 8 / SIM_TIME / 1e6,
        'Packet_Loss_Percent': 100 * (1 - sums['Received'] / sums['Sent']),
        'PDR_Percent': 100 * sums['Received'] / sums['Sent'],
        'End_to_End_Delay_ms': sums['Delay_Sum_ms'] / sums['Delay_Count'],
        'Jitter_ms': sums['Jitter_Sum_ms'] / sums['Jitter_Count'],
        'Payload_Utilization_Percent': 100 * sums['Received_Bytes'] * 8 / SIM_TIME / LINK_BPS,
        'Link_Utilization_Percent': 100 * busy,
        'Average_Queue_Length': avg_q, 'Maximum_Queue_Length': max_q,
        'Average_Queueing_Delay_ms': q_delay, 'Buffer_Overflow_Drops': drops,
        'Total_Frames': int(total_frames), 'Lost_Frames': int(sums['Lost_Frames']),
        'Frame_Loss_Percent': 100 * sums['Lost_Frames'] / total_frames,
        'Interruption_Percent': 100 * sums['Unplayable_Frames'] / total_frames,
        'Average_Freeze_Duration_s': d['Freeze_Duration_s'].mean(),
        'Average_Blackout_s': d['Blackout_s'].mean(),
        'Average_Freeze_Events': d['Freeze_Events'].mean(),
        'Longest_Freeze_s': d['Longest_Freeze_s'].max(),
        'Fully_Unavailable_Cameras': int(sums['Fully_Unavailable']),
        'Mean_MSE': mean_mse, 'PSNR_dB': psnr(mean_mse),
        'Mean_SSIM': sums['SSIM_Sum'] / total_frames
    }
    # Compare network loss and recorded overflow, but do not assume all losses
    # must arise in this queue; record the difference for audit.
    result['Packet_Loss_Minus_Overflow'] = int(sums['Sent'] - sums['Received']) - drops
    return result, rows


METRICS = [
    ('Throughput_Mbps', 'Received throughput', 'Mbps'),
    ('Packet_Loss_Percent', 'Packet loss', '%'),
    ('End_to_End_Delay_ms', 'End-to-end delay', 'ms'),
    ('Jitter_ms', 'Delay variation (jitter)', 'ms'),
    ('Link_Utilization_Percent', 'Physical link utilization', '%'),
    ('Average_Queue_Length', 'Average output queue length', 'packets'),
    ('Average_Queueing_Delay_ms', 'Queueing delay', 'ms'),
    ('Buffer_Overflow_Drops', 'Buffer overflow drops', 'packets'),
    ('Frame_Loss_Percent', 'Frame loss', '%'),
    ('Interruption_Percent', 'Playback interruption', '%'),
    ('Average_Freeze_Duration_s', 'Mean freeze duration per camera', 's'),
    ('Average_Blackout_s', 'Mean startup blackout per camera', 's'),
    ('Mean_SSIM', 'Mean SSIM', 'SSIM'),
    ('Mean_MSE', 'Mean squared pixel error', 'MSE'),
    ('Payload_Utilization_Percent', 'Payload utilization', '%'),
    ('Maximum_Queue_Length', 'Maximum queue length', 'packets'),
    ('PDR_Percent', 'Packet delivery ratio', '%'),
    ('Average_Freeze_Events', 'Mean freeze events per camera', 'events'),
    ('Fully_Unavailable_Cameras', 'Fully unavailable cameras', 'cameras')
]


def summarize(runs):
    records = []
    for (n, rate, bandwidth), d in runs.groupby(['Cameras', 'Bitrate_Mbps', 'Link_Mbps'], sort=True):
        if sorted(d['Repetition'].tolist()) != SEEDS:
            raise ValueError(f'Expected five distinct repetitions for N={n}')
        row = {'Cameras': n, 'Bitrate_Mbps': rate, 'Link_Mbps': bandwidth, 'Runs': len(d)}
        for name, _, _ in METRICS:
            a = d[name].to_numpy(dtype=float)
            mean, sd = a.mean(), a.std(ddof=1)
            half = T_CRITICAL * sd / math.sqrt(len(a))
            row.update({name + '_Mean': mean, name + '_SD': sd,
                        name + '_CI95_Lower': mean - half,
                        name + '_CI95_Upper': mean + half})
        # Equal resolution and frame count are expected; pool pixel error
        # over actual eligible frame counts before converting to dB.
        pooled_mse = np.average(d['Mean_MSE'], weights=d['Total_Frames'])
        row['PSNR_Pooled_dB'] = psnr(pooled_mse)
        finite = np.isfinite(d['PSNR_dB'].to_numpy())
        row['Perfect_PSNR_Runs'] = int(np.isposinf(d['PSNR_dB']).sum())
        row['PSNR_Finite_Run_Mean_dB'] = d.loc[finite, 'PSNR_dB'].mean() if finite.any() else np.nan
        row['PSNR_All_Run_Mean_dB'] = d['PSNR_dB'].mean() if finite.all() else (
            math.inf if not finite.any() else np.nan)
        row['PSNR_All_Run_SD_dB'] = d['PSNR_dB'].std(ddof=1) if finite.all() else np.nan
        row['Loss_Free_Runs'] = int((d['Packets_Sent'] == d['Packets_Received']).sum())
        row['Interruption_Free_Runs'] = int(d['Interruption_Percent'].eq(0).sum())
        row['Reliable_Runs'] = int(((d['Packets_Sent'] == d['Packets_Received']) &
                                   d['Interruption_Percent'].eq(0)).sum())
        records.append(row)
    return pd.DataFrame(records)


def check_inputs(cases):
    missing = []
    for n, rate, bandwidth, rep in cases:
        path, folder = input_paths(n, rate, bandwidth, rep)
        paths = [path] + [folder / f'{prefix}_{i}_{suffix}.csv' for i in range(n)
                          for prefix, suffix in [('camera', 'sent'), ('server', 'received')]]
        missing.extend(p for p in paths if not p.is_file() or p.stat().st_size == 0)
    missing.extend(ORIGINAL / f'frame_{i:05d}.png' for i in range(1125)
                   if not (ORIGINAL / f'frame_{i:05d}.png').is_file())
    if missing:
        raise FileNotFoundError(f'{len(missing)} inputs missing/empty. Complete simulations first.\n' +
                                '\n'.join(str(p) for p in missing[:10]))


def make_graphs(summary, mode, folder):
    factor = 'Bitrate_Mbps' if mode == 'bitrate' else 'Link_Mbps'
    suffix = 'Mbps/camera' if mode == 'bitrate' else 'Mbps link'
    def draw(ax, metric, title, unit):
        for value, d in summary.groupby(factor):
            d = d.sort_values('Cameras')
            if metric == 'PSNR_Pooled_dB':
                y = d[metric]
                ax.plot(d.Cameras, y.where(np.isfinite(y)), '-o', label=f'{value} {suffix}')
                for n in d.loc[np.isposinf(y), 'Cameras']:
                    ax.annotate('∞', (n, .96), xycoords=ax.get_xaxis_transform(),
                                ha='center', va='top')
            elif metric == 'Reliable_Runs':
                ax.plot(d.Cameras, d[metric], '-o', label=f'{value} {suffix}')
                ax.set_ylim(-.2, 5.5)
            else:
                ax.errorbar(d.Cameras, d[metric+'_Mean'], yerr=d[metric+'_SD'],
                            fmt='-o', capsize=4, label=f'{value} {suffix}')
        ax.set(title=title, xlabel='Cameras', ylabel=unit, xticks=CAMERAS)
        ax.grid(alpha=.25)
        ax.legend(fontsize=8)
    metrics = METRICS + [('PSNR_Pooled_dB','Pooled synthetic playback PSNR','dB'),
                         ('Reliable_Runs','Loss- and interruption-free runs','Runs out of 5')]
    for metric, title, unit in metrics:
        fig, ax = plt.subplots(figsize=(8.5,5))
        draw(ax, metric, title, unit)
        fig.tight_layout()
        fig.savefig(folder / f'{mode}_{metric.lower()}.png', dpi=180)
        plt.close(fig)
    selected = METRICS[:10] + [METRICS[12], metrics[-2]]
    fig, axes = plt.subplots(4,3,figsize=(16,14))
    for ax, (metric,title,unit) in zip(axes.flat, selected):
        draw(ax, metric, title, unit)
    fig.suptitle(f'CCTV {mode.title()} Comparison | 5 seed sets per configuration\nError bars: sample standard deviation; PSNR pooled from pixel error', fontsize=16)
    fig.tight_layout(rect=(0,0,1,.95))
    fig.savefig(folder / f'{mode.title()}_Comparison_Dashboard.png', dpi=200)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['bitrate','bandwidth'], required=True)
    mode = parser.parse_args().mode
    out = ROOT / 'results' / f'{mode}_results'
    graphs = ROOT / 'graphs' / f'{mode}_comparison'
    cases = [(n,r,100,rep) for n in CAMERAS for r in [2,4,6] for rep in SEEDS] if mode == 'bitrate' else [(n,4,1000,rep) for n in CAMERAS for rep in SEEDS]
    check_inputs(cases)
    records, per_camera = [], []
    for i,(n,rate,bandwidth,rep) in enumerate(cases,1):
        print(f'Analyzing {i}/{len(cases)}: N={n}, rate={rate}, link={bandwidth}, seed={rep}', flush=True)
        result, rows = analyze_run(n,rate,bandwidth,rep)
        records.append(result)
        per_camera.extend(rows)
        print(f"  Loss={result['Packet_Loss_Percent']:.4f}% | Frame loss={result['Frame_Loss_Percent']:.4f}%", flush=True)
    runs = pd.DataFrame(records)
    cameras = pd.DataFrame(per_camera)
    if mode == 'bandwidth':
        base_dir = ROOT / 'results' / 'bitrate_results'
        base = pd.read_csv(base_dir / 'bitrate_runs.csv')
        base = base[(base.Bitrate_Mbps == 4) & (base.Link_Mbps == 100)]
        if len(base) != 15 or base.duplicated(['Cameras','Repetition']).any():
            raise ValueError('Expected 15 distinct baseline runs at 4 Mbps, 100 Mbps link')
        base_cam = pd.read_csv(base_dir / 'bitrate_per_camera.csv')
        base_cam = base_cam[(base_cam.Bitrate_Mbps == 4) & (base_cam.Link_Mbps == 100)]
        runs = pd.concat([base,runs], ignore_index=True)
        cameras = pd.concat([base_cam,cameras], ignore_index=True)
    summary = summarize(runs)
    capacity = summary[['Cameras','Bitrate_Mbps','Link_Mbps','Runs','Loss_Free_Runs','Interruption_Free_Runs','Reliable_Runs']].copy()
    capacity['Pass_All_Five'] = capacity.Reliable_Runs.eq(5)
    out.mkdir(parents=True,exist_ok=True)
    graphs.mkdir(parents=True,exist_ok=True)
    for name,table in [('runs',runs),('per_camera',cameras),('summary',summary),('capacity',capacity)]:
        table.to_csv(out / f'{mode}_{name}.csv',index=False)
    make_graphs(summary,mode,graphs)
    print(capacity.to_string(index=False))
    for (rate,bw),d in capacity.groupby(['Bitrate_Mbps','Link_Mbps']):
        ok = d.loc[d.Pass_All_Five,'Cameras']
        print(f'{rate} Mbps/camera, {bw} Mbps link: highest tested passing count = {ok.max() if len(ok) else "None"}')
    print('Results:',out)
    print('Graphs:',graphs)
    print(f'{mode.upper()} COMPARISON ANALYSIS COMPLETED')

if __name__ == '__main__':
    main()
