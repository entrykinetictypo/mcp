import json
from harness import build,inspect
from runtime import benchmark
d=dict(name='Overlap',mode='motion',duration=2,camera_bounces=[dict(t=.3,duration=.6,count=1,dx=20)],objects=[
 dict(name='Move',size=[20,20],keys=[dict(t=0),dict(t=1,x=100,ease='linear')],bounces=[dict(t=.3,duration=.6,count=1,kind='position',dy=50)]),
 dict(name='Late',size=[20,20],keys=[dict(t=.6)]),
 dict(name='Fixed',size=[20,20],fixed=True,keys=[dict(t=0)])])
if __name__=='__main__':
 from tempfile import TemporaryDirectory
 from pathlib import Path
 with TemporaryDirectory() as root:
    p=Path(root)/'plan.json';p.write_text(json.dumps(d))
    out=str(p.with_suffix('.ent'));build(str(p),out);assert not inspect(out)['issues']
    f=str(p.with_suffix('.report.json'));benchmark(out,2,1,f,['Move','Late','Fixed'])
    r=json.load(open(f))['runs'][0];assert not r['errors'] and not r['missed']
    for name,x,y in [('Move',80,50),('Late',20,0),('Fixed',0,0)]:
        oid=next(o['id'] for o in r['onset'] if o['name']==name)
        a=r['transform_trace'][oid];print(name,min(a,key=lambda v:abs(v[0]-.6)),a[-1])
        assert any(abs(v[0]-.6)<.12 and abs(v[1]-x)<10 and abs(v[2]-y)<7 for v in a)
        assert abs(a[-1][1]-(100 if name=='Move' else 0))<.1 and abs(a[-1][2])<.1
