import cv2,numpy as np,json
S='/tmp/claude-0/s/629195953684/scratchpad/src/'
def load(i):
    cap=cv2.VideoCapture(S+f'shot{i}.mp4');fr=[]
    while True:
        ok,f=cap.read()
        if not ok:break
        fr.append(cv2.cvtColor(f,cv2.COLOR_BGR2GRAY))
    return fr
feats={'rose_chin':(1,184,(255,705)),'rose_samir':(1,184,(212,430)),'navy_tex':(3,92,(500,980)),'nude_tex':(0,20,(350,950)),'peach_tex':(4,184,(420,1000))}
lk=dict(winSize=(41,41),maxLevel=4,criteria=(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,30,0.01))
cache={};out={}
for name,(shot,n0,pt) in feats.items():
    fr=cache.setdefault(shot,load(shot));N=len(fr)
    tr=[None]*N;tr[n0]=np.array(pt,np.float32)
    for rng in (range(n0+1,N),range(n0-1,-1,-1)):
        prev=n0
        for n in rng:
            p,st,err=cv2.calcOpticalFlowPyrLK(fr[prev],fr[n],tr[prev].reshape(1,1,2),None,**lk)
            tr[n]=p.reshape(2) if st[0][0] else tr[prev]; prev=n
    a=np.array(tr);out[name]=a.round(1).tolist()
    print(name,N,a[0],a[N//2],a[-1])
json.dump(out,open('tracks.json','w'))
