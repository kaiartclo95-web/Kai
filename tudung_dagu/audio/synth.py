import numpy as np, wave
SR=48000; DUR=86.5; N=int(SR*DUR); rng=np.random.default_rng(5)
def write(fn,x):
    x=np.clip(x,-1,1); st=np.stack([x,x],1) if x.ndim==1 else x
    with wave.open(fn,'wb') as w: w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((st*32767).astype('<i2').tobytes())
def band(x,lo,hi):
    X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/SR); X*=((f>lo)&(f<hi)); return np.fft.irfft(X,len(x))
def add(buf,t,s,g=1.0):
    i=int(t*SR); s=s[:max(0,N-i)]; buf[i:i+len(s)]+=s*g
sfx=np.zeros(N)
def boom(d=1.6):
    t=np.arange(int(d*SR))/SR; f=55*np.exp(-t*1.2)+30; ph=2*np.pi*np.cumsum(f)/SR
    return np.sin(ph)*np.exp(-t*2.6)+band(rng.standard_normal(len(t)),60,900)*np.exp(-t*25)*0.5
def whoosh(d=0.7,lo=300,hi=5000):
    n=int(d*SR); t=np.arange(n)/SR; x=np.zeros(n); seg=n//8
    for k in range(8):
        c=lo+(hi-lo)*np.sin(np.pi*(k+.5)/8)**2; s=band(rng.standard_normal(seg*2),c*0.5,c*1.5)
        win=np.hanning(seg*2); a=k*seg; x[a:a+seg*2][:len(s[:n-a])]+= (s*win)[:n-a]
    env=np.sin(np.pi*t/d)**2; return x*env/ (np.abs(x).max()+1e-9)
def tick(): t=np.arange(int(0.08*SR))/SR; return np.sin(2*np.pi*2400*t)*np.exp(-t*60)
def ping(f=1760,d=1.4):
    t=np.arange(int(d*SR))/SR; return sum(np.sin(2*np.pi*f*m*t)*a for m,a in [(1,1),(2.01,.35),(3.02,.15)])*np.exp(-t*3)/1.5
def riser(d=2.2):
    n=int(d*SR); t=np.arange(n)/SR; f=200+1800*(t/d)**2; s=np.sin(2*np.pi*np.cumsum(f)/SR)*0.3+band(rng.standard_normal(n),1500,8000)*0.6
    return s*(t/d)**2
def pop(): t=np.arange(int(0.25*SR))/SR; f=500*np.exp(-t*12)+180; return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*14)
add(sfx,0.0,boom(),0.9)
for t0 in [4.45,12.15,30.15,39.55,45.15,50.45,61.05,70.15,77.55]: add(sfx,t0-0.3,whoosh(),0.32)
for t0 in [21.2,37.35,64.7]: add(sfx,t0,whoosh(1.4,150,1800),0.35)   # fabric movement
for t0 in [14.3,25.0,57.9]: add(sfx,t0,whoosh(0.3,1500,7000),0.22)   # strike swish
add(sfx,7.5,tick(),0.35); add(sfx,51.1,tick(),0.25); add(sfx,52.35,tick(),0.3)
add(sfx,15.6,ping(1568),0.16); add(sfx,26.9,ping(1760),0.2); add(sfx,78.06,ping(1318),0.18); add(sfx,80.47,ping(1760),0.14)
add(sfx,41.45,riser(),0.22); add(sfx,43.63,boom(1.2),0.6)
add(sfx,59.93,pop(),0.5)
for t0 in [70.71,71.9,73.22]: add(sfx,t0,pop(),0.35)
add(sfx,17.0,tick(),0.2); add(sfx,17.6,tick(),0.2); add(sfx,18.22,tick(),0.2)
write('sfx.wav',sfx*0.9)
# music: warm pad + soft arpeggio, A minor -> F -> C -> G, 4 s per chord
t=np.arange(N)/SR; mus=np.zeros(N)
chords=[[57,60,64],[53,57,60],[48,52,55],[55,59,62]]
mf=lambda m:440*2**((m-69)/12)
cl=4.0
for i in range(int(DUR/cl)+1):
    ch=chords[i%4]; a=int(i*cl*SR); b=min(N,int((i+1)*cl*SR+SR)); tt=np.arange(b-a)/SR
    env=np.minimum(1,tt/1.2)*np.minimum(1,np.maximum(0,(cl+1-tt))/1.0)
    for m in ch+[ch[0]-12]:
        for det in (-0.12,0.12): mus[a:b]+=np.sin(2*np.pi*mf(m+det/1)*tt)*env*0.05
    # arpeggio 8th notes at 120bpm (0.25s)
    for j in range(16):
        n0=a+int(j*0.25*SR); ln=int(0.5*SR); 
        if n0+ln>N: break
        tn=np.arange(ln)/SR; m=(ch+[ch[0]+12])[j%4]+12
        mus[n0:n0+ln]+=np.sin(2*np.pi*mf(m)*tn)*np.exp(-tn*7)*0.035
sub=np.sin(2*np.pi*mf(33)*t)*0.0
fade=np.minimum(1,t/0.5)*np.clip((DUR-0.3-t)/2.5,0,1)
# swell lift at the revelation section & ending
write('music.wav',mus*fade*0.9)
print('ok')
