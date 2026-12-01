# Graphics renderer

Turns `content.json` (title, 5 rules, verdict) into every graphic of the class video, in the "Measured" style.

## On Thursday
1. Edit `content.json`: set `"draft": false`, paste the agreed title, the 5 rules (`headline` max 8 words, one *key word* between asterisks for copper italic; `support` max 15 words) and, in the evening, the verdict (rule numbers and vote counts).
2. Run `node video/graphics/render.js` (about 7–8 minutes; one scene: `node video/graphics/render.js res3`).
3. Import the files from `out/` into Descript.

## What comes out (`out/`)
| File | Type | Use in Descript |
|---|---|---|
| `title.png/.webm`, `res1…5.png/.webm` | Transparent overlay (left-side text + soft shade) | On top of the presenter, **right-third seat plate only** (the centred plate has no room for text) |
| `carried.png/.webm` | Transparent overlay | At the end of each resolution clip, with the pen sound |
| `coldopen.mp4`, `verdict_most.mp4`, `verdict_least.mp4`, `close.mp4` | Full frame | Cold open, the vote (under Speaker C's voice), the close |

`.webm` files are animated with transparency (VP9 alpha). If Descript shows a black box instead of transparency, use the `.png` (final frame) and add Descript's own fade-in.

## Layer order for a seated presenter (Descript)
1. Plate: `assets/plates/seat_right_1080p.jpg` (or `seat_center_1080p.jpg`)
2. Presenter clip, background removed, scaled so the head sits in front of the chair back (shoulders about as wide as the chair), warmed slightly toward the lamp light
3. Table edge: `assets/occluders/seat_right_table_front.png` (hides the body below the table)
4. Graphics overlay (`title`, `resN`, `carried`) and lower third (`assets/lower-thirds/`)

`preview_reel.mp4` shows all of this assembled with a generic AI stand-in (not a real person) and placeholder text.
