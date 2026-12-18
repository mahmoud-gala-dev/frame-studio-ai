import unittest,tempfile,os,time,subprocess
from pathlib import Path
from studio.media import keep_ranges,validate_scenes,write_srt,ff,probe
from studio.engine import render

class StudioTests(unittest.TestCase):
    def test_silence_ranges(self):
        self.assertEqual(keep_ranges(10,[(2,5)],pad=0),[(0,2),(5,10)])
    def test_validation_rejects_invalid(self):
        for scene in [{'start':-1,'end':1},{'start':1,'end':0},{'start':0,'end':20},{'start':0,'end':1,'engine':'evil'},{'start':0,'end':1,'zoom':3}]:
            with self.assertRaises(ValueError): validate_scenes([scene],10)
    def test_srt_reordered(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'a.srt';write_srt([{'start':3,'end':5,'text':'مرحبا'},{'start':0,'end':1,'text':'Hello'}],p)
            self.assertIn('00:00:02,000 --> 00:00:03,000',p.read_text())
    def test_real_render(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);src=p/'source.mp4'
            ff('-f','lavfi','-i','testsrc2=size=320x180:rate=30','-f','lavfi','-i','sine=frequency=440:sample_rate=48000','-t','3','-c:v','libx264','-c:a','aac',src)
            scenes=validate_scenes([{'start':1,'end':2,'text':'الفصل الثاني','zoom':1.1},{'start':0,'end':1,'text':'First chapter'}],probe(src)['duration'])
            result=render(p,src,scenes,{'height':480,'captions':True},lambda *_:None)
            self.assertTrue(result['has_audio'])
            self.assertLess(abs(result['duration']-2),.15)
            self.assertTrue((p/'output.mp4').exists())
if __name__=='__main__': unittest.main()
