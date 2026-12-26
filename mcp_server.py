"""Stdio MCP server. Dependencies and the EntryJS runner are shared with the CLI."""
import os,sys,json,pathlib,traceback
from harness import build,inspect
if hasattr(sys.stdout,"reconfigure"):sys.stdout.reconfigure(encoding="utf-8")
ROOT=pathlib.Path(os.environ.get('ENTRY_WORKSPACE',os.getcwd())).resolve()
def path(s):
    p=(ROOT/s).resolve()
    if not p.is_relative_to(ROOT):raise ValueError('path must stay within ENTRY_WORKSPACE: '+str(ROOT))
    return p
def obj(props,required):return {'type':'object','properties':props,'required':required,'additionalProperties':False}
S={'type':'string'}
NUM={'type':'number','minimum':0.1,'maximum':120}
TOOLS=[
 dict(name='entry_build_typography',description='See examples/spring.json for v0.7. Use model spring in bounces or camera_bounces, count cycles and decay per cycle. Ease names combine sine/quad/cubic/quart/quint/circ/back/elastic/bounce with _in/_out/_inout/_outin. Use shots [{mode:follow or fit,targets,start,end,blend,padding,bottom,max_zoom}], shakes [{t,duration,hz,dx,dy}], track parallax, fixed HUD. See examples/focus.json. Use camera keys t,x,y,zoom,rotation,cx,cy,ease for simultaneous camera and local motion. Supports object and text bounces (position, scale, direction) and global camera_bounces. See examples/bounce.json. Compile motion-plan JSON into a native .ent with individual letter sprites and reusable timer/ease functions. Audio is optional and must come from a supplied local file. Paths relative to ENTRY_WORKSPACE.',inputSchema=obj({'plan':S,'output':S},['plan','output'])),
 dict(name='entry_inspect_project',description='Inspect a local .ent for object count, functions, block distribution, missing assets and undefined functions.',inputSchema=obj({'project':S},['project'])),
 dict(name='entry_benchmark_project',description='Run the project in local official EntryJS minimize player and measure clock/declared onset vs audio position, engine tick and Canvas update gaps; output JSON. Does not identify actual vocal timings.',inputSchema=obj({'project':S,'seconds':NUM,'runs':{'type':'integer','minimum':1,'maximum':5,'default':2},'output':S,'trace_names':{'type':'array','items':S,'maxItems':8}},['project','seconds','output'])),
 dict(name='entry_align_vocals',description='Estimate word-level singing timestamps from a user-supplied local audio file and supplied lyrics text file. Downloads speech model on first use if needed. Unmatched words are not guessed. CPU inference may take minutes.',inputSchema=obj({'audio':S,'lyrics':S,'output':S,'start':{'type':'number','minimum':0},'end':{'type':'number','minimum':0},'model':{'type':'string','enum':['tiny','base','small','medium','large-v3','tiny.en','base.en','small.en','medium.en'],'default':'small'},'language':{'type':'string','default':'en'}},['audio','lyrics','output'])),
 dict(name='entry_apply_vocal_timing',description='Apply vocal JSON to text_groups with explicit zero-based vocal_word_start. Missing or low-confidence timing causes an error. Output plan must be beside input plan.',inputSchema=obj({'plan':S,'timing':S,'output':S,'allow_review':{'type':'boolean','default':False}},['plan','timing','output'])),
 dict(name='entry_reference_catalog',description='Return verified public artist research, representative links, evidence levels, and production lessons. Does not fetch music.',inputSchema=obj({},[])),
 dict(name='entry_analyze_reference',description='Analyze a user-supplied local .ent or project.json for object, block, function, timer, motion, signal and clone metrics. No asset extraction or playback.',inputSchema=obj({'project':S,'output':S},['project','output'])),
 dict(name='entry_workspace'  ,description='Return local workspace root and motion plan format guidance.',inputSchema=obj({},[]))
]
def call(name,a):
    if name=='entry_build_typography':
        pp=path(a['plan']);out=path(a['output'])
        # Restrict all assets referenced by a project plan to the workspace.
        plan=json.loads(pp.read_text(encoding='utf-8'))
        for ref in [plan.get('audio')]+[x.get('image') for x in plan.get('objects',[])]+[x.get('font') for x in plan.get('text_groups',[])]:
            if ref and not (pp.parent/ref).resolve().is_relative_to(ROOT):raise ValueError('asset outside workspace')
        if out.exists():raise FileExistsError('choose an unused output filename')
        return build(pp,out)
    if name=='entry_inspect_project':return inspect(path(a['project']))
    if name=='entry_benchmark_project':
        from runtime import benchmark
        out=path(a['output'])
        if out.exists():raise FileExistsError('choose an unused report filename')
        return benchmark(path(a['project']),a['seconds'],a.get('runs',2),out,a.get('trace_names',[]))
    if name=='entry_align_vocals':
        from vocal import align
        out=path(a['output'])
        if out.exists():raise FileExistsError('choose an unused output filename')
        model=a.get('model','small')
        if model not in ('tiny','base','small','medium','large-v3','tiny.en','base.en','small.en','medium.en'):raise ValueError('unsupported model')
        return align(path(a['audio']),path(a['lyrics']).read_text(encoding='utf-8-sig'),a.get('start',0),a.get('end'),model,a.get('language','en'),out)
    if name=='entry_apply_vocal_timing':
        from vocal import apply
        return apply(path(a['plan']),path(a['timing']),path(a['output']),a.get('allow_review',False))
    if name=='entry_reference_catalog':
        from reference import catalog
        return catalog()
    if name=='entry_analyze_reference':
        from reference import analyze
        report=analyze(path(a['project']))
        out=path(a['output']);out.parent.mkdir(parents=True,exist_ok=True)
        with out.open('x',encoding='utf-8') as f:json.dump(report,f,ensure_ascii=False,indent=2)
        return {k:report[k] for k in ("objects","functions","blocks","block_groups")} | {"report":str(out),"call_edges":len(report["insights"]["call_graph"]),"unresolved":report["insights"]["unresolved"]}
    if name=='entry_workspace':return {'workspace':str(ROOT),'example':str(pathlib.Path(__file__).parent/'examples/demo.json'),'spring_example':str(pathlib.Path(__file__).parent/'examples/spring.json'),'focus_example':str(pathlib.Path(__file__).parent/'examples/focus.json'),'bounce_example':str(pathlib.Path(__file__).parent/'examples/bounce.json'),'modes':['design','motion','hybrid'],'plan':'mode, duration, shots, shakes, per-track parallax, camera [{t,x,y,zoom,rotation,cx,cy,ease}], compose_motion, groups [{name,start}], objects [{name,image or color/size,group,layer,keys:[{t,x,y,scale,rotation,alpha,ease,arc}],end}], text_groups [{text,height,group,start,stagger,transition,motion,entry_arc,after,word_starts,vocal_word_start,end,x,y,color,font}], optional local audio and audio_start/audio_end'}
    raise ValueError('unknown tool')
def send(msg):print(json.dumps(msg,ensure_ascii=False,separators=(',',':')),flush=True)
for line in sys.stdin:
    try:m=json.loads(line)
    except json.JSONDecodeError:continue
    if 'id' not in m:continue
    ident=m['id'];method=m.get('method');p=m.get('params',{})
    try:
        if method=='initialize':
            requested=p.get('protocolVersion','2024-11-05');r={'protocolVersion':requested if requested in ('2024-11-05','2025-03-26','2025-06-18','2025-11-25') else '2024-11-05','capabilities':{'tools':{'listChanged':False}},'serverInfo':{'name':'entry-typography-harness','version':'0.7.0'}}
        elif method=='ping':r={}
        elif method=='tools/list':r={'tools':TOOLS}
        elif method=='tools/call':
            try:result=call(p['name'],p.get('arguments',{}));r={'content':[{'type':'text','text':json.dumps(result,ensure_ascii=False,indent=2)}]}
            except Exception as e:r={'isError':True,'content':[{'type':'text','text':str(e)}]}
        else:
            send({'jsonrpc':'2.0','id':ident,'error':{'code':-32601,'message':'Method not found'}});continue
        send({'jsonrpc':'2.0','id':ident,'result':r})
    except Exception as e:send({'jsonrpc':'2.0','id':ident,'error':{'code':-32603,'message':str(e)}})
