import math,json
from pathlib import Path

class Filter:
    def __init__(self): self.reset()
    def reset(self): self.x=None; self.p=1.; self.s=None
    def update(self,z,alpha=.25):
        if self.x is None: self.x=self.s=tuple(z); return self.s
        speed=math.dist(z,self.x); self.p+=.002+speed*.2; k=self.p/(self.p+.015); self.p*=1-k
        self.x=tuple(a+k*(b-a) for a,b in zip(self.x,z)); a=min(1.,alpha+speed*3)
        self.s=tuple(u+a*(v-u) for u,v in zip(self.s,self.x)); return self.s

def features(p):
    scale=max(math.dist(p[0],p[9]),1e-6)
    return [(v-p[0][j])/scale for q in p for j,v in enumerate(q[:2])]

def gesture_name(p):
    if not p: return 'NONE'
    if math.dist(p[4],p[8])/max(math.dist(p[0],p[9]),1e-6)<.28: return 'PINCH'
    n=sum(math.dist(p[i],p[0])>math.dist(p[i-2],p[0])*1.15 for i in (8,12,16,20))
    return {0:'FIST',1:'POINT',2:'TWO',3:'THREE',4:'OPEN PALM'}[n]

class Classifier:
    def __init__(self,path='gestures.json'):
        self.path=Path(path); self.samples=json.loads(self.path.read_text(encoding='utf8')) if self.path.exists() else []
    def add(self,label,p):
        if not label.strip() or len(p)!=21: raise ValueError('需要名稱與單手')
        self.samples.append([label.strip(),features(p)]); self.path.write_text(json.dumps(self.samples,ensure_ascii=False),encoding='utf8')
    def predict(self,p):
        if not p or not self.samples:return '—'
        f=features(p); d,label=min((math.dist(f,x),l) for l,x in self.samples); return label if d<1.5 else 'UNKNOWN'

class Pinch:
    def __init__(self): self.reset()
    def reset(self): self.ready=False; self.down=False
    def update(self,r,low,high):
        if r>high:
            was=self.down; self.ready=True; self.down=False; return 'release' if was else ''
        if self.ready and not self.down and r<low:
            self.down=True; return 'press'
        return ''
