from __future__ import annotations
import json, subprocess, shutil, math, re
from pathlib import Path

class MediaError(RuntimeError): pass

def run(args, cwd=None, timeout=3600):
    try:
        p=subprocess.run([str(a) for a in args],cwd=cwd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as e: raise MediaError(str(e)) from e
    if p.returncode: raise MediaError(p.stderr[-3000:] or p.stdout[-3000:] or f'Exit {p.returncode}')
    return p.stdout

def ff(*args): return run(['ffmpeg','-hide_banner','-loglevel','error','-y',*args])
def probe(path):
    raw=json.loads(run(['ffprobe','-v','error','-show_format','-show_streams','-of','json',path],timeout=30))
    video=next((s for s in raw['streams'] if s['codec_type']=='video'),None)
    audio=next((s for s in raw['streams'] if s['codec_type']=='audio'),None)
    duration=float(raw['format'].get('duration',0))
    if not video or not math.isfinite(duration) or duration<=0: raise MediaError('Valid video required')
    return {'duration':duration,'width':video['width'],'height':video['height'],'has_audio':bool(audio)}

def extract(source,out,meta):
    if not meta['has_audio']: raise MediaError('No audio track')
    ff('-i',source,'-vn','-ac','1','-ar','16000','-c:a','pcm_s16le',out)

def audio_duration(path):
    return float(run(['ffprobe','-v','error','-show_entries','format=duration','-of','default=nw=1:nk=1',path],timeout=30).strip())

def srt_time(sec):
    ms=round(sec*1000); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); s,ms=divmod(ms,1000)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'

def write_srt(scenes,path):
    cursor=0; blocks=[]
    for scene in scenes:
        dur=scene['end']-scene['start']
        if scene.get('text','').strip():
            blocks.append(f'{len(blocks)+1}\n{srt_time(cursor)} --> {srt_time(cursor+dur)}\n{scene["text"].strip()}\n')
        cursor+=dur
    path.write_text('\n'.join(blocks),encoding='utf-8')

def validate_scenes(scenes,duration):
    if not isinstance(scenes,list) or not scenes or len(scenes)>500: raise ValueError('1–500 scenes required')
    clean=[]
    for s in scenes:
        a,b=float(s['start']),float(s['end'])
        if not (math.isfinite(a) and math.isfinite(b) and 0<=a<b<=duration+0.01 and b-a>=0.15): raise ValueError('Invalid scene timing')
        engine=s.get('engine','ffmpeg')
        if engine not in ('ffmpeg','remotion','hyperframes'): raise ValueError('Unknown engine')
        zoom=float(s.get('zoom',1))
        if not 1<=zoom<=2: raise ValueError('Zoom must be 1–2')
        clean.append({'start':a,'end':min(b,duration),'text':str(s.get('text',''))[:3000],'title':str(s.get('title',''))[:200],'engine':engine,'zoom':zoom})
    return clean

def render_clip(source,out,scene,w,h,meta,normalize=True):
    d=scene['end']-scene['start']; z=scene['zoom']
    vf=f'scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1'
    if z>1: vf+=f',scale={round(w*z/2)*2}:{round(h*z/2)*2},crop={w}:{h}'
    vf+=',fps=30,format=yuv420p'
    args=['-ss',str(scene['start']),'-i',source]
    if not meta['has_audio']: args+=['-f','lavfi','-i','anullsrc=r=48000:cl=stereo']
    args+=['-t',str(d),'-map','0:v:0','-map','0:a:0' if meta['has_audio'] else '1:a:0','-vf',vf,'-c:v','libx264','-preset','fast','-crf','20','-pix_fmt','yuv420p','-c:a','aac','-ar','48000','-ac','2']
    if normalize: args+=['-af','loudnorm=I=-16:TP=-1.5:LRA=11']
    ff(*args,out)

def concat(clips,out):
    manifest=out.parent/'concat.txt'
    manifest.write_text('\n'.join("file '"+p.name+"'" for p in clips),encoding='utf-8')
    ff('-f','concat','-safe','1','-i',manifest,'-c','copy','-movflags','+faststart',out)

def silence_ranges(source,duration,min_duration=0.8):
    p=subprocess.run(['ffmpeg','-hide_banner','-i',str(source),'-af',f'silencedetect=noise=-35dB:d={min_duration}','-vn','-f','null','-'],capture_output=True,text=True,timeout=3600)
    if p.returncode: raise MediaError(p.stderr[-1000:])
    ranges=[]; start=None
    for line in p.stderr.splitlines():
        m=re.search(r'silence_start: ([\d.]+)',line)
        if m: start=float(m[1])
        m=re.search(r'silence_end: ([\d.]+)',line)
        if m and start is not None: ranges.append((start,min(float(m[1]),duration))); start=None
    if start is not None: ranges.append((start,duration))
    return ranges

def keep_ranges(duration,silences,pad=.12):
    cursor=0; out=[]
    for a,b in sorted(silences):
        a=max(cursor,a+pad); b=min(duration,b-pad)
        if b<=a: continue
        if a-cursor>=.15: out.append((cursor,a))
        cursor=max(cursor,b)
    if duration-cursor>=.15: out.append((cursor,duration))
    return out or [(0,duration)]
