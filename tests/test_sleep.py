"""Desk rest exercises for single-take and legacy skins."""
import unittest
from src.library import discover,Transport
from src.actions import DEFAULTS
from src.behavior import Behavior,Activity
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

IDLE='idle_normal'


from datetime import datetime

class SleepBehavior(unittest.TestCase):
    def test_night_and_activity(self):
        b=Behavior(dict(DEFAULTS,greet=False,sleep_enabled=True,frequency=0,sleep_time='22:00'),seed=8)
        wall=datetime(2026,12,28,23)
        self.assertEqual(b.tick(1.5,Activity(),wall),'sleep')
        self.assertNotEqual(b.tick(.05,Activity(key=True),wall),'sleep')
        self.assertEqual(b.tick(1.5,Activity(),wall),'sleep')
        self.assertEqual(b.tick(.1,Activity(),wall.replace(hour=10)),IDLE)
    def test_inactivity(self):
        b=Behavior(dict(DEFAULTS,greet=False,nap_after=600,glance_after=0,cheek_after=0,
                        stretch_after=0,sleep_enabled=False,sleepy_enabled=False,off_enabled=False,frequency=1))
        b.rng.seed(5)
        b.next_idle=900
        self.assertEqual(b.tick(599,Activity()),IDLE)
        self.assertEqual(b.tick(1.1,Activity()),'sleep')
        self.assertEqual(b.tick(.1,Activity(move=True)),'mouse')

@unittest.skipUnless((ROOT/'skins/silk/sleep.webp').is_file(),'Private assets unavailable')
class SleepVideo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack=discover()['silk']
        cls.duration=cls.pack.clips['sleep'].times[-1]
        cls.count=cls.pack.clips['sleep'].count

    def test_tap_from_every_idle_frame(self):
        for i in range(self.pack.clips[IDLE].count):
            t=Transport(self.pack)
            t.update(IDLE,0)
            t.at=float(i)
            seq=[t.update('sleep' if j==0 else IDLE,1/60) for j in range(int((self.duration+1.4)*60))]
            self.assertLess(seq.index(('sleep',0)),36,i)
            self.assertEqual(seq[-1][0],IDLE)
            idx=[k for n,k in seq if n=='sleep']
            self.assertEqual(idx,sorted(idx))
            self.assertEqual(set(idx),set(range(self.count)))
            for n,k in seq:
                if n=='mouse':
                    self.assertTrue(self.pack.clips[n].count<=k<4096)
    def test_rest_and_wake(self):
        c=self.pack.clips['sleep']
        t=Transport(self.pack)
        seq=[t.update('sleep',1/60) for _ in range(1200)]
        self.assertTrue(all(n=='sleep' and c.count<=j<c.count+len(c.rest.index) for n,j in seq[300:]))
        self.assertGreater(len(set(seq[300:])),2)
        for target in (IDLE,'typing_normal','mouse','heart'):
            for pos in range(len(c.rest.index)):
                t=Transport(self.pack)
                t.update('sleep',0)
                t.phase='rest'
                t.at=float(c.first)
                t.rest_at=float(pos);t.rest_speed=1.;t.waking=False
                path=[t.update(target,1/60) for _ in range(345)]
                exit_frames=[j for n,j in path if n=='sleep' and j<c.count]
                self.assertTrue(exit_frames and exit_frames[-1]>=c.count-2)
                self.assertIn(target,[n for n,j in path])
    def test_manual_one_shot(self):
        t=Transport(self.pack)
        t.update(IDLE,0)
        t.pending='sleep'
        seq=[t.update(IDLE,1/60) for _ in range(420)]
        indices=[j for n,j in seq if n=='sleep']
        self.assertEqual(indices,sorted(indices))
        self.assertEqual(set(indices),set(range(self.count)))
        self.assertEqual(seq[-1][0],IDLE)
    def test_after_release(self):
        for event in ('typing_normal','mouse','slam','pet','heart','cheek'):
            t=Transport(self.pack,1)
            for _ in range(120):t.update(event,.02)
            seq=[t.update('sleep' if j==0 else IDLE,.02)[0] for j in range(int((self.duration+6)*50))]
            self.assertIn('sleep',seq)
            self.assertEqual(seq[-1],IDLE)
