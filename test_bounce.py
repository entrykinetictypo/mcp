from harness import build,inspect
from runtime import benchmark
import json
p='examples/bounce.ent'
print(build('examples/bounce.json',p),flush=True)
assert not inspect(p)['issues']
names=['Dot','POP / 1 P','UP / 1 U','REBOUND / 1 R','Line']
f='examples/bounce-report.json'
print(benchmark(p,5,1,f,names))
r=json.load(open(f))['runs'][0]
assert not r['errors'] and not r['missed']
def samples(name,a,b):
    oid=next(x['id'] for x in r['onset'] if x['name']==name)
    return [x for x in r['transform_trace'][oid] if a<x[0]<b]
for name in names:
    print(name,[tuple(round(y,2) for y in x) for x in samples(name,0,5)[::4]])
assert max(x[2] for x in samples('Dot',.3,1.7))>35
assert max(x[3] for x in samples(names[1],.45,1.65))>1.2*samples(names[1],2,3)[0][3]
assert max(x[4] for x in samples(names[2],1.6,2.8))>28
assert max(x[1] for x in samples('Line',3,4.5))>7
assert min(x[1] for x in samples('Dot',3,4.5))<-185
for name in names:
    assert all(abs(a-b)<1e-6 for a,b in zip(samples(name,2.85,3)[-1][1:],samples(name,4.6,5)[-1][1:]))
assert len({tuple(x[1:]) for x in samples(names[3],.5,5)})==1
