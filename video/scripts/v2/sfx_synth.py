import numpy as np, wave, sys
sr=48000
def save(fn,x):
    x=x/np.max(np.abs(x))*0.7; d=(x*32767).astype(np.int16)
    w=wave.open(fn,'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(d.tobytes()); w.close()
rng=np.random.default_rng(3)
def hit(dur,partials,amp_noise,noise_dec,body=None):
    t=np.arange(int(sr*dur))/sr; x=np.zeros_like(t)
    for f,a,dec in partials: x+=a*np.sin(2*np.pi*f*t+rng.uniform(0,6))*np.exp(-t/dec)
    n=rng.normal(0,1,len(t))*np.exp(-t/noise_dec)*amp_noise
    n=np.convolve(n,np.ones(6)/6,'same'); x+=n
    if body: f,a,dec=body; x+=a*np.sin(2*np.pi*f*t)*np.exp(-t/dec)
    x*=np.minimum(1,t/0.0015); return x
# porcelain cup on saucer: bright inharmonic ring + soft thud, then a tiny second settle
c=hit(0.9,[(2480,1,0.16),(4130,0.6,0.11),(5870,0.35,0.07),(7650,0.2,0.05)],0.5,0.006,(170,0.6,0.05))
c2=hit(0.5,[(2480,1,0.1),(4130,0.5,0.07)],0.4,0.004)*0.25
out=np.zeros(int(sr*1.0)); out[:len(c)]+=c; o=int(sr*0.085); out[o:o+len(c2)]+=c2[:len(out)-o]
save(sys.argv[1]+'/sfx_cup_clink.wav',out)
# pen laid on leather: muted low tap + small click
p=hit(0.35,[(900,0.25,0.02),(1900,0.12,0.012)],0.9,0.004,(140,1.0,0.04))
p2=hit(0.25,[(1100,0.2,0.015)],0.6,0.003,(160,0.6,0.03))*0.45
out=np.zeros(int(sr*0.5)); out[:len(p)]+=p; o=int(sr*0.06); out[o:o+len(p2)]+=p2
save(sys.argv[1]+'/sfx_pen_tap.wav',out)
