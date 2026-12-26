import json, math
from pathlib import Path
from tempfile import TemporaryDirectory
import bounce, camera
from harness import build, inspect
from runtime import benchmark

def test_math():
    for k in camera.COMBINATIONS:
        values=[camera.ease(k,i/100) for i in range(101)]
        assert all(map(math.isfinite,values))
        assert abs(values[0])<1e-8 and abs(values[-1]-1)<1e-8
        if k.endswith(('inout','outin')):
            assert abs(values[50]-.5)<1e-8
    v=dict(model='spring',count=2,decay=.4)
    r=lambda u:bounce.response(v,1,u)
    assert r(0)==r(1)==0 and r(.125)>0>r(.375)
    assert abs(r(.625)/r(.125)-.4)<1e-7
    for bad in [dict(decay=1),dict(duration=.05),dict(model='typo')]:
        try:list(bounce.events([dict(v,kind='position',dy=3,t=0,**bad)]))
        except ValueError:continue
        raise AssertionError(bad)

def test_entry():
    with TemporaryDirectory() as tmp:
        p=str(Path(tmp)/'spring.ent')
        f=str(Path(tmp)/'report.json')
        print(build('examples/spring.json',p),flush=True)
        assert not inspect(p)['issues']
        names=['Marker','Lock','SPRING / 1 S']
        benchmark(p,4,1,f,names)
        run=json.loads(Path(f).read_text(encoding='utf8'))['runs'][0]
        assert not run['errors'] and not run['missed']
        def trace(name):
            oid=next(o['id'] for o in run['onset'] if o['name']==name)
            return run['transform_trace'][oid]
        assert all(row[1:]==trace('Lock')[0][1:] for row in trace('Lock'))
        data=trace('Marker')
        for row in data+trace(names[2]):
            assert all(map(math.isfinite,row)) and row[3]>0
        def sample(t):
            row=min(data,key=lambda x:abs(x[0]-t))
            assert abs(row[0]-t)<.1
            return row
        def check(t,x,y,angle):
            row=sample(t)
            print(row)
            assert math.hypot(row[1]-x,row[2]-y)<2 and abs(row[4]-angle)<1
        print(sample(.54),sample(.84))
        def residual(t):
            row=sample(t)
            return (row[4]-30*camera.ease("cubic_inout",row[0]/1.6)+180)%360-180
        assert residual(.54)>15 and residual(.84)<-9
        assert sample(.54)[3]>1.3*data[0][3]
        check(1.7,12+72*(math.cos(math.pi/6)-.5),-8-72*(math.cos(math.pi/6)+.5),30)
        check(3.85,60,-60,0)
        assert abs(sample(3.85)[3]-data[0][3])<.01

if __name__=='__main__':
    test_math()
    test_entry()
