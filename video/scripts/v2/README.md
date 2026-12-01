# Presenter-in-the-chair pipeline (TEST v2)

How a presenter's phone clip becomes "seated at the board table". It was first used on Abdurahman's test clip, and it runs the same way for every presenter.

1. **Convert**: iPhone HDR (HEVC HLG) to SDR 1080p30 H.264. Use `zscale`/`tonemap`, or ask presenters to switch HDR off.
2. **Cut out**: `matte_rvm.py <clip.mp4> <out_dir> rvm_mobilenetv3_fp32.onnx` writes RGBA PNGs with Robust Video Matting (onnxruntime, CPU, ~3 min for 16 s). It handles hair well on a plain wall.
3. **Composite**: `composite_seat.py <scratch> <out.mp4> [preview frames]` builds each frame like this:
   - The plate `assets/plates/seat_wide_props_full.jpg` at 1.5× working size, so the close-up is a native crop with no upscaling.
   - Lamp breathing (±3.5 %, slow).
   - A contact shadow on the chair.
   - The presenter, graded: −0.45 stop exposure, warm, cool window side on the left and warm lamp side on the right, gentle contrast, 0.6 px soften, the shirt bottom stretched so the table edge cuts it.
   - The table edge in front of the presenter.
   - Grain.
   - Camera: wide for 4 s, then a 1.5× punch-in with a 1.00→1.03 push.
   - Lower third in the close-up.
   - Placement: head top at y≈300 (1080p), shoulders inside the wings (scale 0.41 of a 1080p source).
4. **Inserts**: `omni_request.py <start.jpg> "<prompt>" req.json`, then `omni_generate.py`, then `omni_extract.py`. See `assets/inserts/README.md`.
5. **Sound**:
   - Dialog: high-pass 85 Hz, `afftdn`, light EQ, de-esser, 3:1 compressor, loudnorm −16 LUFS.
   - Room tone: −52 LUFS.
   - Music bed: −24 LUFS in the inserts, ducked 16 dB under speech with 0.5 s ramps.
   - Sound effects on the frame (`sfx_synth.py` makes the cup clink and the pen tap).
6. **Assemble**: `assemble.sh` concatenates the shots, muxes the mix, and makes the before/after panel.

All output is H.264 High 4.1, yuv420p, tagged bt709.
