import os, json
from pathlib import Path
from .media import MediaError, ff, audio_duration

def transcribe(audio,language,model='small'):
    try: from faster_whisper import WhisperModel
    except ImportError as e: raise MediaError('Install requirements-ai.txt to enable transcription') from e
    engine=WhisperModel(model,device='cpu',compute_type='int8')
    segments,_=engine.transcribe(str(audio),language=None if language=='auto' else language,vad_filter=True,word_timestamps=True)
    return [{'start':s.start,'end':s.end,'text':s.text.strip(),'words':[{'start':w.start,'end':w.end,'word':w.word} for w in (s.words or [])]} for s in segments]

def google_tts(text,output,voice='ar-XA-Standard-A'):
    try: from google.cloud import texttospeech as tts
    except ImportError as e: raise MediaError('Install requirements-ai.txt and configure Google Application Default Credentials') from e
    if len(text.encode('utf-8'))>4800: raise MediaError('Each narration segment must be under 4800 UTF-8 bytes')
    client=tts.TextToSpeechClient()
    response=client.synthesize_speech(input=tts.SynthesisInput(text=text),voice=tts.VoiceSelectionParams(language_code='-'.join(voice.split('-')[:2]),name=voice),audio_config=tts.AudioConfig(audio_encoding=tts.AudioEncoding.LINEAR16))
    output.write_bytes(response.audio_content)
    return audio_duration(output)

def rewrite(text,language,model):
    import httpx
    r=httpx.post('http://127.0.0.1:11434/api/generate',json={'model':model,'prompt':f'Rewrite this software tutorial narration in {language}. Preserve facts, UI names and meaning. Return plain narration only.\n{text}','stream':False},timeout=180)
    r.raise_for_status()
    return r.json()['response'].strip()
