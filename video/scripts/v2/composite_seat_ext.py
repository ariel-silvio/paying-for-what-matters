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
SH=C['srch']; EXT=Image.open(C['ext']).convert('RGBA'); EXTA=np.asarray(EXT).astype(np.float32)/255; S0,S1=C['seam']; RROW=C['ref_row']; RC=C['ref_c']
s=C['scale']*K; PW,PH=int(1920*s),int(SH*s); ox=int(C['cx']*K-C['src_cx']*s); oy=int(C['headtop']*K-C['src_top']*s)
# presenter grade: exposure -0.6 stop, warm, side light (window cool left, lamp warm right)
gx=np.linspace(0,1,PW,dtype=np.float32)[None,:,None]
L0,L1=C.get('side',[0.93,1.07]); side=(1-gx)*np.array([L0,L0*1.03,L0*1.1],np.float32)+gx*np.array([L1,L1*0.95,L1*0.82],np.float32)
gy=np.linspace(0,1,PH,dtype=np.float32)[:,None,None]
vert=1-C.get('vert',0.18)*np.clip((gy-0.45)/0.55,0,1)   # lower torso falls off toward the table
gain=(2**C.get('exposure',-0.45))*np.array([1.05,1.0,0.93],np.float32)*side*vert
rng=np.random.default_rng(7)
GS=[None]
ECA=np.asarray(Image.open(C['ext_canvas']).convert('RGBA')).astype(np.float32)/255 if C.get('ext_canvas') else None
lt=np.asarray(Image.open(C['lt']).convert('RGBA')).astype(np.float32)/255
T0=C['t0']; N=int(round(C['dur']*FPS)); WIDE=int(round(C['wide']*FPS))
ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','30','-i','-',
  '-c:v','libx264','-preset','medium','-crf','16','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv',OUT],stdin=subprocess.PIPE)
frames=range(N) if not PREVIEW else [int(x) for x in sys.argv[3].split(',')]
for i in frames:
  t=i/FPS
  s0=np.asarray(Image.open(f"{C['fg']}/{int(round((T0+t)*30)):04d}.png")).astype(np.float32)/255
  row=np.where(s0[RROW,:,3]>0.5)[0]; dxe=int(round((row.min()+row.max())/2-RC)) if len(row) else 0
  ext=np.roll(EXTA[:SH],dxe,axis=1)
  live=np.zeros_like(ext); live[:1080]=s0
  w=np.clip((np.arange(SH,dtype=np.float32)-S0)/(S1-S0),0,1)[:,None,None]   # 0 = live, 1 = extension
  if ECA is not None:
    pm=live.copy(); pm[...,3:]*= (1-w)
  else:
    pm=live*(1-w)+ext*w
  src=Image.fromarray((np.clip(pm,0,1)*255+0.5).astype(np.uint8),'RGBA')
  src=src.resize((PW,PH),Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))
  p=np.asarray(src).astype(np.float32)/255; rgb,a=p[...,:3],p[...,3:4]
  a=np.clip((a-C.get('a_lo',0.04))/(0.96-C.get('a_lo',0.04)),0,1)   # tighten fringe
  if C.get('erode',0):                                  # choke the matte so the wall spill goes
    a=np.asarray(Image.fromarray((a[...,0]*255).astype(np.uint8)).filter(ImageFilter.MinFilter(2*C['erode']+1)).filter(ImageFilter.GaussianBlur(0.8))).astype(np.float32)[...,None]/255
  if C.get('decontam',0):                               # replace edge colour with the colour just inside
    core=(a>0.97).astype(np.float32)
    num=np.stack([np.asarray(Image.fromarray(((rgb[...,c]*core[...,0])*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6))) for c in range(3)],-1).astype(np.float32)/255
    den=np.asarray(Image.fromarray((core[...,0]*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6))).astype(np.float32)[...,None]/255
    fill=num/np.maximum(den,1e-3); ew=np.clip((0.99-a)/0.5,0,1)*(den>0.02)*C['decontam']
    rgb=rgb*(1-ew)+fill*ew
  else:
    ew=np.clip((0.97-a)/0.7,0,1)*(a>0.01); rgb=rgb*(1-C.get('defringe',0.0)*ew)
  if C.get('shirt_tint'):                              # tone a white shirt: low-chroma bright pixels below the neck
    mx,mn=rgb.max(2),rgb.min(2); lum0=rgb.mean(2)
    m=np.clip((0.10-(mx-mn))/0.05,0,1)*np.clip((lum0-0.30)/0.15,0,1)*np.clip((gy[...,0]-C['neck'])/0.02,0,1)
    m=np.asarray(Image.fromarray((m*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))).astype(np.float32)[...,None]/255
    rgb=rgb*(1-m)+lum0[...,None]*np.array(C['shirt_tint'],np.float32)*m
  rgb=np.clip(rgb*gain,0,1)
  wb=np.array(C.get('wb',[1,1,1]),np.float32); rgb=np.clip(rgb*wb,0,1)
  if C.get('hi_roll'):                                 # roll off highlights (white clothes) toward hi_roll[0]
    k,r=C['hi_roll']; lum=rgb.max(2,keepdims=True); f=np.where(lum>k,(k+(lum-k)*r)/np.maximum(lum,1e-4),1.0); rgb=rgb*f   # white balance into the room's tungsten
  lum=rgb.mean(2,keepdims=True); rgb=np.clip(lum+(rgb-lum)*C.get('sat',1.12),0,1)
  rgb=np.clip(rgb+(rgb-rgb*rgb)*(rgb-0.42)*0.55,0,1)
  rgb=rgb+(1-rgb)*0.04*np.array([0.25,0.12,0.0])     # lift blacks warm, like the plate
  rgb=np.clip(rgb,0,1)**C.get('gamma',1.0)           # open the shadows (dark shirt)
  # warm rim from the lamp (upper right), on head and shoulders only
  sh_a=np.zeros_like(a[...,0]); R=C.get('rim_px',7)
  sh_a[R:,:-R]=a[:-R,R:,0]
  rim=np.clip(a[...,0]-sh_a,0,1); rim=np.asarray(Image.fromarray((rim*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.5))).astype(np.float32)/255
  rim=rim*np.clip((C.get('rim_rows',1.0)-gy[...,0])/0.08,0,1)
  rgb=np.clip(rgb+C.get('rim',0.0)*rim[...,None]*np.array([1.0,0.72,0.42],np.float32),0,1)
  # frame base: plate + lamp breathing
  br=1+0.035*math.sin(2*math.pi*t/3.7)+0.012*math.sin(2*math.pi*t/1.3)
  base=plate*(1+(br-1)*lampm*warm); base0=base
  # contact shadow of the presenter on the chair back
  sh=Image.fromarray((a[...,0]*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(28))
  sha=np.zeros((WH,WW,1),np.float32); x0,y0=ox+22,oy+14
  hh=min(PH,WH-y0); sha[y0:y0+hh,x0:x0+PW]=(np.asarray(sh).astype(np.float32)/255)[:hh,:,None]
  base=base*(1-0.5*sha)
  if ECA is not None:
    sx=int(round(dxe*s)); E=np.roll(ECA,sx,axis=1); ea=E[...,3:]
    y0e=int(oy+S0*s); ea=ea.copy(); ea[:max(0,y0e-6)]=0   # body below the top of the seam only
    if C.get('ext_match'):                              # per-frame colour match of the made-up body to the live chest
      b0=int((S0+10)*s); b1=int((S0+60)*s); lr=rgb[b0:b1]; la=a[b0:b1,:,0]>0.9
      er=E[oy+b0:oy+b1,ox:ox+PW,:3]; eA=E[oy+b0:oy+b1,ox:ox+PW,3]>0.9; both=la&eA
      if both.sum()>200:
        g=lr[both].mean(0)/np.maximum(er[both].mean(0),1e-3); g=np.clip(g,0.85,1.18)
        GS[0]=g if GS[0] is None else GS[0]*0.9+g*0.1
      if GS[0] is not None: E=E.copy(); E[...,:3]=np.clip(E[...,:3]*GS[0],0,1)
    base=base*(1-ea)+E[...,:3]*ea; base0=base0*(1-ea)+E[...,:3]*ea
  # presenter
  fr=base.copy(); reg=fr[oy:oy+PH,ox:ox+PW]
  if C.get('wrap',0):
    bgb=np.asarray(Image.fromarray((reg*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(10))).astype(np.float32)/255
    wr=np.clip((1-np.asarray(Image.fromarray((a[...,0]*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5))).astype(np.float32)[...,None]/255)*2,0,1)*a
    rgb=rgb*(1-C['wrap']*wr)+bgb*C['wrap']*wr
  reg[:]=reg*(1-a)+rgb*a
  # table edge in front
  fr=fr*(1-occ)+base0*occ
  if C.get('dump_canvas'): Image.fromarray((np.clip(fr,0,1)*255+0.5).astype(np.uint8)).save(C['dump_canvas']+f'_{i}.png')
  # grain (matches plate)
  fr=np.clip(fr+rng.normal(0,0.009,(WH//2,WW//2,1)).repeat(2,0).repeat(2,1).astype(np.float32),0,1)
  # camera
  if i<WIDE:
    z=1+0.02*(i/WIDE); cw,ch=WW/z,WH/z; cx,cy=WW/2+(C['mcu'][0]*K-WW/2)*0.08*(i/WIDE),WH/2
  else:
    u=(i-WIDE)/(N-WIDE); u=u*u*(3-2*u); z=1+C.get('push',0.03)*u; cw,ch=1920/z,1080/z; cx,cy=C['mcu'][0]*K,C['mcu'][1]*K-C.get('rise',30)*u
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
