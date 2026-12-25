import json
from harness import build,inspect
from runtime import benchmark
p='examples/camera.ent'
print(build('examples/camera.json',p),flush=True)
assert not inspect(p)['issues']
f='examples/camera-report.json'
print(benchmark(p,4,1,f,['Marker','CAMERA 05 / 1 C','SHIFT / 1 S']))
r=json.load(open(f))['runs'][0]
assert not r['errors'] and not r['missed']
def trace(n):
 return r['transform_trace'][next(x['id'] for x in r['onset'] if x['name']==n)]
m=trace('Marker')
peak=min(m,key=lambda x:abs(x[0]-2))
print(peak,m[-1])
assert abs(peak[1]-30)<10 and abs(peak[2]+69)<10 and abs(peak[4]-60)<6
assert abs(peak[3]/m[0][3]-2.1)<.16
assert len(set(tuple(v[1:]) for v in trace('CAMERA 05 / 1 C') if v[0]>.5))==1
