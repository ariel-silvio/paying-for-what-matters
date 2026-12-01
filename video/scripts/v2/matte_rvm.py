import onnxruntime as ort, numpy as np, subprocess, sys
from PIL import Image
src,outdir=sys.argv[1],sys.argv[2]; W,H=1920,1080
s=ort.InferenceSession(sys.argv[3]); rec=[np.zeros([1,1,1,1],np.float32)]*4; ds=np.array([0.25],np.float32)
p=subprocess.Popen(['ffmpeg','-v','error','-i',src,'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
i=0
while True:
  b=p.stdout.read(W*H*3)
  if len(b)<W*H*3: break
  x=np.frombuffer(b,np.uint8).reshape(H,W,3).astype(np.float32)/255
  fgr,pha,*rec=s.run(None,{'src':x.transpose(2,0,1)[None],'r1i':rec[0],'r2i':rec[1],'r3i':rec[2],'r4i':rec[3],'downsample_ratio':ds})
  rgba=np.concatenate([fgr[0].transpose(1,2,0),pha[0].transpose(1,2,0)],2)
  Image.fromarray((np.clip(rgba,0,1)*255).astype(np.uint8),'RGBA').save(f'{outdir}/{i:04d}.png',compress_level=1); i+=1
print('frames',i)
