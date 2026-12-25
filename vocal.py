"""Local word timing from user-provided audio. No generated or downloaded music."""
from media_path import ffmpeg
import argparse, difflib, json, math, re
from pathlib import Path

def tokens(text):
    return re.findall(r"[\w]+(?:['’][\w]+)*", text, flags=re.UNICODE)

def norm(word):
    return word.casefold().replace("’", "'").replace("'", "")

def match_lyrics(lyrics, words, source_start=0):
    """Match ASR words to supplied lyrics without inventing timings for missing words."""
    expected=tokens(lyrics)
    if not expected:
        raise ValueError("lyrics must contain words")
    observed=[]
    for w in words:
        parts=tokens(w["text"])
        # A single ASR token with several words has only a shared interval.
        for p in parts:
            observed.append({**w, "text":p, "ambiguous":len(parts)>1})
    a=[norm(x) for x in expected]; b=[norm(x["text"]) for x in observed]
    mapping={}
    for i,j,n in difflib.SequenceMatcher(None,a,b,autojunk=False).get_matching_blocks():
        for k in range(n):
            mapping[i+k]=observed[j+k]
    result=[]
    for i,w in enumerate(expected):
        o=mapping.get(i)
        row={"index":i,"text":w,"start":None,"end":None,"source_start":None,"source_end":None,"confidence":None,"status":"unmatched"}
        if o:
            st,en=o["start"],o["end"]; probability=o.get("probability")
            row.update(start=round(st,3),end=round(en,3),source_start=round(st+source_start,3),source_end=round(en+source_start,3),confidence=probability,status="review" if o["ambiguous"] or probability is None or probability<.6 else "matched")
        result.append(row)
    return result

def align(audio, lyrics, start=0, end=None, model="small", language="en", output=None):
    if not math.isfinite(start) or start<0 or (end is not None and (not math.isfinite(end) or end<=start)):
        raise ValueError("invalid audio interval")
    from faster_whisper import WhisperModel
    import subprocess, numpy as np
    # Decode locally using FFmpeg independently of PyAV API versions.
    duration_limit=120 if end is None else end-start
    if duration_limit>120:raise ValueError("interval exceeds 120 seconds")
    raw=subprocess.run([ffmpeg(),"-v","error","-ss",str(start),"-i",str(audio),"-t",str(duration_limit+.1 if end is None else duration_limit),"-ac","1","-ar","16000","-f","f32le","pipe:1"],check=True,stdout=subprocess.PIPE).stdout
    samples=np.frombuffer(raw,dtype="<f4")
    actual_end=start+len(samples)/16000 if end is None else end
    if actual_end-start>len(samples)/16000+.02 or actual_end-start>120 or actual_end<=start:
        raise ValueError("audio interval must exist and be at most 120 seconds")
    clip=samples.copy()
    engine=WhisperModel(model,device="cpu",compute_type="int8")
    segments,_=engine.transcribe(clip,language=language,word_timestamps=True,beam_size=5,condition_on_previous_text=False,vad_filter=False)
    observed=[]
    for segment in segments:
        for word in segment.words or []:
            s=max(0,min(float(word.start),len(clip)/16000))
            e=max(s,min(float(word.end),len(clip)/16000))
            observed.append(dict(text=word.word.strip(),start=round(s,3),end=round(e,3),probability=round(float(word.probability),3)))
    rows=match_lyrics(lyrics,observed,start)
    result=dict(method="faster-whisper word timestamps + exact sequence matching",model=model,language=language,audio=str(audio),source_start=start,source_end=actual_end,duration=round(len(clip)/16000,3),words=rows,observed=observed,matched=sum(w["status"]=="matched" for w in rows),review=sum(w["status"]=="review" for w in rows),unmatched=sum(w["status"]=="unmatched" for w in rows),note="ASR estimates, not verified vocal onset or phoneme alignment. Singing and accompaniment may reduce accuracy. Unmatched words have no invented timestamp.")
    if output:
        p=Path(output);p.parent.mkdir(parents=True,exist_ok=True)
        with p.open("x",encoding="utf-8") as f:json.dump(result,f,ensure_ascii=False,indent=2)
    return result

def apply(plan_path,timing_path,output,allow_review=False):
    """Apply explicit zero-based lyric index to text groups. Never silently guess matches."""
    plan_path=Path(plan_path); output=Path(output)
    if plan_path.resolve().parent!=output.resolve().parent:
        raise ValueError("output plan must be beside source plan to preserve relative assets")
    p=json.loads(plan_path.read_text(encoding="utf-8"));t=json.loads(Path(timing_path).read_text(encoding="utf-8"))
    if abs(p["duration"]-t["duration"])>.05 or abs(p.get("audio_start",0)-t["source_start"])>.05:
        raise ValueError("timing source interval and plan interval differ")
    words=t["words"];updated=0
    group_times={g["name"]:g["start"] for g in p.get("groups",[])}
    for g in p.get("text_groups",[]):
        if "vocal_word_start" not in g:continue
        i=g["vocal_word_start"]; expected=tokens(g["text"]); chosen=words[i:i+len(expected)]
        if not expected or i<0 or [norm(w["text"]) for w in chosen]!=[norm(w) for w in expected]:
            raise ValueError(f"lyric index/text mismatch: {g['text']}")
        if any(w["start"] is None or (w["status"]!="matched" and not allow_review) for w in chosen):
            raise ValueError(f"unresolved word timing: {g['text']}; review timing JSON first")
        starts=[w["start"] for w in chosen]
        if len(g["text"].split())!=len(starts):
            raise ValueError("use space-separated words in timed text groups")
        if starts!=sorted(starts) or starts[0]<group_times.get(g.get("group"),0):
            raise ValueError("word timing precedes scene or is out of order")
        g["start"]=starts[0];g["word_starts"]=starts;updated+=1
    if not updated:raise ValueError("no text_group with vocal_word_start")
    with output.open("x",encoding="utf-8") as f:json.dump(p,f,ensure_ascii=False,indent=2)
    return {"file":str(output),"updated_groups":updated}

if __name__=="__main__":
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="cmd",required=True)
    a=sub.add_parser("align");a.add_argument("audio");a.add_argument("lyrics");a.add_argument("output");a.add_argument("--start",type=float,default=0);a.add_argument("--end",type=float);a.add_argument("--model",default="small");a.add_argument("--language",default="en")
    a=sub.add_parser("apply");a.add_argument("plan");a.add_argument("timing");a.add_argument("output");a.add_argument("--allow-review",action="store_true")
    v=p.parse_args()
    r=align(v.audio,Path(v.lyrics).read_text(encoding="utf-8"),v.start,v.end,v.model,v.language,v.output) if v.cmd=="align" else apply(v.plan,v.timing,v.output,v.allow_review)
    print(json.dumps(r,ensure_ascii=False,indent=2))
