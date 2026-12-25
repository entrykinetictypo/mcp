"""Static project analysis. No evaluation of project content."""
import collections,json

def analyze_graph(p,functions):
    warnings=[];edges=collections.Counter();signals=collections.defaultdict(lambda:dict(send=[],receive=[]))
    formulas=collections.Counter();timeline=[];labels={};patterns=collections.Counter();tracks=[]
    def walk(x):
        if isinstance(x,list):
            for v in x: yield from walk(v)
        elif isinstance(x,dict):
            if isinstance(x.get('type'),str):yield x
            for k in ('params','statements','contents','blocks'):yield from walk(x.get(k))
    def script(v,owner):
        if isinstance(v,str):
            try:v=json.loads(v)
            except ValueError:warnings.append('Unreadable script '+owner);return []
        return v
    def num(v):
        if isinstance(v,dict) and v.get('type')=='number':
            try:return float(v['params'][0])
            except (ValueError,TypeError,IndexError,KeyError):pass
    def expr(v,depth=0):
        if not isinstance(v,dict) or depth>6:return '?'
        k=v.get('type','');a=v.get('params') or []
        if k=='number':return str(num(v))
        if k=='get_project_timer_value':return 'timer'
        if k.startswith('stringParam_'):return 'arg'
        if k=='get_func_variable':return 'local'
        if k=='calc_basic' and len(a)>=3:return '('+expr(a[0],depth+1)+' '+str(a[1])+' '+expr(a[2],depth+1)+')'
        if k=='calc_operation' and len(a)>=4:return str(a[3])+'('+expr(a[1],depth+1)+')'
        return k
    data=[]
    for f in functions:
        i=str(f.get('id'));v=script(f.get('content',[]),i)
        labels[i]=' '.join(str(b['params'][0]) for b in walk(v) if b['type']=='function_field_label' and b.get('params'))[:180]
        data.append(('function:'+i,v))
    for i,o in enumerate(p['objects']):
        owner='object:'+str(o.get('id',i));v=script(o.get('script',[]),owner);data.append((owner,v))
        tracks.append(dict(owner=owner,name=o.get('name'),scene=o.get('scene'),stacks=len(v) if isinstance(v,list) else None))
    for owner,v in data:
        seq=[]
        for b in walk(v):
            k=b['type'];a=b.get('params') or []
            if k.startswith('func_'):
                fid=k[5:];edges[owner,fid]+=1;seq.append(fid)
                if fid in labels and (fid=='kwait' or fid.startswith(('ke','kc','kb'))) and a and num(a[0]) is not None and labels[fid].startswith(('wait until','ease ','카메라 합성','바운스 ')):
                    timeline.append(dict(owner=owner,kind=labels[fid],start=num(a[0]),end=num(a[1]) if len(a)>1 else None))
            if k=='boolean_basic_operator' and len(a)>=3:
                for j in (0,2):
                    if isinstance(a[j],dict) and a[j].get('type')=='get_project_timer_value' and num(a[2-j]) is not None:
                        timeline.append(dict(owner=owner,kind='timer comparison',start=num(a[2-j])))
            if k in ('calc_basic','calc_operation'):formulas[expr(b)]+=1
            if 'message_cast' in k:
                for m in a:
                    if isinstance(m,str):signals[m]['receive' if k.startswith('when') else 'send'].append(owner)
        patterns.update(zip(seq,seq[1:]))
    inbound=collections.Counter()
    for (_,target),n in edges.items():inbound[target]+=n
    return dict(function_labels=labels,call_graph=[dict(caller=a,callee=b,count=n) for (a,b),n in edges.most_common()],
      unresolved=sorted(set(inbound)-set(labels)),no_incoming_calls=sorted(set(labels)-set(inbound)),
      signals=dict(signals),time_hints=sorted(timeline,key=lambda x:x['start']),
      math_patterns=formulas.most_common(40),common_call_pairs=patterns.most_common(20),
      tracks=tracks,warnings=warnings,interpretation='Static references only. Pairs follow tree traversal. Timer comparisons and known harness calls are hints, not observed playback.')
