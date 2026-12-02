# Paying for What Matters — Class Video Production Kit

Group 4 (The Change Makers) · Video Producers
- Video Editor
- Scripter
- Project Manager

Descript template project: https://web.descript.com/fedb9f8d-2b72-4369-a558-280327c143a3
(Composition `MASTER 16x9`. Duplicate it for each version, don't edit the template directly.)

---

## 1. Brief (from the course announcement)

- 5:00 max. 3 presenters: one from Group 1, one from Group 2, one from Group 3. Group 4 stays behind the camera.
- Content: title (30 s) · Golden Rules (3 min) · Verdict: most and least relevant rule, and why (1.5 min).
- Inputs: title and rules agreed **Thu 12:00**; verdict from Group 2 by **Thu evening**.
- Delivery: forum, **Fri 23:59 CET**.

## 2. Timeline (template)

| Marker | Scene | Start | Length | Presenter |
|---|---|---|---|---|
| 00 | Cold open (Murphy quote) | 0:00 | 0:05 | — |
| 01 | Title | 0:05 | 0:25 | Group 3 (Storytellers own the title and LinkedIn) |
| 02 | Golden Rules (section card + 5 × 31 s) | 0:30 | 2:50 | Group 1 (Architects edit the guide) |
| 03 | Verdict (section card + most + least) | 3:20 | 1:28 | Group 2 (Challengers write the verdict) |
| 04 | Close + CEO question | 4:48 | 0:10 | — |
| | **Total** | | **4:58** | |

Presenter-to-section mapping is my proposal. Confirm it with the Pay Council on Wednesday.

Word budget, at about 140 words per minute:
- Title: ~55 words
- Each rule: ~65 words (5 rules, ~325 words total)
- Verdict: ~190 words
- **Script total: ~570 words.** Anything longer won't fit.

## 3. Brand: "Measured"

Full brand sheet with frames and the LinkedIn sketch: [`brand/index.html`](../brand/index.html).
The idea comes from Murphy's line in the case: *"speeches don't change behavior; measurement does."*

| Token | Hex | Use |
|---|---|---|
| Graphite | `#141417` | Background, with fine film grain |
| Bone | `#ECE7DF` | Headlines |
| Ash | `#A39E96` | Body text, labels |
| Copper | `#C2814F` | **One** accent per frame: the key word, "Motion carried", most relevant |
| Steel | `#7E828C` | Least relevant (not red, because it's still an approved rule) |
| Hairline | `#34343B` | Ruler, ticks, dividers |

- Fonts: Newsreader (serif) for headlines, regular weight, with the key word in copper italic. Archivo for body, and Archivo in small caps for labels. If Descript doesn't have them, use Libre Caslon or EB Garamond plus DM Sans.
- Signature details: a thin ruler on the left edge, a hairline that draws under each rule followed by "Motion carried", and the vote shown on a 22-tick scale.
- Motion: fades and line draws only, 0.4–1.1 s, easing out. One soft pen sound when a motion is carried.
- Captions: Archivo in Bone, no box, a light shadow, 2 lines max.
- Never: glow, gradients on text, emojis, "AI brain" stock images, money imagery, company logos or confidential data.
- The Descript master template (section 8) is built in "Measured". Presenters sit in the boardroom, one seat each: see the brand sheet, section "The boardroom".

## 4. Recording rules for presenters (send by Wednesday)

Lessons from the L'Oréal video (17 versions, mixed audio, re-encodes):
1. **Landscape 16:9, 1080p, 30 fps.** Phone held sideways, or a laptop camera. No vertical video.
2. **Quiet room, mic close.** Earbuds with a mic are better than the laptop's built-in mic. No music or fans running.
3. **Eye level, face lit from the front** (a window in front of you, not behind).
4. **Plain background.** Keep the left or right third clear, because the on-screen text sits there.
5. **Read your exact section of the script.** Do 2 full takes and leave 2 s of silence before and after each take.
6. **File name:** `G<group>_<Name>_<section>_take<n>.mp4` (for example `G1_Name_rules_take2.mp4`).
7. **Upload to the shared folder by Thu 21:00 CET.** Send the original file, not a WhatsApp copy, since WhatsApp compresses video.

## 5. Edit workflow (Thursday evening to Friday)

1. Import all takes into a duplicate of the template. Pick the best take per section.
2. Fix the transcript first (names, "Russell Reynolds", "Murphy", "EMBA"), because transcript errors carry over into the captions.
3. Run Studio Sound **once per source file** to save credits, and keep each speaker's volume level matched.
4. Remove filler words and silences, then **listen through the whole thing**. Don't cut anything that changes what a presenter meant.
5. Drop the agreed title, rules and verdict into the placeholders. Add captions.
6. Versions: `v1`, `v2`, …, then `FINAL`. Change only one thing between versions.
7. Publish at 1080p, unlisted, and post the link in the forum before 23:59 CET.

## 6. To do in the Descript app (couldn't be done via API)

- [ ] Brand Studio: create the "Paying for What Matters" kit with the colors above, and upload Montserrat and Inter if your plan allows it.
- [ ] Composition settings: switch from 3840×2160 to 1920×1080 at 30 fps. This is optional, since 4K publishes fine at 1080p.
- [ ] Save the caption style above as a preset.

## 7. Known issue: black video after an API import into Descript

A composition created through the Descript API (or an AI agent) can hold the clip on the Script track **without a visual layer in the scene**. It then publishes as black with sound. Fix: in Descript, check that the video is visible on the canvas (or ask Agent Underlord to "make the video visible full-frame in every scene"), republish, and watch the published link once before sharing it.

For exports to Descript or YouTube, encode with standard HD tags: H.264 High, level 4.1, yuv420p, bt709 colour (`-colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv`).

## 8. Descript master template

- Project: **EMBA25 S1 · Paying for What Matters · MASTER (Measured template)**, https://web.descript.com/d2b72504-75e9-48ed-850d-594f434ec829 (General workspace, editable by the drive)
- Composition **MASTER 16x9**, 4:48, ten scenes with markers: Cold open · Establishing · Title (Turky Abumadini) · Resolution 1–5 (Shahenda Talaat) · Verdict (Abdurahman Azzahrani) · Close
- Media is in folders: 01 Plates, 02 Table edges, 03 Stand-in (positioning only), 04 Lower thirds, 05 Graphics, 06 Scenes, 07 Audio
- Preview of the template as published (placeholder text, AI stand-in): https://share.descript.com/view/2eawKykTd8Q

**When a real clip arrives:** drop it on the presenter's scene, remove its background, and match it to the stand-in (same position and size). Then delete the stand-in and warm the colour slightly toward the lamps. Keep the table-edge layer above the presenter.
**Before publishing:** the music bed loops every 63.5 s without a crossfade, so smooth the seams in the app. Delete every stand-in layer and check that the "Draft · placeholder text" tag is gone. It disappears when `content.json` has `"draft": false` and the graphics are re-rendered.
