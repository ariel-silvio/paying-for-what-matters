"""Close-up composite: presenter at 1:1 over a soft, out-of-focus crop of the room plate.

The source frame's top and bottom land on the output frame's edges, so a phone take
framed chest-up (head touching the top) reads as a normal close-up. The presenter sits
on the right third (cx), leaving the left for on-screen text.

    python3 composite_cu.py config.json out.mp4 [preview frames]
Config: fg (RGBA png dir), t0, dur, plate, bg_box [x0, y0, w] in plate px, cx (output x of the
presenter's centre), src_cx (source x of her centre), push (end zoom, e.g. 0.04), blur (bg px),
lt + lt_in/lt_out (lower third, optional), exposure, pv (preview prefix).
"""
import numpy as np, subprocess, sys, math, json
from PIL import Image, ImageFilter

C = json.load(open(sys.argv[1])); OUT = sys.argv[2]; PREVIEW = len(sys.argv) > 3
W, H, FPS = 1920, 1080, 30
x0, y0, bw = C['bg_box']; bh = bw * H / W
plate = Image.open(C['plate']).convert('RGB')
pk = plate.size[0] / 1920                                   # plate may be the full-res file
bg = plate.crop(tuple(int(v * pk) for v in (x0, y0, x0 + bw, y0 + bh))).resize((W, H), Image.LANCZOS)
bg = np.asarray(bg.filter(ImageFilter.GaussianBlur(C.get('blur', 7)))).astype(np.float32) / 255
bg = bg * 0.92 * np.array(C.get('bg_wb', [1, 1, 1]), np.float32)                                              # keep the background a touch under the face
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
vign = (1 - 0.28 * np.clip(((xx - W * 0.62) / W) ** 2 + ((yy - H * 0.45) / H) ** 2, 0, 1) * 2.2)[..., None]
bg = bg * np.clip(vign, 0.6, 1)
gx = np.linspace(0, 1, W, dtype=np.float32)[None, :, None]
side = (1 - gx) * np.array([0.95, 0.98, 1.03], np.float32) + gx * np.array([1.06, 1.0, 0.88], np.float32)
gain = (2 ** C.get('exposure', -0.35)) * np.array(C.get('wb', [1.04, 1.0, 0.94]), np.float32) * side
bg_soft = np.asarray(Image.fromarray((np.clip(bg, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(40))).astype(np.float32) / 255
lt = np.asarray(Image.open(C['lt']).convert('RGBA')).astype(np.float32) / 255 if C.get('lt') else None
rng = np.random.default_rng(7)
SC = C.get('scale', 1.0)
DX = int(C['cx'] - C['src_cx'] * SC)
N = int(round(C['dur'] * FPS))
ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
                       '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709',
                       '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', OUT], stdin=subprocess.PIPE)
frames = range(N) if not PREVIEW else [int(x) for x in sys.argv[3].split(',')]
for i in frames:
    t = i / FPS
    im0 = Image.open(f"{C['fg']}/{int(round((C['t0'] + t) * 30)):04d}.png").convert('RGBA')
    if SC != 1: im0 = im0.resize((int(W * SC), int(H * SC)), Image.LANCZOS)
    if C.get('soften'): im0 = im0.filter(ImageFilter.GaussianBlur(C['soften']))   # match the softer phone look of the other takes
    s0 = np.asarray(im0).astype(np.float32) / 255
    if C.get('defringe'):                                   # kill the light fringe a bright original wall leaves in fine hair
        A = im0.split()[3]
        core = np.asarray(A.filter(ImageFilter.MinFilter(C.get('defringe_px', 15)))).astype(np.float32)[..., None] / 255
        band = np.clip(s0[..., 3:] - core, 0, 1)
        band = np.asarray(Image.fromarray((band[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))).astype(np.float32)[..., None] / 255
        c = s0[..., :3]; l = c.mean(2, keepdims=True); sat = c.max(2, keepdims=True) - c.min(2, keepdims=True)
        neutral = np.clip(1 - sat / 0.12, 0, 1)            # fringe is grey/white; skin stays saturated and untouched
        tgt = C['defringe']
        k = np.clip(band * 3, 0, 1) * neutral * (l > tgt)
        if C.get('defringe_y'): k = k * (np.arange(k.shape[0])[:, None, None] < C['defringe_y'] * SC)   # head only, not a light sweater
        c = c * (1 - k) + c * (tgt / np.maximum(l, 1e-3)) * k
        s0 = np.concatenate([c, s0[..., 3:] * (1 - 0.35 * k)], 2)
    fg = np.zeros((H, W, 4), np.float32)                    # bottom-anchored; source centre lands on cx
    sh, sw = s0.shape[:2]; y0 = H - sh                      # y0 < 0 when scaled up: the top is cropped
    a0, a1 = max(0, DX), min(W, sw + DX)
    fg[max(0, y0):, a0:a1] = s0[max(0, -y0):, a0 - DX:a1 - DX]
    rgb, a = fg[..., :3], fg[..., 3:]
    a = np.clip((a - 0.04) / 0.92, 0, 1)
    rgb = np.clip(rgb * gain, 0, 1)
    lum = rgb.mean(2, keepdims=True); rgb = np.clip(lum + (rgb - lum) * C.get('sat', 1.08), 0, 1)
    rgb = rgb + (1 - rgb) * 0.035 * np.array([0.25, 0.12, 0.0])
    br = 1 + 0.03 * math.sin(2 * math.pi * t / 3.7)           # lamp breathing on the soft background
    base = bg * br
    sh = np.asarray(Image.fromarray((a[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(30))).astype(np.float32)[..., None] / 255
    sh = np.roll(sh, (10, 24), (0, 1))
    base = base * (1 - 0.45 * sh)
    if C.get('wrap'):                                       # light wrap: room light spills over the edges
        edge = a * (1 - np.asarray(Image.fromarray((a[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(9)).filter(ImageFilter.GaussianBlur(6))).astype(np.float32)[..., None] / 255)
        rgb = rgb * (1 - C['wrap'] * edge) + bg_soft * br * 1.3 * C['wrap'] * edge
    fr = base * (1 - a) + rgb * a
    fr = np.clip(fr + rng.normal(0, 0.008, (H // 2, W // 2, 1)).repeat(2, 0).repeat(2, 1).astype(np.float32), 0, 1)
    img = Image.fromarray((fr * 255 + 0.5).astype(np.uint8))
    u = i / max(1, N - 1); u = u * u * (3 - 2 * u); z = 1 + C.get('push', 0.04) * u
    if z > 1.0001:                                          # slow push toward the face (anchored low so edges stay off)
        cw, ch = W / z, H / z; cx = C['cx'] + (W / 2 - C['cx']) * 0.3; cy = H - ch / 2
        cx = min(max(cx, cw / 2), W - cw / 2)
        img = img.resize((W, H), Image.LANCZOS, box=(cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2))
    o = np.asarray(img).astype(np.float32) / 255
    if lt is not None and C.get('lt_in', 0.6) < t < C['lt_out']:
        f = min(1, (t - C.get('lt_in', 0.6)) / 0.5, (C['lt_out'] - t) / 0.5); la = lt[..., 3:] * f
        o = o * (1 - la) + lt[..., :3] * la
    frame = (np.clip(o, 0, 1) * 255 + 0.5).astype(np.uint8)
    if PREVIEW: Image.fromarray(frame).save(C['pv'] + f'_{i}.jpg', quality=90)
    else: ff.stdin.write(frame.tobytes())
ff.stdin.close(); ff.wait()
