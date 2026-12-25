from harness import build,inspect
from runtime import benchmark
import json
p='examples/focus.ent';f='examples/focus-report.json'
print(build('examples/focus.json',p),flush=True)
assert not inspect(p)['issues']
names=['GO / 1 G','GO / 2 O','WIDE / 4 E','Near','Far','Lock','FOCUS / 1 F']
print(benchmark(p,6,1,f,names),flush=True)
r=json.load(open(f))['runs'][0]
assert not r['errors'] and not r['missed']
def trace(i):
    oid=next(x['id'] for x in r['onset'] if x['name']==names[i])
    return r['transform_trace'][oid]
def sample(i,t):return min(trace(i),key=lambda x:abs(x[0]-t))
for t in [1.2,1.5,1.65,1.76,2.4,4,5.2]:
    print(t,[tuple(round(x,2) for x in sample(i,t)[1:3]) for i in range(5)])
assert all(len({tuple(x[1:]) for x in trace(i) if x[0]>.5})==1 for i in (5,6))
assert abs(sample(3,1.25)[1]-5*sample(4,1.25)[1])<2
assert abs(sample(3,1.25)[1])>20
assert abs(sample(0,1.2)[1]-sample(0,1.5)[1])<5
assert max(abs(x[2]) for x in trace(0) if 1.6<x[0]<2.1)>1
assert all(abs(x[1])<208 for i in [0,1,2] for x in trace(i) if 4<x[0]<5.35)
