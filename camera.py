"""Compose world tracks, local reactions and screen transforms before Entry export."""
import math
from bisect import bisect_right
from bounce import events,check

def ease(k,t):
    q=1-t
    return {'linear':t,'out':math.sin(math.pi*t/2),'in':t*t,'smooth':.5-.5*math.cos(math.pi*t),
      'sine_in':1-math.cos(math.pi*t/2),'cubic_in':t**3,'cubic_out':1-q**3,
      'circ_in':1-math.sqrt(max(0,1-t*t)),'circ_out':math.sqrt(max(0,1-q*q)),
      'back_out':1+q*q*(1.7-2.7*q),'elastic_out':1-q**3*math.cos(3*math.pi*t)}[k]

def camera_keys(d,curves):
    base=dict(x=0,y=0,zoom=1,rotation=0,cx=0,cy=0)
    out=[]
    for k in d.get('camera',[]):
        check(not set(k)-set(base)-{'t','ease'},'unknown camera key')
        t=k['t'];e=k.get('ease','smooth')
        check(0<=t<=d['duration'] and (not out or t>out[-1]['t']) and e in curves,'camera time/ease')
        base.update({a:k[a] for a in base if a in k})
        check(all(math.isfinite(x) for x in base.values()) and base['zoom']>0,'camera values or zoom')
        out.append(dict(base,t=t,ease=e))
    if not out or out[0]['t']>0:out.insert(0,dict(t=0,x=0,y=0,cx=0,cy=0,zoom=1,rotation=0,ease='linear'))
    return out

def sample(keys,t,fields):
    i=bisect_right(keys,t,key=lambda k:k['t'])-1
    a=keys[i]
    if i==len(keys)-1:return [a[k] for k in fields]
    b=keys[i+1];p=ease(b['ease'],(t-a['t'])/(b['t']-a['t']))
    v=[a[k]+(b[k]-a[k])*p for k in fields]
    if b.get('arc'):
        th=math.radians(b['arc']);m=.5/math.tan(th/2)
        center=(complex(a['x'],a['y'])+complex(b['x'],b['y']))/2+1j*m*complex(b['x']-a['x'],b['y']-a['y'])
        z=center+(complex(a['x'],a['y'])-center)*complex(math.cos(th*p),math.sin(th*p))
        v[:2]=[z.real,z.imag]
    return v

def world(keys,local,t):
    x,y,s,r,alpha=sample(keys,t,('x','y','scale','rotation','alpha'))
    for a,b,kind,v,g in local:
        if a<t<b:
            u=(t-a)/(b-a);p=4*g*u*(1-u)
            x+=v.get('dx',0)*p;y+=v.get('dy',0)*p
            s*=1+v.get('amount',0)*p;r+=v.get('degrees',0)*p
    return x,y,s,r,alpha

def compose(track,keys,end,cam,hits,rig=None):
    start=keys[0]['t']
    local=list(events(track.get('bounces',[]),index=track.get('_index',0)))
    check(all(a>=start-1e-7 and b<=end+1e-7 for a,b,*_ in local),'local bounce outside visibility')
    if track.get('fixed'):cam=hits=[]
    def at(t):
        x,y,s,r,alpha=world(keys,local,t)
        if rig and cam:
            dx,dy,z,angle,sx,sy=rig.pose(t)
            par=track.get('parallax',1)
            dx=dx*par+sx;dy=dy*par+sy;cx=cy=0
        elif cam:
            dx,dy,z,angle,cx,cy=sample(cam,t,('x','y','zoom','rotation','cx','cy'))
        if cam:
            check(z>0,'camera overshoot caused nonpositive zoom')
            th=math.radians(angle)
            w=complex(x-cx,y-cy)*z*complex(math.cos(th),-math.sin(th))
            x,y=cx+dx+w.real,cy+dy+w.imag;s*=z;r+=angle
        for a,b,_,v,g in hits:
            if a<t<b:
                u=(t-a)/(b-a);p=4*g*u*(1-u);z=p*v.get('zoom',0)
                x+=p*v.get('dx',0)+z*(x-v.get('cx',0))
                y+=p*v.get('dy',0)+z*(y-v.get('cy',0));s*=1+z
        check(s>0,'nonpositive scale in composite')
        return dict(t=t,x=x,y=y,scale=s,rotation=r,alpha=min(100,max(0,alpha)),ease='linear',arc=0)
    cuts={start,end}
    if rig and cam:cuts.update(t for t in rig.cuts if start<t<end)
    cuts.update(k['t'] for k in keys+cam if start<k['t']<end)
    cuts.update(t for a,b,*_ in local+hits for t in (a,b) if start<t<end)
    out=[at(start)]
    def split(a,b):
        dt=b['t']-a['t']
        if dt>.043:
            for u in (.25,.5,.75):
                mid=at(a['t']+dt*u)
                if any(abs(mid[k]-a[k]-(b[k]-a[k])*u)>tol for k,tol in zip(('x','y','scale','rotation','alpha'),(.65,.65,.006,.45,.7))):
                    half=at(a['t']+dt/2);split(a,half);split(half,b);return
        out.append(b)
    for t in sorted(cuts)[1:]:
        if t-out[-1]['t']>1e-7:split(out[-1],at(t))
    return out
