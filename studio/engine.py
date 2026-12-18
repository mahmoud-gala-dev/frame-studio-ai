from pathlib import Path
import json, shutil, os
from .media import *
from .providers import google_tts

ROOT=Path(__file__).resolve().parents[1]

def renderer_available(engine):
    node=shutil.which('node')
    if engine=='remotion': return bool(node and (ROOT/'renderers/remotion/node_modules/@remotion/renderer').exists())
    if engine=='hyperframes': return bool(node and (ROOT/'renderers/hyperframes/node_modules/.bin'/('hyperframes.cmd' if os.name=='nt' else 'hyperframes')).exists())
    return True

def title_clip(engine,title,work,w,h):
    out=work/'title.mp4'; spec=work/'title.json'
    spec.write_text(json.dumps({'title':title,'width':w,'height':h,'duration':2}),encoding='utf-8')
    if not renderer_available(engine): raise MediaError(f'{engine} not installed. Run npm install in renderers/{engine}.')
    run(['node',ROOT/f'renderers/{engine}/render.mjs',spec,out],cwd=ROOT/f'renderers/{engine}')
    if not out.exists(): raise MediaError(f'{engine} produced no output')
    return out

def fit_audio(src,out,duration):
    # Preserve voice pitch; speed up only as needed and pad short narration.
    ratio=audio_duration(src)/duration
    filters=[]
    while ratio>2: filters.append('atempo=2'); ratio/=2
    if ratio>1: filters.append(f'atempo={ratio:.8f}')
    filters.append('apad')
    ff('-i',src,'-af',','.join(filters),'-t',str(duration),'-ar','48000','-ac','2',out)

def render(project,source,scenes,config,progress):
    resolution=int(config.get('height',720))
    if resolution not in (480,720,1080,2160): raise ValueError('Unsupported resolution')
    w=round(resolution*16/9/2)*2; h=resolution
    meta=probe(source); work=project/'render'; work.mkdir(exist_ok=True)
    clips=[]; subtitle_scenes=[]
    for i,s in enumerate(scenes):
        progress(f'Rendering scene {i+1}/{len(scenes)}',10+int(75*i/len(scenes)))
        d=s['end']-s['start']; clip=work/f'clip{i:04}.mp4'
        raw=work/f'raw{i:04}.mp4'
        render_clip(source,raw,s,w,h,meta,config.get('normalize',True))
        if config.get('voice')=='google' and s['text']:
            narr=work/f'voice{i:04}.wav'; fitted=work/f'fit{i:04}.wav'
            google_tts(s['text'],narr,config.get('google_voice','ar-XA-Standard-A'))
            fit_audio(narr,fitted,d)
            ff('-i',raw,'-i',fitted,'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-t',str(d),clip)
        else: shutil.copyfile(raw,clip)
        if s['title'] and s['engine']!='ffmpeg':
            sub=work/f'title{i:04}'; sub.mkdir(exist_ok=True)
            title=title_clip(s['engine'],s['title'],sub,w,h)
            normalized=work/f'heading{i:04}.mp4'
            render_clip(title,normalized,{'start':0,'end':min(2,probe(title)['duration']),'zoom':1},w,h,probe(title),False)
            clips.append(normalized); subtitle_scenes.append({'start':0,'end':probe(normalized)['duration'],'text':''})
        clips.append(clip); subtitle_scenes.append(s)
    progress('Composing final video',88)
    output=project/'output.mp4'; temp=work/'combined.mp4'; concat(clips,temp)
    srt=project/'captions.srt'; write_srt(subtitle_scenes,srt)
    if config.get('captions',True) and srt.stat().st_size:
        ff('-i',temp,'-i',srt,'-map','0:v','-map','0:a','-map','1:0','-c:v','copy','-c:a','copy','-c:s','mov_text','-movflags','+faststart',output)
    else: shutil.copyfile(temp,output)
    result=probe(output)
    if not result['has_audio']: raise MediaError('Output audio missing')
    ff('-i',output,'-f','null','-')
    progress('Complete',100)
    return result
