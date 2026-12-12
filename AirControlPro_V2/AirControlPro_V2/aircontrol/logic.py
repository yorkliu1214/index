import math

def distance(a,b): return math.dist(a,b)
def ratio(points): return distance(points[4],points[8])/max(distance(points[0],points[9]),1e-6)
def clamp(x): return max(0.,min(1.,x))
def map_cursor(p): return tuple(clamp((v-.15)/.7) for v in p[:2])
class Gesture:
    def __init__(self): self.reset()
    def reset(self): self.position=None; self.pinched=False; self.last_click=-100
    def update(self,points,now):
        if not points: self.position=None; self.pinched=True; return None,False,0.
        r=ratio(points); target=map_cursor(points[8]); self.position=target if self.position is None else tuple(.25*b+.75*a for a,b in zip(self.position,target))
        click=False
        if not self.pinched and r<.28:
            self.pinched=True
            if now-self.last_click>=.45: click=True; self.last_click=now
        elif self.pinched and r>.42: self.pinched=False
        return self.position,click,r
