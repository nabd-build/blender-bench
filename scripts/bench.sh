#!/usr/bin/env bash
# Render a fixed frame range with one engine and report timing.
#
# usage: bench.sh <ENGINE_ID> <LABEL> <FRAMES> <OUTDIR> [EXTRA_PYTHON_EXPR]
#
# Never exits non-zero for a render failure: a failed engine is a result, and
# the log tail is printed so the reason survives into the Actions log.

set -uo pipefail

ENGINE="$1"
LABEL="$2"
FRAMES="$3"
OUTDIR="$4"
EXTRA="${5:-}"

mkdir -p "$OUTDIR"
ARGS=(-b scenes/bench_scene.blend -E "$ENGINE" -o "$OUTDIR/${LABEL}_####" -s 1 -e "$FRAMES" -a)
if [ -n "$EXTRA" ]; then
  ARGS+=(--python-expr "$EXTRA")
fi

echo "----- bench: $LABEL / $ENGINE / frames 1-$FRAMES -----"
echo "command: blender ${ARGS[*]}"

start=$(date +%s.%N)
timeout 900 blender "${ARGS[@]}" > "/tmp/${LABEL}.log" 2>&1
rc=$?
end=$(date +%s.%N)

echo "exit_code=$rc"
echo "---- last 40 log lines ($LABEL) ----"
tail -40 "/tmp/${LABEL}.log"
echo "---- end log ----"

LABEL="$LABEL" ENGINE="$ENGINE" FRAMES="$FRAMES" RC="$rc" OUTDIR="$OUTDIR" \
START="$start" END="$end" LOG="/tmp/${LABEL}.log" \
python3 - <<'PY'
import glob
import os
import re
import statistics

label = os.environ["LABEL"]
engine = os.environ["ENGINE"]
frames = int(os.environ["FRAMES"])
rc = int(os.environ["RC"])
outdir = os.environ["OUTDIR"]
start = float(os.environ["START"])
end = float(os.environ["END"])

wall = end - start

times = []
try:
    with open("/tmp/%s.log" % label, "r", errors="replace") as fh:
        text = fh.read()
    for m in re.finditer(r"^\s*Time:\s*(\d+):(\d+)\.(\d+)", text, re.M):
        times.append(int(m.group(1)) * 60 + int(m.group(2)) + int(m.group(3)) / 100.0)
except OSError:
    text = ""

pngs = sorted(glob.glob(os.path.join(outdir, "*.png")))

lines = []
lines.append("RESULT label=%s engine=%s exit_code=%d" % (label, engine, rc))
lines.append("RESULT %s wall_clock_seconds=%.2f frames_requested=%d frames_written=%d"
             % (label, wall, frames, len(pngs)))
if pngs:
    lines.append("RESULT %s seconds_per_frame_wallclock=%.3f" % (label, wall / max(1, len(pngs))))
if times:
    lines.append("RESULT %s blender_frame_times_seconds=%s"
                 % (label, ",".join("%.2f" % t for t in times)))
    lines.append("RESULT %s blender_mean_frame_seconds=%.3f blender_median_frame_seconds=%.3f"
                 % (label, statistics.mean(times), statistics.median(times)))
    if len(times) > 1:
        lines.append("RESULT %s blender_steady_state_mean_seconds=%.3f (frames 2..n)"
                     % (label, statistics.mean(times[1:])))
if not pngs:
    lines.append("RESULT %s no_frames_written" % label)
    for line in text.splitlines():
        low = line.lower()
        if ("error" in low or "fail" in low or "not supported" in low
                or "gpu" in low or "opengl" in low or "egl" in low):
            lines.append("REASON %s %s" % (label, line.strip()[:300]))
for line in lines:
    print(line)
    print("RESULT_SUMMARY %s" % line)
PY

# Blender pads frame numbers to the digit count of the end frame, so a 5-frame
# run writes cy_1.png..cy_5.png. Rename to a fixed 4-digit sequence so ffmpeg
# and any later step see one predictable pattern.
i=0
for f in $(ls "$OUTDIR"/*.png 2>/dev/null | sort -V); do
  i=$((i + 1))
  mv "$f" "$(printf '%s/%s_%04d.png' "$OUTDIR" "$LABEL" "$i")"
done
echo "RESULT $LABEL padded_frame_files=$i"

echo "----- end bench: $LABEL -----"
exit 0
