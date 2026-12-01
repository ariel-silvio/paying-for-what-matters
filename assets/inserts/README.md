# Inserts

Hands-only close-ups for transitions between presenters. AI-generated with Google Veo 3.1 Lite (via Higgsfield) from our own start frames, so the table, props and light match the boardroom plates.

| File | Use |
|---|---|
| `insert_cup_down_veo_6s.mp4` | Cup and saucer set down, steam rises: after the cold open, as the meeting starts |
| `insert_cup_start.jpg` | Start frame used for it |
| `insert_pen_tick_omni_6s.mp4` | Hand picks up the fountain pen and ticks the box: the first "Motion carried" (Gemini Omni 1.2 Flash, image-to-video) |
| `insert_pen_start.jpg` | Start frame used for it |

Veo Lite renders at 720p (this copy is upscaled to 1080p). Planned: pen tick (first "Motion carried"), page turn (into the vote), pen down (before the close).

## How to generate more (no Higgsfield credits needed)

Gemini Omni 1.2 Flash through the Gemini **Interactions** API (`POST /v1beta/interactions`), with `generation_config.video_config.task = "image_to_video"` and the start frame as an `{"type":"image"}` input. Length and framing go in the prompt ("16:9, 6 seconds"). Output is 720p/24 fps; convert to 1080p/30 fps and strip audio. Script: `video/scripts/omni_generate.py` (request JSON in, MP4 data saved in the response JSON).

Fixed rules in every prompt (from the Layla film): no face, no readable text or logos, action in the centre, natural hands; list of things to avoid. Check every clip frame by frame for hands, text and stray people before using it.
