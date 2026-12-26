"""World-space camera cues resolved at compile time."""
from functools import lru_cache
from math import sin,cos,pi,radians,ceil,isfinite
from PIL import Image
from bounce import events,check,spring_cuts
from camera import sample,world

class Rig:
    def __init__(self,d,tracks,folder,keyframes,cam):
        self.cam=cam
        self.cuts=set()
        self.cues=[]
        self.shakes=d.get('shakes',[])
        for tr in tracks:
            p=tr.get('parallax',1)
            check(isfinite(p) and 0<=p<=4,'parallax range 0..4')
        last=0
        for q in d.get('shots',[]):
            mode=q['mode'];names=q['targets']
            check(mode in ('follow','fit') and isinstance(names,list) and names,'expected follow or fit with targets')
            a,b=q['start'],q['end'];fade=q.get('blend',min(.3,(b-a)/2))
            check(last<=a<b<=d['duration'] and 0<fade<=(b-a)/2,'invalid shot times or overlap')
            last=b
            pad=q.get('padding',24);bottom=q.get('bottom',0)
            check(0<=pad<134 and 0<=bottom<268-2*pad and q.get('max_zoom',3)>0,'invalid shot bounds')
            self.cuts.update((a,a+fade,b-fade,b))
            targets=[]
            for name in names:
                matches=[t for t in tracks if name in (t['name'],t.get('_title'))]
                check(matches and isinstance(name,str) and name,'unknown camera target '+str(name))
                for tr in matches:
                    check(not tr.get('fixed') and tr.get('parallax',1)==1,'target must have parallax 1 and move with camera')
                    keys,end=keyframes(tr,d['duration'])
                    check(keys[0]['t']<=a+1e-7 and end>=b-1e-7,'target must exist throughout shot: '+tr['name'])
                    if '_image' in tr:w,h=[v/2 for v in tr['_image'].size]
                    elif 'image' in tr:
                        with Image.open(folder/tr['image']) as im:w,h=[v/2 for v in im.size]
                    else:w,h=tr.get('size',[480,270])
                    hits=list(events(tr.get('bounces',[]),index=tr.get('_index',0)))
                    self.cuts.update(spring_cuts(hits,0,d['duration']))
                    targets.append((keys,hits,w,h))
                    self.cuts.update(k['t'] for k in keys if a<k['t']<b)
                    self.cuts.update(t for x,y,*_ in hits for t in (x,y) if a<t<b)
            self.cues.append((a,b,fade,targets,q))
        for s in self.shakes:
            t=s['t'];length=s['duration'];hz=s.get('hz',6)
            check(0<=t and 0<length and t+length<=d['duration']+1e-7 and 0<hz<=12,'invalid shake interval/frequency')
            n=ceil(length*hz*4)
            self.cuts.update(t+length*i/n for i in range(n+1))
        self.pose=lru_cache(maxsize=8192)(self._pose)

    def _pose(self,t):
        dx,dy,z,angle,cx,cy=sample(self.cam,t,('x','y','zoom','rotation','cx','cy'))
        th=radians(angle);c=cos(th);s=sin(th)
        dx+=cx-z*(cx*c+cy*s);dy+=cy-z*(cy*c-cx*s)
        for a,b,fade,targets,q in self.cues:
            if not a<=t<=b:continue
            u=min(1,(t-a)/fade,(b-t)/fade) if fade else 1
            u=u*u*(3-2*u)
            left=low=float('inf');right=high=-left
            for keys,hits,w,h in targets:
                x,y,size,r,_=world(keys,hits,t)
                X=x*c+y*s;Y=y*c-x*s
                ca=abs(cos(radians(r+angle)));sa=abs(sin(radians(r+angle)))
                W=(ca*w+sa*h)*size/2;H=(sa*w+ca*h)*size/2
                left=min(left,X-W);right=max(right,X+W);low=min(low,Y-H);high=max(high,Y+H)
            pad=q.get('padding',24);bottom=q.get('bottom',0)
            zoom=z
            if q['mode']=='fit':
                zoom=min((478-2*pad)/(right-left),(268-2*pad-bottom)/(high-low),q.get('max_zoom',3))
            dx+=u*(q.get('x',0)-zoom*(left+right)/2-dx)
            dy+=u*(bottom/2+q.get('y',0)-zoom*(low+high)/2-dy)
            z+=u*(zoom-z)
            break
        sx=sy=0
        for v in self.shakes:
            dt=t-v['t'];length=v['duration']
            if 0<dt<length:
                phase=2*pi*dt*v.get('hz',6);strength=(1-dt/length)**2
                sx+=strength*v.get('dx',5)*sin(phase)
                sy+=strength*v.get('dy',3)*sin(phase*.79)
        return dx,dy,z,angle,sx,sy
