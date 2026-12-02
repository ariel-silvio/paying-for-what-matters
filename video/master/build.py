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
ENC_F = ['-c:v', 'libx264', '-preset', 'slow', '-crf', '21', '-maxrate', '3200k', '-bufsize', '6400k',
         '-profile:v', 'high', '-level', '4.1', '-pix_fmt', 'yuv420p',
         '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']
A = lambda p: os.path.join(ROOT, p)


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
            add(s['audio'], '', t, 0)
        if 'speaker' in s or s.get('voice_of'):
            speech.append((t, t + s['dur']))
        for path, at, gain in s.get('sfx', []):
            if os.path.exists(A(path)):
                add(path, RV if path.endswith('.wav') else '', t + at, gain)
            else:
                print('  missing sfx, skipped:', path)
    # room tone, looped
    add('assets/audio/room_tone_30s.wav', f'aloop=loop=-1:size={48000 * 30},atrim=0:{total:.2f},', 0, 17)
    # music: cold-open cue, bed (looped with crossfades), ending cue
    t_bed = edl['music']['bed_in']
    t_end = starts[[x['id'] for x in S].index('close')] + edl['music']['ending_offset']
    add('assets/audio/music_coldopen_13s.wav', 'afade=t=out:st=11:d=2,', 0, edl['music']['coldopen_db'])
    duck = '*'.join(f'(1-0.888*min(clip((t-{a - 0.6:.2f})/0.8,0,1),clip(({b + 0.3:.2f}-t)/1.0,0,1)))'
                    for a, b in speech) or '1'
    bed_len = t_end + 3 - t_bed
    add('video/master/build/bed_loop.wav',
        f'atrim=0:{bed_len:.2f},afade=t=in:d=2.5,afade=t=out:st={bed_len - 3:.2f}:d=3,'
        f'asetpts=PTS-STARTPTS,volume=\'{duck}\':eval=frame,', t_bed, edl['music']['bed_db'])
    add('assets/audio/music_ending_16s.wav', f'atrim=0:{total - t_end:.2f},afade=t=in:d=1.0,'
        f'afade=t=out:st={max(0, total - t_end - 2.5):.2f}:d=2.5,', t_end, edl['music']['ending_db'])
    g = ';'.join(parts) + ';' + ''.join(mixin) + \
        f'amix=inputs={len(mixin)}:normalize=0:duration=longest,atrim=0:{total:.3f},alimiter=limit=0.89[out]'
    mix = os.path.join(BUILD, 'mix.wav')
    run(['ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex', g, '-map', '[out]', '-c:a', 'pcm_s16le', mix])
    return mix


def bed_loop():
    p = os.path.join(BUILD, 'bed_loop.wav')
    if os.path.exists(p):
        return
    b = A('assets/audio/music_bed_63s.wav')
    run(['ffmpeg', '-v', 'error', '-y', *(['-i', b] * 6), '-filter_complex',
         '[0][1]acrossfade=d=2[x1];[x1][2]acrossfade=d=2[x2];[x2][3]acrossfade=d=2[x3];'
         '[x3][4]acrossfade=d=2[x4];[x4][5]acrossfade=d=2[out]', '-map', '[out]', p])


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
    bed_loop()
    mix = build_mix(edl, starts, total)
    out = os.path.join(OUT, f'MASTER_{edl["version"]}.mp4')
    run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', mix, '-map', '0:v', '-map', '1:a', *ENC_F,
         '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', '-shortest', out])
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
