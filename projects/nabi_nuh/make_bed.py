# Synthesised ambience/music bed for the Nabi Nuh video (no third-party audio).
import numpy as np, soundfile as sf, sys
SR=44100; D=64.4; N=int(SR*D); t=np.arange(N)/SR; rng=np.random.default_rng(7)
def lp(x,fc):
    a=np.exp(-2*np.pi*fc/SR); y=np.empty_like(x); s=0.0
    # vectorised one-pole via scipy-free recursion
    from scipy.signal import lfilter
    return lfilter([1-a],[1,-a],x)
def hp(x,fc): return x-lp(x,fc)
def env(pts):
    xs=[p[0] for p in pts]; ys=[p[1] for p in pts]; return np.interp(t,xs,ys)
white=rng.standard_normal(N)
rain=hp(lp(white,6000),500); rain/=np.abs(rain).max()
rain_env=env([(0,1),(8.0,1),(8.6,.06),(27.3,.06),(30.2,.25),(31.6,1),(49.6,1),(51.5,0),(D,0)])
brown=lp(np.cumsum(white)*0.02,180); brown-=lp(brown,20); brown/=np.abs(brown).max()
wind_env=env([(0,1),(8.0,1),(8.6,.2),(27.3,.2),(31,1),(45,1.3),(48,1.3),(49.6,.8),(52,.1),(D,.05)])
bed=0.35*rain*rain_env+0.55*brown*wind_env
# thunder
for tt,g in [(0.15,1),(3.88,.9),(30.4,1),(43.6,.7),(44.9,1),(47.25,.9)]:
    i=int(tt*SR); L=int(3.2*SR); seg=lp(rng.standard_normal(L),260)*np.exp(-np.arange(L)/SR/0.9)
    seg+=0.5*hp(rng.standard_normal(L),1500)*np.exp(-np.arange(L)/SR/0.08)
    seg/=np.abs(seg).max(); e=min(N,i+L); bed[i:e]+=1.1*g*seg[:e-i]
# sub impacts
for tt,g in [(44.86,1),(48.0,.9),(8.24,.5)]:
    i=int(tt*SR); L=int(1.8*SR); tl=np.arange(L)/SR; f=60*np.exp(-tl*0.6)+30
    seg=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tl/0.55); e=min(N,i+L); bed[i:e]+=1.3*g*seg[:e-i]
# wave whoosh
i0,i1=int(45.0*SR),int(47.3*SR); L=i1-i0; tl=np.linspace(0,1,L)
w=rng.standard_normal(L); w=lp(w,300)*(1-tl**2)+lp(w,4300)*tl**2; bed[i0:i1]+=0.9*w/np.abs(w).max()*np.sin(np.pi*tl)**.6
# water gush from earth
i0=int(28.8*SR); L=int(3.5*SR); tl=np.arange(L)/SR; g=hp(lp(rng.standard_normal(L),2500),300); g*=np.minimum(tl/0.3,1)*np.exp(-np.maximum(tl-1.5,0)/1.2)
bed[i0:i0+L]+=0.5*g/np.abs(g).max()
# hammering while building
for tt in np.arange(21.1,23.9,0.46):
    i=int(tt*SR); L=int(0.12*SR); tl=np.arange(L)/SR; k=lp(rng.standard_normal(L),1400)*np.exp(-tl/0.025)+np.sin(2*np.pi*190*tl)*np.exp(-tl/0.04)
    bed[i:i+L]+=0.45*k/np.abs(k).max()
# pad: D minor then F major (hope) after the flood
def pad(freqs):
    x=np.zeros(N)
    for k,f in enumerate(freqs):
        for h,a in [(1,1),(2,.35),(3,.15)]:
            x+=a*np.sin(2*np.pi*f*h*t*(1+0.0015*k)+k)
    x*=0.75+0.25*np.sin(2*np.pi*0.18*t)
    return lp(x,1200)/len(freqs)
dm=pad([73.42,110.0,146.83,174.61]); fm=pad([87.31,130.81,174.61,220.0,261.63])
music=dm*env([(0,.8),(8.2,.8),(11,1),(27,1.1),(49.6,1.1),(51.5,0),(D,0)])+fm*env([(0,0),(49.6,0),(51.5,1.2),(63.8,1.2),(D,0)])
bed=bed*0.55+music*0.45
bed*=env([(0,1),(63.8,1),(D,0)])
bed/=np.abs(bed).max()*1.12
sf.write(sys.argv[1],bed.astype(np.float32),SR)
