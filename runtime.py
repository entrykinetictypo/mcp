"""Run real EntryJS in its minimize player, using local assets only."""
import argparse, functools, http.server, json, os, pathlib, statistics, tarfile, tempfile, threading, time
from harness import read_project, need
ROOT=pathlib.Path(__file__).resolve().parent
def quant(v,p):
    if not v:return None
    s=sorted(v);return round(s[min(len(s)-1,int((len(s)-1)*p))],3)
def benchmark(project,seconds,runs,out,trace_names=()):
    from playwright.sync_api import sync_playwright
    need(0<seconds<=120 and 1<=runs<=5,'seconds 0..120, runs 1..5')
    p,_=read_project(project)
    need(len(trace_names)<=8,'trace up to eight objects')
    trace_ids=[o['id'] for o in p['objects'] if o['name'] in trace_names]
    need(len(trace_ids)<=8 and len(trace_ids)==len(set(trace_names)),'trace names must match unique objects')
    runtime=pathlib.Path(os.environ.get('ENTRY_ENGINE_DIR',ROOT/'node_modules/@entrylabs/entry')).resolve()
    deps=pathlib.Path(os.environ.get('ENTRY_NODE_MODULES',ROOT/'node_modules')).resolve()
    need((runtime/'dist/entry.js').is_file(),'run npm install first')
    with tempfile.TemporaryDirectory(prefix='entry-test-') as folder:
        root=pathlib.Path(folder)
        with tarfile.open(project) as archive:
            for m in archive:
                target=(root/m.name).resolve()
                need(target.is_relative_to(root) and (m.isfile() or m.isdir()),'unsafe archive entry')
                if m.isdir():target.mkdir(parents=True,exist_ok=True)
                else:target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(archive.extractfile(m).read())
        # Map fixed local URLs to installed dependencies; no external page or resource fetch.
        class Handler(http.server.SimpleHTTPRequestHandler):
            def __init__(self,*a,**kw):super().__init__(*a,directory=folder,**kw)
            def translate_path(self,url):
                path=super().translate_path(url);relative=pathlib.Path(path).relative_to(root)
                parts=relative.parts
                if parts and parts[0] in ('engine','deps'):
                    base=runtime if parts[0]=='engine' else deps
                    return str(base.joinpath(*parts[1:]))
                return path
            def log_message(self,*args):pass
        server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        js=['engine/extern/lang/ko','deps/createjs/builds/createjs-2015.05.21.min','deps/lodash/lodash.min','deps/jquery/dist/jquery.min','deps/jquery-ui-dist/jquery-ui.min','deps/velocity-animate/velocity.min','deps/codemirror/lib/codemirror']+['engine/extern/util/'+n for n in ['filbert','CanvasInput','ndgmr.Collision','handle','bignumber.min','static']]+['engine/dist/entry']
        html='''<!doctype html><meta charset=utf-8><script>
window.EntryTool=new Proxy({},{get:()=>class{on(){return this}hide(){}destroy(){}}});window.EntryVideoLegacy={};window.EntrySoundEditor={renderSoundEditor:()=>({})};window.EntryPaint={};window.EntryLms={}
</script><link rel=stylesheet href="/engine/dist/entry.css"><style>#entryCanvasWrapper{position:fixed!important;top:0!important;left:0!important;width:640px!important;height:360px!important}#entryCanvas{width:640px!important;height:360px!important}</style><div id="workspace" style="width:900px;height:650px"></div>'''+''.join('<script src="/'+x+'.js"></script>' for x in js)+'''<script>
async function load(){const project=await(await fetch('/temp/project.json')).json();Entry.creationChangedEvent=new Entry.Event(window);Entry.init(document.getElementById('workspace'),{libDir:'',entryDir:'/engine',type:'minimize',textCodingEnable:false});Entry.loadProject(project)}
</script>'''
        (root/'index.html').write_text(html,encoding='utf-8')
        results=[]
        try:
            with sync_playwright() as pw:
                opts=dict(args=['--no-sandbox','--autoplay-policy=no-user-gesture-required','--disable-dev-shm-usage'])
                if os.environ.get('CHROMIUM_PATH'):opts['executable_path']=os.environ['CHROMIUM_PATH']
                browser=pw.chromium.launch(**opts)
                try:
                    for ri in range(runs):
                        page=browser.new_page(viewport={'width':900,'height':650});errors=[]
                        page.on('pageerror',lambda e:errors.append(str(e)))
                        base=f'http://127.0.0.1:{server.server_port}'
                        page.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base+'/') or route.request.url.startswith(('blob:','data:')) else route.abort())
                        page.goto(base+'/index.html',wait_until='domcontentloaded');page.evaluate('load()')
                        page.wait_for_function('Entry.container.getCurrentObjects().length===%d'%len(p['objects']),timeout=30000)
                        page.wait_for_timeout(1300)
                        page.evaluate('''(traceIds)=>{
const obs=Entry.container.getCurrentObjects(),stage=Entry.stage,draw=stage.updateForce.bind(stage),old=Entry.Utils.playSound
window.obs={draws:[],ticks:[],vis:{},last:{},sound:null,finished:null,soundtime:null,trace:{},traceLast:{}};const d=window.obs,t0=performance.now(),tm=()=>performance.now()-t0
Entry.Utils.playSound=function(...args){let v=old.apply(this,args);d.sound=v;d.soundtime=tm();v.on('complete',()=>d.finished=tm());return v}
stage.updateForce=function(...a){let t=tm(),r=draw(...a),timer=Entry.engine.projectTimer.getValue(),audio=d.sound?.position??null;d.draws.push([t,timer,audio]);for(const o of obs){if(o.entity.getVisible()){if(!(o.id in d.vis))d.vis[o.id]=[t,timer,audio];d.last[o.id]=[o.entity.getX(),o.entity.getY(),o.entity.getSize(),o.entity.getRotation()];if(traceIds.includes(o.id)&&(d.traceLast[o.id]===undefined||timer-d.traceLast[o.id]>=.095)){(d.trace[o.id]??=[]).push([timer,...d.last[o.id]]);d.traceLast[o.id]=timer}}}return r}
const tick=obs[0].script.tick.bind(obs[0].script);obs[0].script.tick=function(...args){d.ticks.push(tm());return tick(...args)}
Entry.engine.toggleRun()
}''',trace_ids)
                        page.wait_for_timeout(round((seconds+.4)*1000));raw=page.evaluate('''()=>{let d=window.obs;return {draws:d.draws,ticks:d.ticks,vis:d.vis,last:d.last,trace:d.trace,soundtime:d.soundtime,finished:d.finished,play:d.sound?.playState??null}}''')
                        # Visibility relative to expected wait time, incl. hand-authored projects.
                        timings=[];missed=[]
                        for o in p['objects']:
                            s=json.loads(o['script'])
                            expected=None
                            for b in s[0][1:]:
                                if b['type']=='func_kwait':expected=float(b['params'][0]['params'][0]);break
                                if b['type']=='wait_until_true':
                                    try:expected=float(b['params'][0]['params'][2]['params'][0])
                                    except (KeyError,TypeError,ValueError,IndexError):pass
                                    break
                                if b['type']=='show':expected=0;break
                            if expected is None or expected>=seconds or o['id']=='master':continue
                            v=raw['vis'].get(o['id'])
                            if v is None:missed.append(o['name']);continue
                            timings.append(dict(id=o['id'],name=o['name'],scheduled_s=expected,engine_error_ms=round(v[1]*1000-expected*1000,1),audio_error_ms=None if v[2] is None else round(v[2]-expected*1000,1)))
                        start=raw['soundtime'] or 0
                        # Render calls measure visible update cadence, not display refresh; idle intervals may be intentional.
                        draws=[x[0] for x in raw['draws'] if start<=x[0]<start+seconds*1000]
                        ticks=[x for x in raw['ticks'] if start<=x<start+seconds*1000]
                        def perf(a):
                            v=[b-a for a,b in zip(a,a[1:])]
                            return dict(count=len(a),updates_per_second=round(len(a)/seconds,2),p95_gap_ms=quant(v,.95),max_gap_ms=max(v,default=None),gaps_over_50ms=sum(x>=50 for x in v))
                        report=dict(run=ri+1,errors=errors,visible_objects=len(raw['vis']),missed=missed,sound_state=raw['play'],sound_completed=raw['finished'] is not None,engine=perf(ticks),canvas=perf(draws),onset=timings,last_visible_transform=raw['last'],transform_trace=raw['trace'])
                        results.append(report);page.close()
                finally:browser.close()
        finally:server.shutdown();server.server_close()
    result=dict(project=str(pathlib.Path(project).resolve()),engine_version=json.loads((runtime/'package.json').read_text())['version'],seconds=seconds,notes=['Actual EntryJS minimize player with headless Chromium and local assets. Editor UI is not loaded.','Audio position versus declared onset only; no automatic vocal/word alignment.','Canvas update gaps may include deliberate static periods. Engine tick gaps are a separate metric.'],runs=results)
    pathlib.Path(out).parent.mkdir(parents=True,exist_ok=True);pathlib.Path(out).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    return dict(report=str(pathlib.Path(out).resolve()),engine_version=result['engine_version'],runs=[{k:v for k,v in r.items() if k not in ('onset','last_visible_transform','transform_trace')} for r in results])
