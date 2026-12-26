"""Build native Entry projects from editable motion plans; no frame-image playback."""
from media_path import ffmpeg
import argparse, io, json, math, pathlib, re, tarfile, uuid, collections, sys
from PIL import Image, ImageDraw, ImageFont
import bounce, camera as lens, rig
P=pathlib.Path
CURVES=("linear","out","in","smooth","sine_in","cubic_in","cubic_out","circ_in","circ_out","back_out","elastic_out")
NATIVE_CURVES=CURVES
CURVES+=tuple(k for k in lens.COMBINATIONS if k not in NATIVE_CURVES)
def dump(v): return json.dumps(v,ensure_ascii=False,separators=(',',':'))
def need(x,msg):
    if not x: raise ValueError(msg)
def finite(v): return isinstance(v,(int,float)) and math.isfinite(v)
class Compiler:
    def __init__(self): self.n=0; self.funcs={}; self.messages=[]
    def b(self,kind,*params,body=None):
        self.n+=1
        return dict(id=f'b{self.n:07x}',type=kind,x=0,y=0,params=list(params),statements=[body] if body is not None else [],movable=None,deletable=1,emphasized=False,readOnly=None)
    def num(self,x): return self.b('number',str(round(x,7)))
    def clock(self): return self.b('get_project_timer_value',None,None)
    def cmp(self,a,op,b):return self.b('boolean_basic_operator',a,op,b)
    def after(self,t):return self.cmp(self.clock(),'GREATER_OR_EQUAL',t)
    def calc(self,a,op,b):return self.b('calc_basic',a,op,b)
    def label(self,id,labels,body,locals=()):
        tail=None
        for i,label in reversed(list(enumerate(labels))):
            tail=self.b('function_field_label',label,self.b('function_field_string',self.b('stringParam_'+id+str(i)),tail))
        head=self.b('function_create',tail,None,body=body);head.update(x=45,y=45,copyable=False)
        self.funcs[id]=dict(id=id,type='normal',localVariables=[dict(id=id+'_'+k,name=k,value=0) for k in locals],useLocalVariables=bool(locals),content=dump([[head]]))
    def wait_func(self):
        if 'kwait' not in self.funcs:self.label('kwait',['wait until'],[self.b('wait_until_true',self.after(self.b('stringParam_kwait0')),None)])
    def call(self,id,*v):return self.b('func_'+id,*[self.num(x) for x in v],None)
    def wait(self,t):self.wait_func();return self.call('kwait',t)
    def apply(self,mask,values):
        out=[]
        if 'x' in mask or 'y' in mask:out.append(self.b('locate_xy',values('x'),values('y'),None))
        for key,kind in [('s','set_scale_size'),('r','rotate_absolute'),('a','change_effect_amount')]:
            if key in mask:out.append(self.b(kind,*(['transparency'] if key=='a' else []),values(key),None))
        return out
    def ease(self,A,Z,t0,t1,curve,arc=0):
        changed=''.join(k for k in 'xysra' if A[k]!=Z[k])
        if not changed:
            need(not arc,"arc requires distinct start/end positions")
            return self.wait(t1)
        mask=('xy' if 'x' in changed or 'y' in changed else '')+''.join(k for k in 'sra' if k in changed)
        need(not arc or "xy" in mask,"arc requires distinct start/end positions")
        # Overshooting progress is permitted for coordinates or rotation, not transparency/size.
        need(curve not in (9,10) or not any(k in mask for k in 'sa'),"back/elastic require constant scale and transparency; use separate track or non-overshooting ease")
        arc_args=[]
        if arc:
            dx=Z['x']-A['x'];dy=Z['y']-A['y'];cot=1/math.tan(math.radians(arc)/2)
            arc_args=[(A['x']+Z['x'])/2-dy*cot/2,(A['y']+Z['y'])/2+dx*cot/2,arc]
        id=('kc' if getattr(self,'composite',False) else 'ke')+mask+str(curve)+('arc' if arc else '');keys=list(mask)
        if id not in self.funcs:
            def arg(i):return self.b('stringParam_'+id+str(i))
            def local(k):return self.b('get_func_variable',id+'_'+k,None)
            def op(a,k):return self.b('calc_operation',None,a,None,k)
            def plus(a,b):return self.calc(a,'PLUS',b)
            def minus(a,b):return self.calc(a,'MINUS',b)
            def mul(a,b):return self.calc(a,'MULTI',b)
            def sq(a):return op(a,'square')
            def t():return local('t')
            def q():return minus(self.num(1),t())
            raw=self.calc(minus(self.clock(),arg(0)),'DIVIDE',minus(arg(1),arg(0)))
            loop=[self.b('set_func_variable',id+'_t',raw,None)]
            # General mathematical easing formulas, implemented independently.
            if curve==0:progress=t()
            elif curve==1:progress=op(mul(t(),self.num(90)),'sin')
            elif curve==2:progress=sq(t())
            elif curve==3:progress=minus(self.num(.5),mul(self.num(.5),op(mul(t(),self.num(180)),'cos')))
            elif curve==4:progress=minus(self.num(1),op(mul(t(),self.num(90)),'cos'))
            elif curve==5:progress=mul(sq(t()),t())
            elif curve==6:progress=minus(self.num(1),mul(sq(q()),q()))
            elif curve==7:progress=minus(self.num(1),op(minus(self.num(1),sq(t())),'root'))
            elif curve==8:progress=op(minus(self.num(1),sq(q())),'root')
            elif curve==9:progress=plus(self.num(1),mul(sq(q()),minus(self.num(1.7),mul(self.num(2.7),q()))))
            else:progress=minus(self.num(1),mul(mul(sq(q()),q()),op(mul(self.num(540),t()),'cos')))
            loop.append(self.b('set_func_variable',id+'_p',progress,None))
            extra=2+2*len(keys)
            if arc:
                def angle():return mul(arg(extra+2),local('p'))
                loop.extend([self.b('set_func_variable',id+'_co',op(angle(),'cos'),None),self.b('set_func_variable',id+'_si',op(angle(),'sin'),None)])
            def value(k):
                i=keys.index(k)*2+2
                if arc and k in 'xy':
                    def vx():return minus(arg(keys.index('x')*2+2),arg(extra))
                    def vy():return minus(arg(keys.index('y')*2+2),arg(extra+1))
                    if k=='x':return plus(arg(extra),minus(mul(vx(),local('co')),mul(vy(),local('si'))))
                    return plus(arg(extra+1),plus(mul(vx(),local('si')),mul(vy(),local('co'))))
                return plus(arg(i),mul(minus(arg(i+1),arg(i)),local('p')))
            loop+=self.apply(mask,value)
            body=[self.b('repeat_while_true',self.after(arg(1)),'until',None,body=loop)]
            body+=self.apply(mask,lambda k:arg(keys.index(k)*2+3))
            labels=[('카메라 합성 ' if getattr(self,'composite',False) else 'ease ')+CURVES[curve]+(' arc' if arc else '')+' start','end']+[s for k in keys for s in (k+' from',k+' to')]
            if arc:labels+=['center x','center y','sweep deg']
            self.label(id,labels,body,['t','p']+(['co','si'] if arc else []))
        return self.call(id,t0,t1,*[v for k in keys for v in (A[k],Z[k])],*arc_args)

def png(im):
    b=io.BytesIO();im.save(b,'PNG',optimize=True);return b.getvalue()
def font_for(p,size):
    if p:return ImageFont.truetype(str(p),size)
    for f in ['DejaVuSans-Bold.ttf','Arial.ttf','arialbd.ttf','C:/Windows/Fonts/arialbd.ttf','/System/Library/Fonts/Supplemental/Arial Bold.ttf']:
        try:return ImageFont.truetype(f,size)
        except OSError:pass
    return ImageFont.load_default(size=size)
def glyph(c,font,color,h):
    box=font.getbbox(c);im=Image.new('RGBA',(max(1,box[2]-box[0]),max(1,box[3]-box[1])));ImageDraw.Draw(im).text((-box[0],-box[1]),c,font=font,fill=color)
    im=im.crop(im.getbbox() or (0,0,1,1));return im.resize((max(1,round(im.width*h/im.height)),h),Image.Resampling.LANCZOS)
def keyframes(track,duration):
    ks=track['keys'];need(isinstance(ks,list) and ks,'keys required')
    last=-1;prev=dict(x=0,y=0,scale=1,rotation=0,alpha=0);out=[]
    for k in ks:
        t=k['t'];need(finite(t) and 0<=t<=duration and t>last,'key times must strictly increase and be within duration')
        for a in prev:
            if a in k:need(finite(k[a]),f'invalid {a}');prev[a]=k[a]
        need(prev['scale']>0 and 0<=prev['alpha']<=100,'scale > 0 and transparency 0..100 required')
        need(k.get('ease','out') in CURVES,'unknown ease')
        arc=k.get('arc',0);need(finite(arc) and (arc==0 or 5<=abs(arc)<=270),'arc must be 0 or signed 5..270 degrees')
        out.append(dict(t=t,**prev,ease=k.get('ease','out'),arc=arc));last=t
    end=track.get('end',duration);need(finite(end) and last<=end<=duration,'invalid end');return out,end
def build(planpath,output):
    pp=P(planpath).resolve();d=json.loads(pp.read_text(encoding='utf-8'));duration=d['duration'];need(finite(duration) and 0<duration<=120,'duration 0..120 seconds')
    need(d.get('mode','design') in ('design','motion','hybrid'),'invalid typography mode')
    c=Compiler();assets={};objs=[];groupstarts={};groups={}
    # Coordinates are native Entry coordinates (center origin, positive y upwards).
    for i,g in enumerate(d.get('groups',[])):
        name=g['name'];t=g['start'];need(name not in groups and finite(t) and 0<=t<duration,'invalid group')
        mid='msg'+str(i);groups[name]=(mid,t);groupstarts.setdefault(t,[]).append(mid);c.messages.append(dict(id=mid,name=name))
    camkeys=lens.camera_keys(d,CURVES)
    camera=list(bounce.events(d.get('camera_bounces',[]),True))
    need(all(e[1]<=duration+1e-7 for e in camera),'camera outside project')
    tracks=list(d.get('objects',[]))
    for group in d.get('text_groups',[]):
        text=group['text'];height=group['height'];need(finite(height) and 0<height<=240,'invalid height')
        f=font_for(pp.parent/group['font'] if group.get('font') else None,256); color=group.get('color','#ffffff')
        ims=[];offset=0;word_index=-1;within=0;new_word=True
        word_starts=group.get("word_starts")
        if word_starts is not None:need(len(word_starts)==len(text.split()) and all(finite(t) for t in word_starts) and word_starts==sorted(word_starts),"invalid word_starts")
        for ch in text:
            if ch.isspace():offset+=height*.35;new_word=True;continue
            if new_word:word_index+=1;within=0;new_word=False
            im=glyph(ch,f,color,round(height*2));w=im.width/2
            ims.append((ch,im,offset+w/2,word_index,within));within+=1;offset+=w+group.get('spacing',height*.07)
        for i,(ch,im,x,wi,within) in enumerate(ims):
            stagger=group.get("stagger",.025)
            t=group["start"]+i*stagger if word_starts is None else word_starts[wi]+within*stagger
            if word_starts is not None and wi+1<len(word_starts):t=min(t,max(word_starts[wi],word_starts[wi+1]-.001))
            settle=t+group.get("transition",.25)
            xx=group.get('x',0)+x-offset/2;yy=group.get('y',0);preset=group.get('motion','drop')
            dx,dy,s,r={'drop':(0,80,.8,(-1)**i*25),'slide':((-1)**i*180,0,1,0),'spin':(group.get('x',0)-xx,0,.15,(-1)**i*140),'zoom':(0,0,.18,0),'rise':(0,-80,1,0),'fan':((i-(len(ims)-1)/2)*32,-50,.55,(i-(len(ims)-1)/2)*18),'orbit':(65*math.cos(i*.9),65*math.sin(i*.9),.65,90),'swing':((-1)**i*65,45,.85,(-1)**i*75)}[preset]
            keys=[dict(t=t,x=xx+dx,y=yy+dy,scale=s,rotation=r),dict(t=settle,x=xx,y=yy,scale=1,rotation=0,ease=group.get('ease','out'),arc=group.get('entry_arc',0))]
            for k in group.get("after",[]):
                keys.append(dict(t=k["t"]+i*k.get("stagger",0),x=xx+k.get("dx",0),y=yy+k.get("dy",0),scale=k.get("scale",1),rotation=k.get("rotation",0),alpha=k.get("alpha",0),ease=k.get("ease","smooth"),arc=k.get("arc",0)))
            tracks.append(dict(name=f"{group.get('name',text)} / {i+1} {ch}",_image=im,_title=group.get("name",text),parallax=group.get("parallax",1),_index=i,bounces=group.get("bounces",[]),fixed=group.get("fixed",False),keys=keys,end=group.get('end',duration),group=group.get('group'),layer=group.get('layer',2)))
    need(len(tracks)<=500,'maximum 500 objects per project')
    director=rig.Rig(d,tracks,pp.parent,keyframes,camkeys) if d.get('shots') or d.get('shakes') or any('parallax' in t and t['parallax']!=1 for t in tracks) else None
    def put_asset(im):
        im=im.convert('RGBA');im.thumbnail((960,540),Image.Resampling.LANCZOS)
        raw=png(im);import hashlib
        f=hashlib.md5(raw).hexdigest();base=f'temp/{f[:2]}/{f[2:4]}'
        path=f'{base}/image/{f}.png'
        if path not in assets:
            assets[path]=raw;thumb=im.copy();thumb.thumbnail((96,96));assets[f'{base}/thumb/{f}.png']=png(thumb)
        return im,path,f
    for i,track in enumerate(sorted(tracks,key=lambda x:-x.get('layer',1))):
        keys,end=keyframes(track,duration);name=track['name']
        composite=bool(director or d.get('camera') or d.get('compose_motion')) and (not track.get('fixed') or track.get('bounces'))
        if not composite:
            composite=(any(k['ease'] not in NATIVE_CURVES for k in keys)
                       or any(v.get('model')=='spring' for v in track.get('bounces',[]))
                       or (not track.get('fixed') and any(a<end and b>keys[0]['t'] and v.get('model')=='spring'
                                                          for a,b,_,v,_ in camera)))
        if not composite and (camera or track.get("bounces")):
            composite=bounce.needs_composition(track,keys,end,camera)
        if composite:
            keys=lens.compose(track,keys,end,camkeys,camera,director)
            track=dict(track,bounces=[],fixed=True)
        if '_image' in track:im=track['_image']
        elif 'image' in track:
            with Image.open(pp.parent/track['image']) as img:im=img.copy()
        else:
            size=track.get('size',[480,270]);need(len(size)==2 and all(finite(x) and 0<x<=960 for x in size),'invalid image size')
            im=Image.new('RGBA',tuple(round(x*2) for x in size),track.get('color','#101522'))
        # Downsampling preserves original intended display dimensions.
        initial_wh=im.size;im,path,f=put_asset(im);w,h=im.size;scale=initial_wh[0]/w/2;standard=(w+h)*scale/2
        def tr(k):return dict(x=k['x'],y=k['y'],s=standard*k['scale'],r=k['rotation'],a=k['alpha'])
        gn=track.get('group')
        if gn:
            need(gn in groups and groups[gn][1]<=keys[0]['t'],'group starts after its object')
            head=c.b('when_message_cast',None,groups[gn][0])
        else:head=c.b('when_run_button_click',None)
        head.update(x=45,y=45)
        code=[head,c.wait(keys[0]['t'])]+c.apply('xysra',lambda k:c.num(tr(keys[0])[k]))+[c.b('show',None)]
        c.composite=composite
        code+=bounce.compile_track(c,track,keys,end,tr,CURVES,camera)
        if end<duration:code +=[c.wait(end),c.b('hide',None)]
        oid='o%04d'%i;pid='p%04d'%i
        objs.append(dict(id=oid,name=name,script=dump([code]),objectType='sprite',rotateMethod='free',scene='sc01',sprite=dict(pictures=[dict(id=pid,name=name,filename=f,fileurl=path,imageType='png',dimension=dict(width=w,height=h,scaleX=scale,scaleY=scale))],sounds=[]),selectedPictureId=pid,lock=False,entity=dict(x=keys[0]['x'],y=keys[0]['y'],regX=w/2,regY=h/2,scaleX=scale,scaleY=scale,rotation=0,direction=90,width=w,height=h,visible=False)))
    # Hidden master clock; start audio supplied by the user if specified.
    im,path,f=put_asset(Image.new('RGBA',(2,2)));sounds=[];head=c.b('when_run_button_click',None);head.update(x=45,y=45)
    main=[head,c.b('set_visible_project_timer',None,'HIDE',None,None),c.b('choose_project_timer_action',None,'RESET',None,None),c.b('choose_project_timer_action',None,'START',None,None)]
    if d.get('audio'):
        audio=pp.parent/d['audio'];ext=audio.suffix.lower();need(ext in ('.mp3','.wav'),'audio must be MP3 or WAV')
        f2=uuid.uuid4().hex;url=f'temp/{f2[:2]}/{f2[2:4]}/sound/{f2}{ext}'
        if 'audio_start' in d or 'audio_end' in d:
            import subprocess
            start=d.get('audio_start',0);end=d.get('audio_end',start+duration)
            need(finite(start) and finite(end) and start>=0 and math.isclose(end-start,duration,abs_tol=.04),'audio interval duration must match duration')
            ext='.mp3';url=f'temp/{f2[:2]}/{f2[2:4]}/sound/{f2}{ext}'
            assets[url]=subprocess.run([ffmpeg(),'-v','error','-ss',str(start),'-i',str(audio),'-t',str(end-start),'-codec:a','libmp3lame','-b:a','192k','-f','mp3','pipe:1'],check=True,stdout=subprocess.PIPE).stdout
        else:assets[url]=audio.read_bytes()
        sounds=[dict(id='music',filename=f2,fileurl=url,name=audio.stem,duration=duration,ext=ext)]
        main.append(c.b('sound_something_with_block',c.b('get_sounds','music'),None))
    for t,mids in sorted(groupstarts.items()):
        main.append(c.wait(t));main.extend(c.b('message_cast',m,None) for m in mids)
    main += [c.wait(duration+.04),c.b('choose_project_timer_action',None,'STOP',None,None)]
    objs.append(dict(id='master',name='Clock / audio / group signals',script=dump([main]),objectType='sprite',rotateMethod='free',scene='sc01',sprite=dict(pictures=[dict(id='clockpic',name='clock',filename=f,fileurl=path,imageType='png',dimension=dict(width=2,height=2,scaleX=1,scaleY=1))],sounds=sounds),selectedPictureId='clockpic',lock=False,entity=dict(x=0,y=0,regX=1,regY=1,scaleX=1,scaleY=1,rotation=0,direction=90,width=2,height=2,visible=False)))
    project=dict(name=d.get('name','Typography'),objects=objs,scenes=[dict(id='sc01',name='Typography')],variables=[dict(id='timer',name='초시계',value=0,variableType='timer',visible=False,isCloud=False,isRealTime=False,cloudDate=False,object=None,x=190,y=-100)],messages=c.messages,functions=list(c.funcs.values()),tables=[],speed=60,interface=dict(canvasWidth=480,object=objs[0]['id']),expansionBlocks=[],aiUtilizeBlocks=[],hardwareLiteBlocks=[],externalModules=[],externalModulesLite=[])
    output=P(output);output.parent.mkdir(parents=True,exist_ok=True)
    with tarfile.open(output,'w:gz') as tar:
        for path,raw in {**assets,'temp/project.json':dump(project).encode()}.items():
            m=tarfile.TarInfo(path);m.size=len(raw);tar.addfile(m,io.BytesIO(raw))
    return {'file':str(output.resolve()),'objects':len(objs),'functions':len(c.funcs),'blocks':c.n,'duration':duration}
def read_project(path):
    with tarfile.open(path,'r:*') as tar:
        names=tar.getnames()
        need('temp/project.json' in names,'missing project.json')
        return json.load(tar.extractfile('temp/project.json')),set(names)
def inspect(path):
    p,files=read_project(path);counts=collections.Counter();missing=[];issues=[];names=collections.Counter(o['name'] for o in p['objects'])
    def walk(x):
        if isinstance(x,list):
            for b in x:walk(b)
        elif isinstance(x,dict):
            if x.get('type'):counts[x['type']]+=1;walk(x.get('params',[]));walk(x.get('statements',[]))
    for o in p['objects']:
        walk(json.loads(o['script']))
        for a in o.get('sprite',{}).get('pictures',[])+o.get('sprite',{}).get('sounds',[]):
            if a.get('fileurl') and a['fileurl'] not in files:missing.append(a['fileurl'])
    for f in p.get('functions',[]):walk(json.loads(f['content']))
    ids={f['id'] for f in p.get('functions',[])}
    unresolved=[k for k in counts if k.startswith('func_') and k[5:] not in ids]
    if unresolved:issues.append('undefined functions: '+', '.join(unresolved))
    if missing:issues.append('missing local assets')
    return dict(objects=len(p['objects']),functions=len(ids),blocks=sum(counts.values()),motions=counts.most_common(12),sound_count=sum(len(o.get('sprite',{}).get('sounds',[])) for o in p['objects']),duplicate_names=[k for k,v in names.items() if v>1],missing_assets=missing,issues=issues)
def main():
    ap=argparse.ArgumentParser();s=ap.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('build');a.add_argument('plan');a.add_argument('output')
    a=s.add_parser('inspect');a.add_argument('project')
    a=s.add_parser('test');a.add_argument('project');a.add_argument('--seconds',type=float,default=12);a.add_argument('--output',default='test-report.json');a.add_argument('--runs',type=int,default=2)
    args=ap.parse_args()
    if args.cmd=='build':result=build(args.plan,args.output)
    elif args.cmd=='inspect':result=inspect(args.project)
    else:
        from runtime import benchmark
        result=benchmark(args.project,args.seconds,args.runs,args.output)
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
