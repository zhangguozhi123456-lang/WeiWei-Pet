"""Cheek rest exercises for single-take and legacy skins."""
import unittest
from src.library import discover,Transport
from src.actions import DEFAULTS
from src.behavior import Behavior,Activity
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

IDLE='idle_normal'


from types import SimpleNamespace

class CheekCue(unittest.TestCase):
    def cue(self,enabled=True):
        cfg=dict(DEFAULTS,greet=False,frequency=int(enabled),glance_after=0,
                 cheek_after=180,nap_after=0,stretch_after=0,sleep_enabled=False,
                 off_enabled=False,sleepy_enabled=False,speed=1,chance=0)
        b=Behavior(cfg,seed=2)
        b.rng.seed(1)
        b.next_idle=300
        return b
    def test_idle_time_and_release(self):
        b=self.cue()
        clips={'cheek':SimpleNamespace(single_take=True,times=[0.,5.])}
        self.assertEqual(b.tick(179.99,Activity(),video_clips=clips),IDLE)
        self.assertEqual(b.tick(.02,Activity(),video_clips=clips),'cheek')
        self.assertAlmostEqual(b.until-b.t,5.)
        self.assertEqual(b.tick(5.1,Activity(),video_clips=clips),IDLE)
        self.assertEqual(b.tick(36,Activity(),video_clips=clips),IDLE)
    def test_old_rig_unchanged(self):
        b=self.cue()
        self.assertEqual(b.tick(181,Activity()),'cheek')
        self.assertEqual(b.until-b.t,8.)
    def test_disabled(self):
        self.assertEqual(self.cue(False).tick(188,Activity()),IDLE)

@unittest.skipUnless((ROOT/'skins/silk/cheek.webp').is_file(),'Private assets unavailable')
class CheekVideo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack=discover()['silk']
        cls.duration=cls.pack.clips['cheek'].times[-1]
        cls.count=cls.pack.clips['cheek'].count

    def test_tap_from_every_idle_frame(self):
        for i in range(self.pack.clips[IDLE].count):
            t=Transport(self.pack)
            t.update(IDLE,0)
            t.at=float(i)
            seq=[t.update('cheek' if j==0 else IDLE,1/60) for j in range(int((self.duration+1.4)*60))]
            self.assertLess(seq.index(('cheek',0)),36,i)
            self.assertEqual(seq[-1][0],IDLE)
            idx=[k for n,k in seq if n=='cheek']
            self.assertEqual(idx,sorted(idx))
            self.assertEqual(set(idx),set(range(self.count)))
            for n,k in seq:
                if n=='mouse':
                    self.assertTrue(self.pack.clips[n].count<=k<4096)
    def test_hold_then_rearm(self):
        t=Transport(self.pack)
        for cycle in range(2):
            seq=[t.update('cheek',.02)[0] for _ in range(int(self.duration*125))]
            self.assertEqual(seq[-1],IDLE)
            self.assertEqual(sum(a=='cheek' and b!='cheek' for a,b in zip(seq,seq[1:])),1)
            for _ in range(60):t.update(IDLE,.02)
    def test_after_release(self):
        for event in ('typing_normal','mouse','slam','pet','heart'):
            t=Transport(self.pack,1)
            for _ in range(120):t.update(event,.02)
            seq=[t.update('cheek' if j==0 else IDLE,.02)[0] for j in range(int((self.duration+6)*50))]
            self.assertIn('cheek',seq)
            self.assertEqual(seq[-1],IDLE)
