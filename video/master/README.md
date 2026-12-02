# Master video build

The final class video is built from code, not by hand in an editor. `edl.json` is the timeline. `build.py` renders every scene, mixes the sound and writes `out/MASTER_<version>.mp4`. When the title, rules or a presenter clip changes, you only edit one file and rebuild.

```bash
node video/master/slates.js
```

```bash
python3 video/master/build.py
```

```bash
python3 video/master/build.py --only A_open,B_res1
```

## The cut (v0)

| # | Scene | Length | What it is |
|---|---|---|---|
| 1 | Cold open | 8 s | Murphy's line on graphite. The footsteps start under it. |
| 2 | Corridor | 9 s | The CEO's point of view, walking behind the three presenters (backs only, never faces) to the boardroom doors. Footsteps, an indistinct conversation, the door. |
| 3 | Establishing | 6 s | Over the CEO's shoulder: the empty boardroom. |
| 4 | Cup | 4 s | The CEO sets down a cup. |
| 5 | A_open | 23.2 s | Turky, seat A. The title fades in over the wide shot as he says "First item today". Slow push to "Pay does." **Final.** |
| 6 | Page turn | 4 s | The agenda page turns. |
| 7–11 | B_res1–5 | 5 × 28 s | Shahenda, seat B. Each one has its rule headline and "Motion carried" with the pen sound. **Awaiting clips.** |
| 12 | Tick | 4.8 s | The pen ticks the box. "Motion carried". |
| 13 | C_intro | 10 s | Abdurahman, seat C. **Awaiting clip.** |
| 14–15 | Most relevant | 9 + 21 s | Vote graphic under his voice, then him. |
| 16–17 | Least relevant | 9 + 21 s | The same. |
| 18 | Pen down | 4.1 s | The CEO puts the pen down. |
| 19 | Close | 10 s | The empty chair and "Which rule would your CEO reject?" |
| | **Total** | **4:39** | Leaves about 20 s for longer real takes. |

## When something arrives

- **Title and rules (Thu 12:00):** edit `video/graphics/content.json` (`"draft": false`), then run `node video/graphics/render.js` and rebuild.
- **A presenter clip:** run it through the seat pipeline (`video/scripts/v2/README.md`). That gives you `clips/<scene>.mp4` (the composite) and `clips/<scene>.wav` (the cleaned dialog). Set `"clip"` and `"audio"` on the scene, set `dur` to the real length, and rebuild.
- **The verdict (Thu evening):** set the vote numbers in `content.json`, then render `verdict_most` and `verdict_least`.

## Sound

- **Dialog:** −16 LUFS, cleaned per presenter.
- **Room tone:** under everything.
- **Music:**
  - cold-open cue at the start
  - looped bed (2 s crossfades), which dips by 19 dB under every spoken scene
  - ending cue under the close
- **Sound effects:** listed per scene in `edl.json` as `[file, start (s, may be negative to pre-lap), gain dB]`.
- **Corridor sounds:** these are from Epidemic Sound, via Higgsfield, and go in `assets/audio/corridor/`. A sound file that's missing is skipped with a warning.
