import tempfile, unittest, time
from pathlib import Path
from fastapi.testclient import TestClient
from studio import app as mod
from studio.media import ff

class ApiTest(unittest.TestCase):
    def test_upload_analyze_edit_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); mod.DATA=p/'projects'; mod.DATA.mkdir()
            src=p/'sample.mp4'
            ff('-f','lavfi','-i','testsrc2=size=320x180:rate=30','-f','lavfi','-i','sine=frequency=440:sample_rate=48000','-t','2','-c:v','libx264','-c:a','aac',src)
            client=TestClient(mod.app)
            with src.open('rb') as f: response=client.post('/api/projects',files={'file':('sample.mp4',f,'video/mp4')})
            self.assertEqual(response.status_code,200,response.text)
            project=response.json(); base='/api/projects/'+project['id']
            self.assertEqual(client.get('/').status_code,200)
            self.assertEqual(client.get(base+'/media/source').status_code,200)
            def wait():
                for _ in range(300):
                    job=client.get(base+'/job').json()
                    if job['status']=='error': self.fail(job['message'])
                    if job['status']=='done': return
                    time.sleep(.05)
                self.fail('job timed out')
            self.assertEqual(client.post(base+'/analyze',json={'transcribe':False,'remove_silence':True}).status_code,200)
            wait()
            self.assertEqual(client.get(base+'/media/audio').status_code,200)
            self.assertEqual(client.put(base+'/scenes',json={'scenes':[{'start':0,'end':1,'text':'Test narration'}]}).status_code,200)
            self.assertEqual(client.post(base+'/render',json={'height':480}).status_code,200); wait()
            self.assertEqual(client.get(base+'/media/output').status_code,200)
            self.assertEqual(client.get(base+'/media/captions').status_code,200)
            self.assertEqual(client.get('/api/projects').json()[0]['id'],project['id'])
if __name__=='__main__':unittest.main()
