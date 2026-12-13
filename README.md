# blender-bench

Throwaway benchmark: how fast can Blender render on a **free GitHub Actions runner**
(`ubuntu-latest`, 2 vCPU, ~7 GB RAM, no GPU), on a **public** repo where Actions
minutes are free?

It answers one question: for a 3D character scene rendered by script, how many
seconds does one frame take at **1280x720, 24 fps**, and therefore how long would
30 seconds or 5 minutes of finished video take to render.

## What is measured

- **Workbench** engine (Blender's fast solid-shading engine).
- **Cycles on CPU**, 32 samples, denoising off.
- **EEVEE** is attempted and reported as-is; it needs a GPU/GL context, so on a
  headless CPU runner it is expected to fail.
- Blender **install time**, Blender **version**, frame write-out, and an **ffmpeg**
  mp4 encode inside the same job.

5 frames per configuration are rendered. Both the total process wall clock per
frame and Blender's own per-frame `Time:` values are printed.

## Files

- `scenes/scene_gen.py` - builds the scene from nothing: ground plane, two walls,
  two low-poly humanoid figures, a table, a three-light setup, and a camera dolly
  over 48 frames. Rendered at 1280x720, 24 fps, Cycles 32 samples / no denoise.
- `scripts/bench.sh` - renders a frame range with one engine, times it, and prints
  machine-readable `RESULT` lines (also the reason a failed engine failed).
- `.github/workflows/bench.yml` - installs Blender 4.5 LTS, builds the scene,
  runs the three engine benches, then encodes the frames to mp4 with ffmpeg.

## Run it

Push to `main`, or run the `blender-render-bench` workflow by hand. Read the job
log for the `RESULT` lines.

Local equivalent:

```bash
blender -b --python scenes/scene_gen.py -- scenes/bench_scene.blend
bash scripts/bench.sh CYCLES cycles32 5 /tmp/frames/cy
```
