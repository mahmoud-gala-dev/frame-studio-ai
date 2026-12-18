from __future__ import annotations
import os, json, uuid, threading, shutil
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from fastapi import FastAPI, UploadFile, File, HTTPException, Body, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from .media import probe, extract, silence_ranges, keep_ranges, validate_scenes
from .providers import transcribe, rewrite
from .engine import render, renderer_available

ROOT=Path(__file__).resolve().parents[1]
DATA=Path(os.environ.get('FRAME_STUDIO_DATA',ROOT/'projects')).resolve()
DATA.mkdir(parents=True,exist_ok=True)
app=FastAPI(title='Frame Studio AI')
pool=ThreadPoolExecutor(max_workers=1)
lock=threading.RLock()
jobs={}

@app.middleware("http")
async def local_only(request: Request, call_next):
    # Restrict cross-origin calls (including simple multipart requests).
    from urllib.parse import urlparse
    host=request.headers.get('host','').split(':')[0]
    if host not in ('127.0.0.1','localhost','testserver'):
        return JSONResponse({'detail':'Local host required'},status_code=403)
    origin=request.headers.get('origin')
    if origin and urlparse(origin).netloc!=request.headers.get('host'):
        return JSONResponse({'detail':'Cross-origin requests not permitted'},status_code=403)
    if request.headers.get('sec-fetch-site')=='cross-site':
        return JSONResponse({'detail':'Cross-site requests not permitted'},status_code=403)
    return await call_next(request)

def folder(pid):
    if len(pid)!=32 or any(c not in '0123456789abcdef' for c in pid): raise HTTPException(404)
    p=DATA/pid
    if not (p/'project.json').is_file(): raise HTTPException(404)
    return p

def read(p): return json.loads((p/'project.json').read_text(encoding='utf-8'))
def save(p,x):
    with lock:
        temp=p/'project.tmp'; temp.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8'); temp.replace(p/'project.json')

def source(p): return p/read(p)['source']
def fail(e): raise HTTPException(400,str(e))
def idle(pid):
    if jobs.get(pid,{}).get('status') in ('queued','running'): raise HTTPException(409,'Project is busy')

def submit(pid, task):
    with lock:
        idle(pid); jobs[pid]={'status':'queued','progress':0,'message':'Queued'}
    def progress(message,percent):
        with lock: jobs[pid].update(status='running',progress=percent,message=message)
    def worker():
        try:
            progress('Starting',1); task(progress)
            with lock: jobs[pid].update(status='done',progress=100,message='Complete')
        except Exception as e:
            with lock: jobs[pid].update(status='error',message=str(e)[:4000])
    pool.submit(worker)
    return jobs[pid]

@app.get('/api/health')
def health():
    import importlib.util
    return {'ffmpeg':bool(shutil.which('ffmpeg') and shutil.which('ffprobe')),'whisper':bool(importlib.util.find_spec('faster_whisper')),'remotion':renderer_available('remotion'),'hyperframes':renderer_available('hyperframes'),'google_credentials':bool(os.getenv('GOOGLE_APPLICATION_CREDENTIALS'))}

@app.get('/api/projects')
def projects():
    return [read(p) for p in sorted(DATA.iterdir(),key=lambda p:p.stat().st_mtime,reverse=True) if (p/'project.json').is_file()]

@app.post('/api/projects')
async def upload(file:UploadFile=File(...)):
    suffix=Path(file.filename or '').suffix.lower()
    if suffix not in ('.mp4','.mov','.webm','.mkv','.avi','.m4v'): raise HTTPException(400,'Unsupported video extension')
    pid=uuid.uuid4().hex; p=DATA/pid; p.mkdir()
    local=p/('source'+suffix)
    try:
        total=0
        with local.open('wb') as dst:
            while chunk:=await file.read(1024*1024):
                total+=len(chunk)
                if total>5*1024**3: raise ValueError('5 GiB upload limit')
                dst.write(chunk)
        meta=probe(local)
        obj={'id':pid,'name':Path(file.filename).name,'source':local.name,'meta':meta,'scenes':[{'start':0,'end':meta['duration'],'title':'','text':'','engine':'ffmpeg','zoom':1}], 'output':None}
        save(p,obj); return obj
    except Exception as e:
        shutil.rmtree(p,ignore_errors=True); fail(e)

@app.get('/api/projects/{pid}')
def project(pid): return read(folder(pid))

@app.get('/api/projects/{pid}/job')
def job(pid):
    folder(pid); return jobs.get(pid,{'status':'idle','progress':0,'message':'Ready'})

@app.put('/api/projects/{pid}/scenes')
def scenes(pid,payload:dict=Body(...)):
    p=folder(pid); idle(pid); obj=read(p)
    try: obj['scenes']=validate_scenes(payload['scenes'],obj['meta']['duration'])
    except Exception as e: fail(e)
    save(p,obj); return obj

@app.post('/api/projects/{pid}/analyze')
def analyze(pid,config:dict=Body(...)):
    p=folder(pid)
    def task(progress):
        obj=read(p); src=source(p); meta=obj['meta']; ranges=[(0,meta['duration'])]; transcript=[]
        if meta['has_audio']:
            progress('Extracting audio',10); extract(src,p/'audio.wav',meta)
            if config.get('remove_silence',True):
                progress('Detecting pauses',25); ranges=keep_ranges(meta['duration'],silence_ranges(src,meta['duration']))
            if config.get('transcribe',True):
                progress('Transcribing speech',45); transcript=transcribe(p/'audio.wav',config.get('language','ar'),config.get('whisper_model','small'))
                (p/'transcript.json').write_text(json.dumps(transcript,ensure_ascii=False,indent=2),encoding='utf-8')
        mode=config.get('engine','ffmpeg'); items=[]
        for a,b in ranges:
            # Split long stretches at transcript boundaries or 45 seconds.
            cuts=[a]+[s['start'] for s in transcript if a+0.15<s['start']<b-0.15 and s['start']-a>=45 and s['start']-a< b-a]+[b]
            chosen=[a]
            for c in cuts[1:-1]:
                if c-chosen[-1]>=45: chosen.append(c)
            chosen.append(b)
            for x,y in zip(chosen,chosen[1:]):
                text=' '.join(s['text'] for s in transcript if x<= (s['start']+s['end'])/2<y)
                engine= ('remotion' if len(items)%2==0 else 'hyperframes') if mode=='hybrid' else mode
                items.append({'start':x,'end':y,'text':text,'title':'','engine':engine,'zoom':1})
        obj['scenes']=validate_scenes(items,meta['duration']); save(p,obj)
    return submit(pid,task)

@app.post('/api/projects/{pid}/rewrite')
def rewrite_project(pid,config:dict=Body(...)):
    p=folder(pid)
    def task(progress):
        obj=read(p)
        for i,s in enumerate(obj['scenes']):
            progress(f'Rewriting {i+1}',int(i*95/len(obj['scenes'])))
            if s['text']: s['text']=rewrite(s['text'],config.get('language','Arabic'),config.get('ollama_model','qwen3:4b'))
        save(p,obj)
    return submit(pid,task)

@app.post('/api/projects/{pid}/render')
def export(pid,config:dict=Body(...)):
    p=folder(pid)
    def task(progress):
        obj=read(p); obj['output']=None; save(p,obj)
        result=render(p,source(p),obj['scenes'],config,progress)
        obj['output']=result; save(p,obj)
    return submit(pid,task)

@app.get('/api/projects/{pid}/media/{kind}')
def media(pid,kind):
    p=folder(pid)
    names={'source':source(p),'output':p/'output.mp4','audio':p/'audio.wav','captions':p/'captions.srt','transcript':p/'transcript.json'}
    if kind not in names or not names[kind].is_file() or (kind=='output' and not read(p).get('output')): raise HTTPException(404)
    return FileResponse(names[kind])

app.mount('/',StaticFiles(directory=ROOT/'web',html=True),name='web')
