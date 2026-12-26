"""Compile timed parabolic impacts into shared native Entry functions."""
import math
MASK={'position':'xy','scale':'s','direction':'r','camera':'xys'}
def check(ok,msg):
    if not ok: raise ValueError(msg)

def events(items, camera=False, index=0):
    for v in items:
        kind='camera' if camera else v['kind']
        check(kind in MASK and (kind!='camera' or camera),'use camera_bounces for camera')
        allowed={'t','duration','count','decay'} | (set() if camera else {'kind','stagger'}) | {
          'position':{'dx','dy'},'scale':{'amount'},'direction':{'degrees'},
          'camera':{'dx','dy','zoom','cx','cy'}}[kind]
        check(not set(v)-allowed,'unexpected bounce parameter '+str(set(v)-allowed))
        check(all(type(x) in (int,float) and math.isfinite(x) for k,x in v.items() if k!='kind'),'finite bounce parameters required')
        start=v['t']+index*v.get('stagger',0)
        n=v.get('count',3); d=v.get('duration',.8); decay=v.get('decay',.45)
        check(type(n)==int and 1<=n<=8 and 0<decay<=1 and start>=0 and d>0,'invalid bounce timing/count/decay')
        check(v.get('zoom',0)>-1 and v.get('amount',0)>-1,'nonpositive peak scale')
        check(any(v.get(k,0) for k in ('dx','dy','amount','degrees','zoom')),'missing bounce amplitude')
        weights=[decay**(i/2) for i in range(n)]
        check(d*weights[-1]/sum(weights)>=.05,'increase duration or reduce count for 50 ms minimum hop')
        for i,w in enumerate(weights):
            a=start+d*sum(weights[:i])/sum(weights)
            b=start+d*sum(weights[:i+1])/sum(weights)
            yield (round(a,7),round(b,7),kind,v,decay**i)

def pulse(c,base,event):
    a,b,kind,v,g=event
    mask=MASK[kind];fid='kb'+kind
    if fid not in c.funcs:
        def arg(i):return c.b('stringParam_'+fid+str(i))
        def t():return c.b('get_func_variable',fid+'_t',None)
        raw=c.calc(c.calc(c.clock(),'MINUS',arg(0)),'DIVIDE',c.calc(arg(1),'MINUS',arg(0)))
        p=c.calc(c.calc(c.num(4),'MULTI',t()),'MULTI',c.calc(c.num(1),'MINUS',t()))
        loop=[c.b('set_func_variable',fid+'_t',raw,None),c.b('set_func_variable',fid+'_p',p,None)]
        def value(k):
            i=2+2*mask.index(k)
            return c.calc(arg(i),'PLUS',c.calc(arg(i+1),'MULTI',c.b('get_func_variable',fid+'_p',None)))
        loop+=c.apply(mask,value)
        body=[c.b('wait_until_true',c.after(arg(0)),None),c.b('repeat_while_true',c.after(arg(1)),'until',None,body=loop)]
        body+=c.apply(mask,lambda k:arg(2+2*mask.index(k)))
        c.label(fid,['바운스 '+{'position':'좌표','direction':'방향','scale':'크기','camera':'카메라'}[kind]+' 시작','끝']+[s for k in mask for s in (k+' 기준',k+' 변화')],body,['t','p'])
    z=v.get('zoom',0)
    delta={'x':v.get('dx',0)+z*(base['x']-v.get('cx',0)),
           'y':v.get('dy',0)+z*(base['y']-v.get('cy',0)),
           's':base['s']*(z+v.get('amount',0)),'r':v.get('degrees',0)}
    return c.call(fid,a,b,*[x for k in mask for x in (base[k],delta[k]*g)])

def compile_track(c,track,keys,end,tr,curves,camera):
    queue=list(events(track.get('bounces',[]),index=track.get('_index',0)))
    if not track.get('fixed',False):
        queue.extend(e for e in camera if e[0]<end and e[1]>keys[0]['t'])
    queue.sort(key=lambda e:e[0]);out=[];j=0
    for i,key in enumerate(keys):
        base=tr(key);nextkey=keys[i+1] if i+1<len(keys) else None
        stop=nextkey['t'] if nextkey else end
        moving=nextkey and tr(nextkey)!=base
        cursor=key['t']
        while j<len(queue) and queue[j][0]<stop-1e-7:
            event=queue[j]
            check(not moving and event[0]>=cursor-1e-7 and event[1]<=stop+1e-7,
                  f"{track['name']} at {event[0]}s: bounce needs a non-overlapping hold interval")
            out.append(pulse(c,base,event));cursor=event[1];j+=1
        if nextkey and (moving or cursor<stop-1e-7):
            out.append(c.ease(base,tr(nextkey),key['t'],stop,curves.index(nextkey['ease']),nextkey['arc']))
    check(j==len(queue),track['name']+': bounce outside visible interval')
    return out


def needs_composition(track, keys, end, camera):
    """Use the native pulse on holds. Compose only overlapping transforms."""
    queue=list(events(track.get('bounces', []), index=track.get('_index',0)))
    if not track.get('fixed'):
        queue.extend(e for e in camera if e[0]<end and e[1]>keys[0]['t'])
    cursor=keys[0]['t']
    i=0
    for a,b,*_ in sorted(queue,key=lambda e:e[0]):
        if a<cursor-1e-7 or b>end+1e-7:
            return True
        while i+1<len(keys) and keys[i+1]['t']<=a+1e-7:
            i+=1
        if i+1<len(keys):
            left,right=keys[i:i+2]
            if b>right['t']+1e-7 or any(left[k]!=right[k] for k in ('x','y','scale','rotation','alpha')):
                return True
        cursor=b
    return False
