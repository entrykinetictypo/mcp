"""Analyze user-supplied Entry metadata/code only. Never extract or play its media."""
import argparse, collections, json, pathlib
from harness import read_project
from insights import analyze_graph
ROOT=pathlib.Path(__file__).resolve().parent

def analyze(file):
    file=pathlib.Path(file)
    p,_=read_project(file) if file.suffix.lower()=='.ent' else (json.loads(file.read_text(encoding='utf-8-sig')),None)
    if not isinstance(p,dict) or not isinstance(p.get('objects'),list):raise ValueError('Entry project.json with objects list required')
    counts=collections.Counter();byobject=[];byfunction=[]
    def count_code(v,c):
        if isinstance(v,list):
            for x in v:count_code(x,c)
        elif isinstance(v,dict):
            # Traverse only block content, never asset or external fields.
            if isinstance(v.get('type'),str):c[v['type']]+=1
            for k in ('params','statements','contents','blocks'):count_code(v.get(k),c)
        elif isinstance(v,str) and v[:1] in ('[','{'):
            try:x=json.loads(v)
            except ValueError:return
            if isinstance(x,(list,dict)):count_code(x,c)
    def record(code):
        c=collections.Counter();count_code(code,c);counts.update(c);return c
    for o in p.get('objects',[]):
        c=record(o.get('script',[]));byobject.append({'name':o.get('name',''),'blocks':sum(c.values()),'function_calls':sum(n for k,n in c.items() if k.startswith('func_')),'pictures':len(o.get('sprite',{}).get('pictures',[])),'sounds':len(o.get('sprite',{}).get('sounds',[]))})
    function_data=p.get('functions',[])
    if isinstance(function_data,dict):function_data=list(function_data.values())
    for f in function_data:
        c=record(f.get('content',[]));byfunction.append({'id':f.get('id'),'blocks':sum(c.values()),'local_variables':len(f.get('localVariables') or []),'block_types':dict(c.most_common(15))})
    groups={
        'timer':lambda k:'timer' in k or 'wait_until' in k or 'sleep' in k,
        'motion':lambda k:any(t in k for t in ('locate_','move_','rotate_','direction','scale_size','change_size','move_direction')),
        'appearance':lambda k:any(t in k for t in ('effect','show','hide','picture','text','font')),
        'loops':lambda k:'repeat' in k,
        'signals':lambda k:'message' in k,
        'clones':lambda k:'clone' in k,
        'function_calls':lambda k:k.startswith('func_'),
        'trig_or_math':lambda k:k=='calc_operation',
    }
    return {'insights':analyze_graph(p,function_data),'file':file.name,'objects':len(byobject),'scenes':len(p.get('scenes',[])),'functions':len(byfunction),'variables':len(p.get('variables',[])),'signals_defined':len(p.get('messages',[])),'blocks':sum(counts.values()),'block_groups':{k:sum(n for b,n in counts.items() if test(b)) for k,test in groups.items()},'block_types':dict(counts.most_common()),'objects_detail':byobject,'function_detail':byfunction,'notes':['Block counts are static syntax counts, not execution cost.','Report includes names and function labels. No media extracted.','Counts alone cannot determine typography category or visual quality.']}
def catalog():
    return json.loads((ROOT/'REFERENCE_CATALOG.json').read_text(encoding='utf-8'))
if __name__=='__main__':
    a=argparse.ArgumentParser();sub=a.add_subparsers(dest='cmd',required=True);p=sub.add_parser('analyze');p.add_argument('file');p.add_argument('--output');sub.add_parser('catalog');v=a.parse_args();r=analyze(v.file) if v.cmd=='analyze' else catalog()
    t=json.dumps(r,ensure_ascii=False,indent=2)
    if getattr(v,'output',None):
        with open(v.output,'x',encoding='utf-8') as f:f.write(t)
    print(t)
