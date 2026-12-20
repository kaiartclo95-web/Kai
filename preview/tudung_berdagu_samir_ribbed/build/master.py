import json,subprocess
cuts=[(2.48,2.77),(6.37,6.50),(9.80,9.90),(13.17,13.30),(18.20,18.69)]
TEMPO=1.07; LEAD=0.10; DUR=21.629
keeps=[];p=0
for a,b in cuts: keeps.append((p,a)); p=b
keeps.append((p,DUR))
f=''.join(f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS[k{i}];" for i,(a,b) in enumerate(keeps))
f+=''.join(f"[k{i}]" for i in range(len(keeps)))+f"concat=n={len(keeps)}:v=0:a=1[c];"
chain=("[c]atempo=%s,highpass=f=80,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3500:t=q:w=1.2:g=2.5,"
 "deesser=i=0.4,acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=3,"
 "adelay=%d:all=1,apad=whole_dur=20"%(TEMPO,int(LEAD*1000)))
f+=chain+"[pre]"
subprocess.run(["ffmpeg","-y","-v","error","-i","vo_raw.mp3","-filter_complex",f,"-map","[pre]","-ar","48000","-t","20","pre.wav"],check=True)
# loudnorm 2-pass
r=subprocess.run(["ffmpeg","-hide_banner","-i","pre.wav","-af","loudnorm=I=-14:TP=-1.5:LRA=7:print_format=json","-f","null","-"],capture_output=True,text=True).stderr
m=json.loads(r[r.rfind('{'):r.rfind('}')+1])
ln=f"loudnorm=I=-14:TP=-1.5:LRA=7:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,alimiter=limit=0.84:level=false"
subprocess.run(["ffmpeg","-y","-v","error","-i","pre.wav","-af",ln,"-ar","48000","-t","20","vo_master.wav"],check=True)
def mp(t):
    removed=sum(min(b,max(a,t))-a for a,b in cuts if t>a)
    return LEAD+(t-removed)/TEMPO
w=json.load(open('words.json'))
out=[(x,round(mp(s),3),round(mp(e),3)) for x,s,e in w if not x.startswith('[') and not x.endswith(']')]
json.dump(out,open('words_master.json','w'),indent=0)
print(out[0],out[-1])
