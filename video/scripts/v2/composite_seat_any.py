import numpy as np, subprocess, sys, math
from PIL import Image, ImageFilter
import json
R='/home/user/paying-for-what-matters'; C=json.load(open(sys.argv[1])); S=C['S']; OUT=sys.argv[2]; PREVIEW=len(sys.argv)>3
WW,WH=2880,1620; K=1.5; FPS=30
plate=np.asarray(Image.open(C['plate']).convert('RGB').resize((WW,WH),Image.LANCZOS)).astype(np.float32)/255
yy,xx=np.mgrid[0:WH,0:WW].astype(np.float32)
# table occluder: everything below the far table edge (with 2px feather)
(ex0,ey0),(ex1,ey1)=C['edge']; edge=(ey0+(xx/K-ex0)*(ey1-ey0)/(ex1-ex0))*K
occ=np.clip((yy-edge)/3+0.5,0,1)[...,None]
# lamp breathing masks (soft gaussians on shades + glow)
def blob(cx,cy,rx,ry): return np.exp(-(((xx-cx*K)/(rx*K))**2+((yy-cy*K)/(ry*K))**2))
lampm=sum(blob(*b) for b in C['lamps'])[...,None]
warm=np.array([1.0,0.82,0.55],np.float32)
# presenter placement
SH=C.get('sh',1200); s=C['scale']*K; PW,PH=int(1920*s),int(SH*s); ox=int(C['cx']*K-C['src_cx']*s); oy=int(C['headtop']*K-C['src_top']*s)
# presenter grade: exposure -0.6 stop, warm, side light (window cool left, lamp warm right)
gx=np.linspace(0,1,PW,dtype=np.float32)[None,:,None]
side=(1-gx)*np.array([0.93,0.97,1.04],np.float32)+gx*np.array([1.07,1.0,0.86],np.float32)
gy=np.linspace(0,1,PH,dtype=np.float32)[:,None,None]
vert=1-0.18*np.clip((gy-0.55)/0.45,0,1)   # lower torso falls off toward the table
gain=(2**C.get('exposure',-0.45))*np.array([1.05,1.0,0.93],np.float32)*side*vert
rng=np.random.default_rng(7)
lt=np.asarray(Image.open(C['lt']).convert('RGBA')).astype(np.float32)/255
T0=C['t0']; N=int(round(C['dur']*FPS)); WIDE=int(round(C['wide']*FPS))
ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','30','-i','-',
  '-c:v','libx264','-preset','medium','-crf','19','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv',OUT],stdin=subprocess.PIPE)
frames=range(N) if not PREVIEW else [int(x) for x in sys.argv[3].split(',')]
for i in frames:
  t=i/FPS
  s0=Image.open(f"{C['fg']}/{int(round((T0+t)*30)):04d}.png"); src=Image.new('RGBA',(1920,SH)); src.paste(s0.crop((0,0,1920,880)),(0,0)); src.paste(s0.crop((0,880,1920,1080)).resize((1920,SH-880),Image.BICUBIC),(0,880))
  src=src.resize((PW,PH),Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))
  p=np.asarray(src).astype(np.float32)/255; rgb,a=p[...,:3],p[...,3:4]
  a=np.clip((a-0.04)/0.92,0,1)                       # tighten hair fringe slightly
  rgb=np.clip(rgb*gain,0,1)
  lum=rgb.mean(2,keepdims=True); rgb=np.clip(lum+(rgb-lum)*1.12,0,1)
  rgb=np.clip(rgb+(rgb-rgb*rgb)*(rgb-0.42)*0.55,0,1)
  rgb=rgb+(1-rgb)*0.04*np.array([0.25,0.12,0.0])     # lift blacks warm, like the plate
  # frame base: plate + lamp breathing
  br=1+0.035*math.sin(2*math.pi*t/3.7)+0.012*math.sin(2*math.pi*t/1.3)
  base=plate*(1+(br-1)*lampm*warm)
  # contact shadow of the presenter on the chair back
  sh=Image.fromarray((a[...,0]*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(28))
  sha=np.zeros((WH,WW,1),np.float32); x0,y0=ox+22,oy+14
  sha[y0:y0+PH,x0:x0+PW]=(np.asarray(sh).astype(np.float32)/255)[...,None]
  table=base; base=base*(1-0.5*sha)
  # presenter
  fr=base.copy(); reg=fr[oy:oy+PH,ox:ox+PW]
  reg[:]=reg*(1-a)+rgb*a
  # table edge in front
  fr=fr*(1-occ)+table*occ   # table from the unshadowed plate (no shadow box on the table top)
  # grain (matches plate)
  fr=np.clip(fr+rng.normal(0,0.009,(WH//2,WW//2,1)).repeat(2,0).repeat(2,1).astype(np.float32),0,1)
  # camera
  if i<WIDE:
    z=1+0.02*(i/WIDE); cw,ch=WW/z,WH/z; cx,cy=WW/2+(C['mcu'][0]*K-WW/2)*0.08*(i/WIDE),WH/2
  else:
    u=(i-WIDE)/(N-WIDE); u=u*u*(3-2*u); z=1+0.03*u; cw,ch=1920/z,1080/z; cx,cy=C['mcu'][0]*K,C['mcu'][1]*K-30*u
  cx=min(max(cx,cw/2),WW-cw/2); cy=min(max(cy,ch/2),WH-ch/2)
  box=(cx-cw/2,cy-ch/2,cx+cw/2,cy+ch/2)
  img=Image.fromarray((fr*255+0.5).astype(np.uint8)).resize((1920,1080),Image.LANCZOS,box=box)
  o=np.asarray(img).astype(np.float32)/255
  # lower third in MCU: in 1.0s after punch, out at 6.5s, 0.5s fades
  tl=(i-WIDE)/FPS
  if 0.6<tl<C['lt_out']:
    f=min(1,(tl-0.6)/0.5,(C['lt_out']-tl)/0.5); la=lt[...,3:]*f; o=o*(1-la)+lt[...,:3]*la
  frame=(np.clip(o,0,1)*255+0.5).astype(np.uint8)
  if PREVIEW: Image.fromarray(frame).save(C['pv']+f'_{i}.jpg',quality=90)
  else: ff.stdin.write(frame.tobytes())
ff.stdin.close(); ff.wait()
