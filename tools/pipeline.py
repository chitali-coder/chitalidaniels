#!/usr/bin/env python3
"""Build the edited job-application introduction from the stabilized source.

Reads the silence map (frames_tmp/silence_list.txt), cuts speech clusters and
shortens >0.5s gaps to 0.3s (frozen last frame), alternates a 5-8% punch-in
zoom per cluster (jump cuts), and concatenates everything into build/cat.mp4.
Final upscale/grade/title is a separate step (see tools/final_render.sh).
"""
import re, subprocess, sys, json
from pathlib import Path

WS = Path(__file__).resolve().parent.parent
stable = WS / 'frames_tmp' / 'stable.mp4'
build = WS / 'build'
build_frames = build / 'frames'
build_frames.mkdir(parents=True, exist_ok=True)
src_start, src_end = 1.70, 125.18
FPS = 30
ZOOM_EVEN = 1.04
ZOOM_ODD = 1.10
FRAME_H = 850
FRAME_W = 478

# --- parse silence list ------------------------------------------------------
pairs = []
for line in (WS / 'frames_tmp' / 'silence_list.txt').read_text().splitlines():
    for t, num in re.findall(r'silence_(start|end):\s*([0-9.]+)', line):
        pairs.append((t, float(num)))
starts = [n for t, n in pairs if t == 'start']
ends = [n for t, n in pairs if t == 'end']
sits = list(zip(starts, ends))
long_gaps = [(s, e) for s, e in sits if (e - s) > 0.5 and s >= src_start and e <= src_end]
clusters = []
cur = src_start
for s, e in long_gaps:
    if s > cur:
        clusters.append((cur, min(s, src_end)))
    cur = e
if cur < src_end:
    clusters.append((cur, src_end))
print(f"clusters: {len(clusters)}  frozen gaps: {len(long_gaps)}")

FF = subprocess.check_output(
    ['.venv/bin/python', '-c',
     "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"],
    text=True).strip()
print("ffmpeg:", FF)

def crop_for(zoom):
    w = FRAME_W / zoom
    h = FRAME_H / zoom
    x0 = (FRAME_W - w) / 2
    y0 = 330 - (850 / 3) / zoom
    y0 = max(0.0, min(y0, FRAME_H - h))
    x0 = max(0.0, min(x0, FRAME_W - w))
    return int(w), int(h), int(x0), int(y0)

list_entries = []
seg = 0
for i, (s, e) in enumerate(clusters):
    zoom = ZOOM_EVEN if i % 2 == 0 else ZOOM_ODD
    w, h, x0, y0 = crop_for(zoom)
    out = build / f'cluster_{seg:03d}.mp4'
    dur = e - s
    cmd = [FF, '-y', '-ss', f'{s:.3f}', '-t', f'{dur:.3f}', '-i', str(stable),
           '-vf', f'crop={w}:{h}:{x0}:{y0},scale={FRAME_W}:{FRAME_H}',
           '-c:v', 'libx264', '-crf', '19', '-preset', 'veryfast', '-r', str(FPS),
           '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', '-ac', '2', str(out)]
    print(f"[{i:02d}] cluster [{s:.2f},{e:.2f}] dur={dur:.2f}s zoom={zoom} "
          f"crop={w}x{h}+{x0}+{y0} -> {out.name}")
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout[-4000:], r.stderr[-4000:])
        sys.exit(f"cluster {i} failed")
    list_entries.append(str(out))
    seg += 1
    # frozen gap after this cluster (before the next cluster)
    if i < len(long_gaps):
        gap_s = min(long_gaps[i][0], src_end)
        gap_e = min(long_gaps[i][1], src_end)
        if gap_e - gap_s > 0.5 and gap_s > e - 0.01:
            # extract the last frame of this cluster segment
            frame_png = build_frames / f'gap_{seg:03d}.png'
            r = subprocess.run([FF, '-y', '-ss', f'{dur - 0.05:.3f}', '-i', str(out),
                                '-frames:v', '1', str(frame_png)],
                               capture_output=True, text=True)
            if r.returncode != 0:
                print(r.stdout[-2000:], r.stderr[-2000:]); sys.exit("frame extract failed")
            gap_mp4 = build / f'gap_{seg:03d}.mp4'
            r = subprocess.run([FF, '-y', '-loop', '1', '-framerate', str(FPS), '-i', str(frame_png),
                                '-f', 'lavfi', '-i', 'anullsrc=channel_layout=stereo:sample_rate=48000',
                                '-t', '0.3', '-c:v', 'libx264', '-crf', '19', '-preset', 'veryfast',
                                '-r', str(FPS), '-c:a', 'aac', '-b:a', '128k', '-ar', '48000',
                                '-ac', '2', '-shortest', str(gap_mp4)],
                               capture_output=True, text=True)
            if r.returncode != 0:
                print(r.stdout[-4000:], r.stderr[-4000:]); sys.exit("gap piece failed")
            list_entries.append(str(gap_mp4))
            seg += 1

list_file = build / 'concat.txt'
list_file.write_text('\n'.join(f"file '{p}'" for p in list_entries) + '\n')
print("concat entries:", len(list_entries))

r = subprocess.run([FF, '-y', '-f', 'concat', '-safe', '0', '-i', str(list_file),
                    '-c', 'copy', str(build / 'cat.mp4')],
                   capture_output=True, text=True)
print(r.stdout[-3000:], r.stderr[-3000:])
if r.returncode != 0:
    sys.exit("concat failed")
print("concat done")
