"""Installed three-action skin. Tests only transport, decoding and offline assets."""
import json,unittest,tempfile,shutil
from pathlib import Path
import numpy as np
from PIL import Image
from src.library import Transport,Pack,discover
from src.webp_seek import MotionCuts
from src.mouse_playback import TapTrack
ROOT=Path(__file__).resolve().parents[1]

IDLE,MOUSE,TYPE='idle_normal','mouse','typing_normal'
PACK=ROOT/'skins/silk'


@unittest.skipUnless((PACK/'mouse.links.webp').exists(),'Private assets unavailable')
class Mouse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack=discover()['silk']
        cls.clip=cls.pack.clips[MOUSE]

    def test_direct_reads(self):
        for reader in [self.clip.cuts.main,self.clip.cuts.links]:
            with Image.open(reader.path) as im:
                for i in [0,im.n_frames//2,im.n_frames-1]:
                    im.seek(i)
                    np.testing.assert_array_equal(reader.read_rgba(i),np.asarray(im.convert('RGBA')))

    def test_protected_map(self):
        data=json.loads((PACK/'mouse.json').read_text('utf8'))
        data['transitions']['presses']=[-1]
        with self.assertRaises(ValueError):
            MotionCuts(self.clip.path,data)
        with tempfile.TemporaryDirectory() as tmp:
            for name in ['poster.png','mouse.json','mouse.webp','idle_normal.webp','idle_normal.json']:
                shutil.copy2(PACK/name,tmp)
            folder=Path(tmp)
            (folder/'mouse.links.webp').write_bytes(b'incomplete')
            damaged=Pack(folder,self.pack.meta)
            self.assertIn(MOUSE,damaged.failures)
            self.assertEqual(Transport(damaged).update(MOUSE,.016),(IDLE,0))

    def test_departures(self):
        for i in range(self.pack.clips[IDLE].count):
            for dt in (1/60,.073,.119):
                p=Transport(self.pack,i)
                p.update(IDLE,dt)
                p.at=i
                for step in range(34):
                    if p.update(MOUSE,dt)[0]==MOUSE:
                        break
                self.assertEqual(p.name,MOUSE)
                self.assertLessEqual((step+1)*dt,.50)

    def test_loop_and_release(self):
        if getattr(self.clip.cuts,'tap',None):
            p=Transport(self.pack,3)
            arms=set()
            for i in range(3600):
                name,k=p.update(MOUSE,1/60,False,True)
                self.assertEqual(name,MOUSE)
                if i>80:
                    self.assertGreaterEqual(k,4096)
                    head,arm,tap=TapTrack.decode(k)
                    self.assertEqual(tap,0)
                    arms.add(arm)
            self.assertTrue({28,35,45}.issubset(arms))
            for i in range(360):p.update(IDLE,1/60)
            self.assertEqual(p.name,IDLE)
            return
        p=Transport(self.pack,3)
        reached=set()
        for i in range(3600):
            name,k=p.update(MOUSE,1/60)
            self.assertEqual(name,MOUSE)
            if p.phase=='repeat':
                reached.add(p.keyboard.last_repeat)
                self.assertGreaterEqual(k,self.clip.count)
            if i>100:
                self.assertGreaterEqual(p.at,self.clip.first)
        self.assertEqual(reached,set(self.clip.cuts.repeat))
        for start in range(self.clip.count):
            p=Transport(self.pack,1)
            p.update(MOUSE,.016)
            p.keyboard.index=start
            for n in range(145):
                if p.update(IDLE,1/60)[0]==IDLE:
                    break
            self.assertEqual(p.name,IDLE,start)

    def test_short_input_survives_the_other_action(self):
        for was,requested in [(TYPE,MOUSE),(MOUSE,TYPE)]:
            for i in range(self.pack.clips[was].count):
                p=Transport(self.pack,i)
                p.update(was,.016)
                p.keyboard.index=i
                names=[p.update(requested,.02,requested==MOUSE)[0]]
                for n in range(125):
                    if requested in names:break
                    names.append(p.update(IDLE,.02)[0])
                self.assertIn(requested,names,(was,i))
                self.assertNotIn(IDLE,names)

    def test_click_through_idle(self):
        for start in [0,34,75,94,118]:
            p=Transport(self.pack,1)
            p.update(IDLE,0)
            p.at=float(start)
            shown=[p.update(MOUSE,.016,True)]
            shown.extend(p.update(MOUSE if i<48 else IDLE,1/60) for i in range(330))
            if getattr(self.clip.cuts,'tap',None):
                run=[TapTrack.decode(k) for name,k in shown if name==MOUSE and k>=4096]
                self.assertEqual([t for j,(_,a,t) in enumerate(run) if t and (j==0 or run[j-1][2]!=t)],list(range(1,6)))
                self.assertFalse(any(27<=arm<=54 for _,arm,t in run))
                self.assertEqual(shown[-1][0],IDLE)
                continue
            self.assertIn((MOUSE,75),shown)
            self.assertLess(shown.index((MOUSE,75))/60,2.25)
            self.assertNotIn((MOUSE,42),shown)
            self.assertEqual(shown[-1][0],IDLE)
            self.assertLessEqual(shown.count((MOUSE,0)),3)


    def test_only_index_pixels_change(self):
        track=getattr(self.clip.cuts,'tap',None)
        if not track:self.skipTest('Earlier mouse take')
        # Test the actual premultiplied pixels handed to Qt. Raw WebP RGB
        # under zero coverage is undefined and must not affect the display.
        from src.library import Frames
        frames=Frames(self.pack)
        self.addCleanup(frames.close)
        ref=frames.get(1080,MOUSE,track.encode(40,26,0))
        import cv2
        mask=np.zeros((1080,1080),np.uint8)
        poly=[(153,926),(157,919),(167,913),(180,913),(192,922),(198,932),
              (203,945),(207,957),(217,968),(220,984),(217,997),(216,1011),
              (198,1014),(187,1008),(185,986),(181,973),(176,963),(169,952),(159,944)]
        cv2.fillPoly(mask,[np.array(poly,np.int32)],255)
        mask[971:1018,150:185]=0
        mask[1007:,217:]=0
        finger=mask>0
        if track.rest is None:
            finger[:]=False
            finger[946:1005,181:216]=True
        grip=frames.get(1080,MOUSE,26)
        for i in range(len(track.frames)+1):
            frame=frames.get(1080,MOUSE,track.encode(40,26,i))
            np.testing.assert_array_equal(frame[:,:,3],ref[:,:,3])
            self.assertFalse(np.any(np.any(frame!=ref,axis=2) & ~finger))
            if i:self.assertTrue(np.any(frame!=ref))
            # Check grip, wheel, cuff and shell against the unpatched film.
            np.testing.assert_array_equal(frame[824:1059,54:308][~finger[824:1059,54:308]],
                 grip[824:1059,54:308][~finger[824:1059,54:308]])
            for arm in (26,28,135):
                self.assertEqual(TapTrack.decode(track.encode(139,arm,i)),(139,arm,i))
        np.testing.assert_array_equal(frames.get(1080,MOUSE,track.encode(40,28,0)),
                                      frames.get(1080,MOUSE,track.encode(40,28,1)))

    def test_press_count_while_reaching(self):
        if not getattr(self.clip.cuts,'tap',None):self.skipTest('No finger track')
        from src.actions import DEFAULTS
        from src.behavior import Activity,Behavior
        for start in (IDLE,TYPE):
            for count in (1,2,4,7,12):
                with self.subTest(start=start,count=count):
                    t=Transport(self.pack,42)
                    b=Behavior(dict(DEFAULTS,greet=False,frequency=0,sleep_enabled=False,
                                    off_enabled=False,sleepy_enabled=False),42)
                    for _ in range(105):t.update(start,1/120)
                    snapshots=[]
                    for k in range(900):
                        click=k<7*count and k%7==0
                        goal=b.tick(1/120,Activity(click=click),video_clips=self.pack.clips)
                        name,code=t.update(goal,1/120,click=click)
                        if name==MOUSE and code>=4096:
                            head,arm,finger=TapTrack.decode(code)
                            self.assertEqual(arm,26)
                            if not snapshots or snapshots[-1]!=finger:snapshots.append(finger)
                    pattern=[[1,2,3,4,5,0]]
                    if self.clip.cuts.tap.rest is not None:
                        pattern.extend([[6,7,8,0],[9,10,11,12,13,0]])
                    self.assertEqual(snapshots,[n for i in range(count) for n in pattern[i%len(pattern)]])
                    self.assertEqual(t.name,IDLE)

    def test_movement_without_clicks(self):
        if not getattr(self.clip.cuts,'tap',None):self.skipTest('No finger track')
        t=Transport(self.pack,42)
        arms=set()
        for k in range(1100):
            moving=k<520
            name,code=t.update(MOUSE if moving else IDLE,1/120,move=moving)
            if name==MOUSE and code>=4096:
                head,arm,finger=TapTrack.decode(code)
                self.assertEqual(finger,0)
                arms.add(arm)
        self.assertGreater(len(arms),3)
        self.assertEqual(t.name,IDLE)

    def test_held_clicks_never_sweep(self):
        if not getattr(self.clip.cuts,'tap',None):self.skipTest('Earlier mouse take')
        p=Transport(self.pack,1)
        starts=last=0
        for i in range(600):
            name,k=p.update(MOUSE,1/60,i in (0,105,138,180,230,278,324,360,399,450,506,559),False)
            if i<64:continue
            self.assertEqual(name,MOUSE)
            if k<4096:continue
            head,arm,tap=TapTrack.decode(k)
            self.assertEqual(arm,26)
            starts+=int(tap>0 and (last==0 or tap<last))
            last=tap
        self.assertEqual(starts,12)

    def test_live_press_does_not_inherit_reach_latency(self):
        if not getattr(self.clip.cuts,'tap',None):self.skipTest('No finger track')
        for speed in (.75,1.,1.25):
            p=Transport(self.pack,1)
            hits=[0,220,287,350,406,480]
            starts=[]
            last=0
            for k in range(540):
                name,code=p.update(MOUSE,speed/120,click=k in hits,real_step=1/120)
                if name==MOUSE and code>=4096:
                    head,arm,tap=TapTrack.decode(code)
                    if tap and not last:starts.append(k)
                    self.assertEqual(arm,26)
                    last=tap
            self.assertGreater(starts[0],0)
            self.assertEqual(starts[1:],hits[1:])

    def test_reach_preserves_uneven_intervals(self):
        if not getattr(self.clip.cuts,'tap',None):self.skipTest('No finger track')
        p=Transport(self.pack,1)
        events=[0,36,85,153]
        shown=[]
        last=0
        for k in range(520):
            name,code=p.update(MOUSE,1/240,click=k in events)
            if name==MOUSE and code>=4096:
                head,arm,tap=TapTrack.decode(code)
                if tap and not last:shown.append(k)
                last=tap
        self.assertEqual(len(shown),len(events))
        np.testing.assert_allclose(np.diff(shown),np.diff(events),atol=2)
