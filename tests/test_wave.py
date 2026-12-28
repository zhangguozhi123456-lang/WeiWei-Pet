"""Hand wave exercises for single-take and legacy skins."""
import unittest
from src.library import discover,Transport
from src.actions import DEFAULTS
from src.behavior import Behavior,Activity
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

IDLE='idle_normal'


class WaveGreeting(unittest.TestCase):
    def test_greeting_startup_and_switch(self):
        for enabled in (False,True):
            b=Behavior(dict(DEFAULTS,greet=enabled,frequency=0,sleep_enabled=False,off_enabled=False,sleepy_enabled=False))
            self.assertEqual(b.tick(.01,Activity()),'wave' if enabled else IDLE)
            self.assertEqual(b.tick(4.90,Activity()),'wave' if enabled else IDLE)
            self.assertEqual(b.tick(.12,Activity()),IDLE)
            self.assertEqual(b.tick(30,Activity()),IDLE)


@unittest.skipUnless((ROOT/'skins/silk/wave.webp').is_file(),'Private assets unavailable')
class WaveVideo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack=discover()['silk']
        cls.duration=cls.pack.clips['wave'].times[-1]
        cls.count=cls.pack.clips['wave'].count

    def test_tap_from_every_idle_frame(self):
        for i in range(self.pack.clips[IDLE].count):
            t=Transport(self.pack)
            t.update(IDLE,0)
            t.at=float(i)
            seq=[t.update('wave' if j==0 else IDLE,1/60) for j in range(int((self.duration+1.4)*60))]
            self.assertLess(seq.index(('wave',0)),36,i)
            self.assertEqual(seq[-1][0],IDLE)
            idx=[k for n,k in seq if n=='wave']
            self.assertEqual(idx,sorted(idx))
            self.assertEqual(set(idx),set(range(self.count)))
            for n,k in seq:
                if n=='mouse':
                    self.assertTrue(self.pack.clips[n].count<=k<4096)
    def test_hold_then_rearm(self):
        t=Transport(self.pack)
        for cycle in range(2):
            seq=[t.update('wave',.02)[0] for _ in range(int(self.duration*125))]
            self.assertEqual(seq[-1],IDLE)
            self.assertEqual(sum(a=='wave' and b!='wave' for a,b in zip(seq,seq[1:])),1)
            for _ in range(60):t.update(IDLE,.02)
    def test_after_release(self):
        for event in ('typing_normal','mouse','slam','pet','heart','cheek','sleep'):
            t=Transport(self.pack,1)
            for _ in range(120):t.update(event,.02)
            seq=[t.update('wave' if j==0 else IDLE,.02)[0] for j in range(int((self.duration+6)*50))]
            self.assertIn('wave',seq)
            self.assertEqual(seq[-1],IDLE)

    def test_from_long_sleep(self):
        c=self.pack.clips['sleep']
        t=Transport(self.pack,5)
        for _ in range(300):t.update('sleep',1/60)
        self.assertEqual(t.phase,'rest')
        t.pending='wave'
        path=[t.update(IDLE,1/60) for _ in range(625)]
        self.assertIn(('sleep',c.count-1),path)
        self.assertEqual(sorted(set(k for name,k in path if name=='wave')),list(range(self.count)))
        self.assertEqual(path[-1][0],IDLE)

    def test_input_mid_wave(self):
        for key in ('typing_normal','mouse'):
            t=Transport(self.pack,5)
            seq=[t.update('wave' if j<68 else key,1/60) for j in range(385)]
            self.assertEqual(sorted(set(k for n,k in seq if n=='wave')),list(range(self.count)))
            self.assertIn(key,[n for n,k in seq])
