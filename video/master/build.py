#!/usr/bin/env python3
"""Build the class video master from edl.json.

    node video/master/slates.js        # once, or after changing a placeholder scene
    python3 video/master/build.py      # renders every scene, the mix, and out/MASTER_<version>.mp4
    python3 video/master/build.py --only B_res1,B_res2   # re-render some scenes, reuse the rest

Every scene becomes build/NN_<id>.mp4 (1920x1080, 30 fps, exact length). A scene with
"clip": null is a placeholder slate on its seat plate. Overlays are VP9-alpha .webm files
from video/graphics/out, held on their last frame until their out time, then faded.
The mix: presenter dialog, room tone, music (cold-open cue, a looped bed ducked under
speech, ending cue) and the sound effects listed per scene.
"""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
BUILD, OUT = os.path.join(HERE, 'build'), os.path.join(HERE, 'out')
FPS = 30
ENC_I = ['-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-pix_fmt', 'yuv420p',
         '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']
ENC_F = ['-c:v', 'libx264', '-preset', 'slow', '-crf', '21', '-maxrate', '2400k', '-bufsize', '4800k',
         '-profile:v', 'high', '-level', '4.1', '-pix_fmt', 'yuv420p',
         '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']
A = lambda p: os.path.join(ROOT, p)
# --final: the YouTube upload master. Near-transparent picture (about 10-14 Mbps for 1080p30),
# 320k audio, written to out/MASTER_FINAL.mp4 (too big for GitHub; delivered via Descript).
FINAL = '--final' in sys.argv
if FINAL:
    ENC_F = ['-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-maxrate', '16M', '-bufsize', '32M',
             '-profile:v', 'high', '-level', '4.2', '-pix_fmt', 'yuv420p', '-g', '15', '-bf', '2',
             '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']
DLG_LUFS, MIX_LUFS = -16.5, -14.0                  # each presenter's speech level; programme level (YouTube)
DLG_FX = 'highpass=f=80,acompressor=threshold=-24dB:ratio=2:attack=8:release=180,'
BED_FX = 'acompressor=threshold=-30dB:ratio=3:attack=400:release=2500:makeup=2,'   # flattens the bed's swell


def loudness(path):
    """Integrated loudness (LUFS) and true peak (dBTP) of a file."""
    r = subprocess.run(['ffmpeg', '-nostats', '-i', path, '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    tail = r[r.rfind('Summary:'):]
    i = float(tail.split('I:')[1].split('LUFS')[0]); tp = float(tail.split('Peak:')[1].split('dBFS')[0])
    return i, tp


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit('ffmpeg failed:\n' + ' '.join(cmd) + '\n' + r.stderr[-2000:])


def overlay_chain(base, overlays, inputs, dur):
    """Append alpha overlays to a filter graph. Returns (graph, label)."""
    g, cur = '', base
    for k, (path, t0, t1) in enumerate(overlays):
        inputs += ['-c:v', 'libvpx-vp9', '-i', A(path)]
        idx = len(inputs_index(inputs)) - 1
        hold = max(0.0, t1 - t0)
        g += (f'[{idx}:v]format=rgba,tpad=stop_mode=clone:stop_duration={hold + 1:.2f},'
              f'trim=0:{hold:.2f},fade=out:st={max(0, hold - 0.45):.2f}:d=0.45:alpha=1,'
              f'setpts=PTS-STARTPTS+{t0:.3f}/TB[o{k}];[{cur}][o{k}]overlay=eof_action=pass[v{k}];')
        cur = f'v{k}'
    return g, cur


def inputs_index(inputs):
    return [i for i, x in enumerate(inputs) if x == '-i']


def render_scene(n, s, edl):
    out = os.path.join(BUILD, f'{n:02d}_{s["id"]}.mp4')
    dur = s['dur']
    inputs, g = [], ''
    norm = f'scale=1920:1080:flags=lanczos,fps={FPS},format=yuv420p,setsar=1'
    if 'src' in s:                                   # insert / graphic / motion clip
        inputs += ['-ss', str(s.get('in', 0)), '-i', A(s['src'])]
        fx = f',fade=out:st={dur - s["fade_out"]:.2f}:d={s["fade_out"]}' if s.get('fade_out') else ''
        g += f'[0:v]{norm},tpad=stop_mode=clone:stop_duration=2,trim=0:{dur},setpts=PTS-STARTPTS{fx}[b];'
    elif s.get('clip') and os.path.exists(A(s['clip'])):   # presenter composite
        inputs += ['-i', A(s['clip'])]
        g += f'[0:v]{norm},tpad=stop_mode=clone:stop_duration=2,trim=0:{dur},setpts=PTS-STARTPTS[b];'
    else:                                            # placeholder slate on the seat plate
        plate = edl['slate'][s['seat']]['plate']
        N = int(round(dur * FPS))
        inputs += ['-loop', '1', '-i', A(plate), '-loop', '1', '-i', os.path.join(BUILD, f'slate_{s["id"]}.png')]
        g += (f'[0:v]scale=3840:2160,zoompan=z=\'1+0.03*on/{N}\':d={N}:s=1920x1080:fps={FPS},'
              f'eq=brightness=-0.06:saturation=0.85,trim=0:{dur},setpts=PTS-STARTPTS[p];'
              f'[1:v]format=rgba,trim=0:{dur},setpts=PTS-STARTPTS[t];[p][t]overlay,format=yuv420p[b];')
    og, last = overlay_chain('b', s.get('overlays', []), inputs, dur)
    g += og
    g = g.rstrip(';')
    run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', g, '-map', f'[{last}]',
         '-t', f'{dur:.3f}', '-r', str(FPS), *ENC_I, '-an', out])
    return out


def build_mix(edl, starts, total):
    S = edl['scenes']
    ins, parts, mixin = [], [], []

    def add(path, label_filters, delay, gain_db=0.0):
        ins.extend(['-i', A(path)])
        i = len(ins) // 2 - 1
        d = int(delay * 1000)
        parts.append(f'[{i}:a]aresample=48000,aformat=channel_layouts=stereo,{label_filters}'
                     f'volume={gain_db}dB,adelay={d}|{d}[a{i}]')
        mixin.append(f'[a{i}]')

    RV = 'apad=pad_dur=0.5,aecho=0.8:0.5:23|41|67:0.22|0.14|0.08,'
    speech = []                                      # (start, end) for ducking the bed
    for s, t in zip(S, starts):
        if s.get('audio') and os.path.exists(A(s['audio'])):
            # same level for every phone, gentle leveling, short fades so cuts never click
            add(s['audio'], DLG_FX + 'afade=t=in:d=0.04,areverse,afade=t=in:d=0.25,areverse,', t,
                DLG_LUFS - loudness(A(s['audio']))[0])
        if 'speaker' in s or s.get('voice_of'):
            speech.append((t, t + s['dur']))
        for fx in s.get('sfx', []):
            path, at, gain = fx[:3]
            # optional 4th value: fade out so the sound ends this many seconds after it starts
            cut = f'atrim=0:{fx[3]:.2f},afade=t=out:st={max(0, fx[3] - 1.8):.2f}:d=1.8,' if len(fx) > 3 else ''
            if os.path.exists(A(path)):
                add(path, cut + (RV if path.endswith('.wav') else ''), t + at, gain)
            else:
                print('  missing sfx, skipped:', path)
    # room tone, looped
    add('assets/audio/room_tone_30s.wav', f'aloop=loop=-1:size={48000 * 30},atrim=0:{total:.2f},', 0, 17)
    # music: cold-open cue, bed (looped with crossfades), ending cue
    # Beds: music.beds = [[scene id where it starts, file], ...] (the first starts at music.bed_in),
    # or a single music.bed. Each bed crossfades into the next over 5 s, centred 1 s into that scene,
    # so a change should sit on an insert without speech (page turn, tick).
    ids = [x['id'] for x in S]
    t_end = starts[ids.index('close')] + edl['music']['ending_offset']
    M = edl['music']
    co, co_out = M.get('coldopen', 'assets/audio/music_coldopen_13s.wav'), M.get('coldopen_out', 13.0)
    add(co, f'atrim=0:{co_out:.2f},afade=t=out:st={co_out - 2.5:.2f}:d=2.5,', 0, M['coldopen_db'])
    beds = edl['music'].get('beds') or [[None, edl['music'].get('bed', 'assets/audio/music_bed_63s.wav')]]
    XF, MID = 5.0, 1.0                             # crossfade length, centred 1 s into the insert
    for k, (sid, path) in enumerate(beds):
        t0 = edl['music']['bed_in'] if k == 0 else starts[ids.index(sid)] + MID - XF / 2
        t1 = t_end + 3 if k == len(beds) - 1 else starts[ids.index(beds[k + 1][0])] + MID + XF / 2
        L = t1 - t0
        fin = 2.5 if k == 0 else XF
        fout = 3.0 if k == len(beds) - 1 else XF
        # The volume filter runs before adelay, so its t starts at 0 when this bed starts (t0).
        # Speech times are absolute, so shift them into the bed's time base. Dip about 10 dB (0.68)
        # with 2.5 s ramps that finish as the voice starts, so the music settles instead of dropping.
        duck = '*'.join(f'(1-0.68*min(clip((t-{a - t0 - 2.5:.2f})/2.5,0,1),clip(({b - t0 + 2.5:.2f}-t)/2.5,0,1)))'
                        for a, b in speech) or '1'
        add(os.path.relpath(bed_loop(path, t_end), ROOT),
            f'atrim=0:{L:.2f},afade=t=in:d={fin},afade=t=out:st={L - fout:.2f}:d={fout},'
            f'asetpts=PTS-STARTPTS,{BED_FX}volume=\'{duck}\':eval=frame,', t0, edl['music']['bed_db'])
    add(M.get('ending', 'assets/audio/music_ending_16s.wav'), f'atrim=0:{total - t_end:.2f},afade=t=in:d={M.get("ending_fade_in", 1.0)},'
        f'afade=t=out:st={max(0, total - t_end - 2.5):.2f}:d=2.5,', t_end, edl['music']['ending_db'])
    g = ';'.join(parts) + ';' + ''.join(mixin) + \
        f'amix=inputs={len(mixin)}:normalize=0:duration=longest,atrim=0:{total:.3f}[out]'
    raw = os.path.join(BUILD, 'mix_raw.wav')
    run(['ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex', g, '-map', '[out]', '-c:a', 'pcm_f32le', raw])
    # master to -14 LUFS integrated, true peak under -1 dBTP: linear gain, then a 4x-oversampled limiter
    mix = os.path.join(BUILD, 'mix.wav')
    gain = MIX_LUFS - loudness(raw)[0]
    for _ in range(3):
        run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af',
             f'volume={gain:.2f}dB,aresample=192000,alimiter=limit=0.82:attack=2:release=60:level=0,aresample=48000',
             '-c:a', 'pcm_s24le', mix])
        i, tp = loudness(mix)
        print(f'  mix {i:.1f} LUFS, true peak {tp:.1f} dBTP')
        if abs(i - MIX_LUFS) < 0.3: break
        gain += MIX_LUFS - i
    return mix


def srt_time(t):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f'{h:02d}:{m:02d}:{s:02d},{ms:03d}'


def captions(edl, starts, total):
    """Collect scene captions at absolute times, write the SRT, render the PNGs."""
    caps = []
    for s, t in zip(edl['scenes'], starts):
        for k, (a, b, text) in enumerate(s.get('captions', [])):
            label = f"Seat {s['seat']} · {s['speaker']}" if k == 0 and s.get('speaker') else ''
            caps.append({'in': t + a, 'out': min(t + b, total), 'text': text, 'label': label})
    caps.sort(key=lambda c: c['in'])
    json.dump(caps, open(os.path.join(BUILD, 'captions.json'), 'w'), indent=1)
    with open(os.path.join(OUT, f'SUBS_{edl["version"]}.srt'), 'w') as f:
        for k, c in enumerate(caps, 1):
            f.write(f"{k}\n{srt_time(c['in'])} --> {srt_time(c['out'])}\n{c['text']}\n\n")
    if caps:
        r = subprocess.run(['node', os.path.join(HERE, 'captions.js')], capture_output=True, text=True)
        if r.returncode:
            sys.exit('captions.js failed:\n' + r.stderr[-2000:])
    return caps


def bed_loop(path, need):
    """Loop a music bed long enough for the cut: each copy loses its last 4 s (the track's own
    fade-out) and the copies are joined with 3 s crossfades."""
    src = A(path)
    name = os.path.splitext(os.path.basename(src))[0]
    p = os.path.join(BUILD, f'bedloop_{name}.wav')
    if os.path.exists(p):
        return p
    L = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', src],
                             capture_output=True, text=True).stdout) - 4
    n = max(2, int(need // (L - 3)) + 2)
    g = ''.join(f'[{i}:a]atrim=0:{L:.2f}[t{i}];' for i in range(n))
    cur = 't0'
    for i in range(1, n):
        g += f'[{cur}][t{i}]acrossfade=d=3[x{i}];'; cur = f'x{i}'
    run(['ffmpeg', '-v', 'error', '-y', *(['-i', src] * n), '-filter_complex', g.rstrip(';'), '-map', f'[{cur}]', p])
    return p


def main():
    edl = json.load(open(os.path.join(HERE, 'edl.json')))
    os.makedirs(BUILD, exist_ok=True); os.makedirs(OUT, exist_ok=True)
    only = None
    if '--only' in sys.argv:
        only = set(sys.argv[sys.argv.index('--only') + 1].split(','))
    files, starts, t = [], [], 0.0
    for n, s in enumerate(edl['scenes']):
        starts.append(t); t += s['dur']
        f = os.path.join(BUILD, f'{n:02d}_{s["id"]}.mp4')
        if only is None or s['id'] in only or not os.path.exists(f):
            print(f'scene {n:02d} {s["id"]:<12} {s["dur"]:5.2f}s', flush=True)
            render_scene(n, s, edl)
        files.append(f)
    total = t
    lst = os.path.join(BUILD, 'concat.txt')
    open(lst, 'w').write(''.join(f"file '{f}'\n" for f in files))
    vid = os.path.join(BUILD, 'video.mp4')
    run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', vid])
    mix = build_mix(edl, starts, total)
    caps = captions(edl, starts, total)
    out = os.path.join(OUT, 'MASTER_FINAL.mp4' if FINAL else f'MASTER_{edl["version"]}.mp4')
    ins, g, cur = ['-i', vid, '-i', mix], '', '0:v'
    # name cards sit bottom-left; while one is up, nudge a long caption right so they never touch
    cards = [(t + s['name_card'][0] - 0.3, t + s['name_card'][1] + 0.3)
             for s, t in zip(edl['scenes'], starts) if s.get('name_card')]
    from PIL import Image
    for k, c in enumerate(caps):                     # burned-in captions, 0.12 s fades
        d = c['out'] - c['in']
        dx = 0
        if any(c['in'] < b and c['out'] > a for a, b in cards):
            dx = max(0, 680 - Image.open(os.path.join(BUILD, f'cap_{k:03d}.png')).getbbox()[0])
        ins += ['-loop', '1', '-framerate', str(FPS), '-t', f'{d:.3f}', '-i', os.path.join(BUILD, f'cap_{k:03d}.png')]
        g += (f'[{k + 2}:v]format=rgba,fade=in:st=0:d=0.12:alpha=1,fade=out:st={d - 0.12:.3f}:d=0.12:alpha=1,'
              f'setpts=PTS-STARTPTS+{c["in"]:.3f}/TB[c{k}];[{cur}][c{k}]overlay=x={dx}:eof_action=pass[x{k}];')
        cur = f'x{k}'
    vmap = ['-filter_complex', g.rstrip(';'), '-map', f'[{cur}]'] if caps else ['-map', '0:v']
    run(['ffmpeg', '-v', 'error', '-y', *ins, *vmap, '-map', '1:a', *ENC_F,
         '-c:a', 'aac', '-b:a', '320k' if FINAL else '192k', '-ar', '48000', '-movflags', '+faststart', '-t', f'{total:.3f}', out])
    m, s_ = divmod(total, 60)
    print(f'done {out}  {int(m)}:{s_:05.2f}')
    # timeline table for the README
    with open(os.path.join(OUT, f'TIMELINE_{edl["version"]}.md'), 'w') as f:
        f.write(f'# Master {edl["version"]} timeline ({int(m)}:{s_:04.1f})\n\n| Start | Scene | Length | Status |\n|---|---|---|---|\n')
        for s, st in zip(edl['scenes'], starts):
            status = ('placeholder' if s.get('clip', '') is None else
                      ('final' if s.get('clip') else 'insert / graphic'))
            mm, ss = divmod(st, 60)
            f.write(f'| {int(mm)}:{ss:04.1f} | {s["id"]} | {s["dur"]:.1f} s | {status} |\n')


if __name__ == '__main__':
    main()
