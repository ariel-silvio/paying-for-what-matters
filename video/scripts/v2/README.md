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
   - Camera: wide for 4 s, then a 1.5× punch-in with a 1.00→1.03 push. On takes longer than 15 s the push can go up to 1.12, eased, landing on the last line.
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

## One seat per presenter

So the film doesn't look static, each presenter has their own seat, chair and camera angle in the same boardroom (`seats.json`, plates in `assets/plates/seat_*`):

| Seat | Presenter | Chair | Frame |
|---|---|---|---|
| A | Turky (opens) | high-back black leather with brass studs | right third, farther away, lamp in the foreground |
| B | Shahenda (resolutions) | wing-back chairman's chair | centre, cup and folder in the foreground |
| C | Abdurahman (verdict) | dark brown Chesterfield wing chair | left third, by the window |

`composite_seat_any.py <config.json> <out.mp4> [preview frames]` takes one seat from `seats.json` plus the clip settings (`fg`, `src_cx`, `src_top`, `t0`, `dur`, `wide`, `lt`, `lt_out`, `pv`, `S`).

## Clips framed too tight (Turky)

When a presenter's clip ends at the shoulders, the body cannot reach the table edge. `composite_seat_ext.py <config.json> <out.mp4>` fixes that:

1. Take one clean still from the clip and outpaint it down to the waist with `gemini-3-pro-image` (prompt: keep the face pixel-identical, shoulders continue their slope, arms hang straight, silhouette does not widen).
2. Matte that still once with RVM and align it to the source by block matching.
3. For each frame, blend the live matte into the still's torso across a seam (rows 985–1065), re-centred on the shoulder line so it follows small sways.
4. Grade for a dark shirt: shadow lift (gamma 0.88), a faint warm rim from the lamp side (0.2) and a defringe that pulls the light wall colour out of the edges.

Placement rule: the hair top sits just under the chair's top rail, about 3 head heights above the table. Shoulders at most 0.85 of the chair back, and the chair faces the camera when the presenter does.

## Matching the room (seat A, v2)

The first composite of Turky looked pasted on: a cool, flat webcam face in a warm tungsten room, and a lavender glow along his arm. The glow was the cream wall behind him bleeding into the matte edge, plus the warm rim light. `composite_seat_ext.py` now has these settings (in `seats.json` under `grade`):

- `decontam`: replaces the colour in the soft edge with the colour just inside the body, so wall spill can't glow.
- `erode`: chokes the matte by 1 px.
- `wb`, `sat`: white-balance the presenter into the room's light.
- `side`: shade the window side darker than the lamp side.
- `rim_rows`: limits the rim light to the head and shoulders.
- `wrap`: blends a little of the blurred room into the outline, so the edge takes the room's colour.

Also: centre the presenter on the chair, so the arms stay inside the chair's frame.

## White clothes (seat A, v3)

Turky's phone re-take is sharp, but he wears a white T-shirt against a cream wall. In a dark, lamp-lit room a white shirt glows and looks pasted on. Settings that fix it:

- `hi_roll: [knee, ratio]` compresses everything brighter than the knee.
- `vert` darkens the lower torso toward the table.
- `side` shades the window side darker.
- `erode: 3` removes the halo of wall colour in the hair.

Recolouring the shirt (tested) looked blotchy, so it's not used.

## Seated body (seat A, v4)

When the extended body was made against a plain wall, Turky looked like he was standing: his arms hung straight down. v4 generates the lower body inside the boardroom frame instead:

1. Dump a full-canvas frame of the composite (`dump_canvas`).
2. Ask the image model to make him sit, keeping head, room and framing.
3. Align the result back onto the plate (ORB features, similarity transform).
4. Matte it with RVM and taper it.
5. Save it as a canvas-sized layer (`ext_canvas`).

The compositor draws that layer under the live head and chest and over the table edge, so the forearms sit in front of it. `ext_match` keeps its colour locked to the live chest frame by frame. The join is a 165-row dissolve (`seam: [900, 1065]`). A faint join can still show at the shoulders, because the live T-shirt and the generated long sleeves are different garments.
