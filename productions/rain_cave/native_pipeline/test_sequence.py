import json,tempfile,unittest,wave
from pathlib import Path
from types import SimpleNamespace
from PIL import Image
from sequence import gate,render_sequence

class SequenceTests(unittest.TestCase):
    def setup_run(self,root):
        refs=root/'refs';refs.mkdir();baseline=root/'baseline';baseline.mkdir();out=root/'out';out.mkdir()
        (refs/'manifest.json').write_text(json.dumps({'samples':128,'source_sha256':'test'}))
        for i in range(85):Image.new('RGB',(2,2),'black').save(baseline/f'{i:06d}.png')
        for t in [0,8,64,100,212]:Image.new('RGB',(2,2),'black').save(refs/f'reference-{t:03d}.png')
        audio=root/'score.wav'
        with wave.open(str(audio),'wb') as w:
            w.setnchannels(2);w.setsampwidth(2);w.setframerate(48000);w.writeframes(bytes(48000*4))
        return SimpleNamespace(samples=128,no_adaptive=True,matched_baseline=baseline,validation_references=refs,output=out,audio=audio,sequence_frames=4,resume=False,deadline_seconds=300)
    def test_gate_bounds(self):
        self.assertTrue(gate({'p99':2/255,'p999':8/255,'maximum':32/255}))
        for key in ('p99','p999','maximum'):
            error={'p99':0,'p999':0,'maximum':0};error[key]=1
            self.assertFalse(gate(error))
    def test_failed_validation_never_encodes(self):
        with tempfile.TemporaryDirectory() as temp:
            args=self.setup_run(Path(temp));calls=[]
            def render(t,samples,progress):calls.append(t);return Image.new('RGBA',(2,2),'white')
            backend=SimpleNamespace(render=render,frame_metrics={},width=2,height=2)
            with self.assertRaisesRegex(ValueError,'Image parity failed'):render_sequence(backend,args,{})
            self.assertEqual(calls,[0]);self.assertFalse((args.output/'rain-cave.mp4').exists())
    def test_cancel_resume_corruption_and_verified_delivery(self):
        with tempfile.TemporaryDirectory() as temp:
            args=self.setup_run(Path(temp));calls=[];cancel=[True]
            def render(t,samples,progress):
                frame=round(t*24);calls.append(frame)
                if cancel[0] and frame==2:raise InterruptedError('stop test')
                return Image.new('RGBA',(2,2),'black')
            backend=SimpleNamespace(render=render,frame_metrics={},width=2,height=2)
            with self.assertRaises(InterruptedError):render_sequence(backend,args,{'shader':'a'})
            first=args.output/'checkpoint/frames/000000.png';stamp=first.stat().st_mtime_ns
            self.assertEqual(json.loads((args.output/'status.json').read_text())['phase'],'paused')
            (args.output/'checkpoint/frames/000001.png').write_bytes(b'broken')
            cancel[0]=False;calls.clear();args.resume=True
            render_sequence(backend,args,{'shader':'a'})
            self.assertNotIn(0,calls);self.assertIn(1,calls);self.assertEqual(first.stat().st_mtime_ns,stamp)
            report=json.loads((args.output/'delivery.json').read_text())
            self.assertEqual(report['video_frames'],4);self.assertEqual(report['full_decode'],'passed')
            self.assertEqual(report['musical_sync_review'],'pending')
            self.assertTrue((args.output/'rain-cave.mp4').exists())
            args.samples=256
            with self.assertRaises(ValueError):render_sequence(backend,args,{'shader':'a'})

if __name__=='__main__':unittest.main()
