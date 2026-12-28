"""Petting exercises for single-take and legacy skins."""
from pathlib import Path
import unittest
from types import SimpleNamespace
from src.library import discover,Transport
from src.actions import DEFAULTS
from src.behavior import Behavior,Activity
ROOT=Path(__file__).resolve().parents[1]

IDLE='idle_normal'

class HeadHit(unittest.TestCase):
    def test_disabled(self):
        b=Behavior(dict(DEFAULTS,greet=False,enable_petting=False,frequency=0,sleep_enabled=False))
        self.assertEqual(b.tick(.016,Activity(pet=True),video_clips={'pet':SimpleNamespace(single_take=True)}),IDLE)
    def test_priority_over_typing_tail(self):
        b=Behavior(dict(DEFAULTS,greet=False,frequency=0,sleep_enabled=False))
        b.tick(.1,Activity(key=True))
        self.assertEqual(b.tick(.01,Activity(pet=True),video_clips={'pet':SimpleNamespace(single_take=True)}),'pet')

@unittest.skipUnless((ROOT/'skins/silk/pet.webp').is_file(),'Private assets unavailable')
class PetVideo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack=discover()['silk']
        cls.duration=cls.pack.clips['pet'].times[-1]
        cls.count=cls.pack.clips['pet'].count

    def test_hit(self):
        self.assertTrue(self.pack.hit('head',780,216))
        for point in [(55,60),(780,519),(280,1300),(1280,216)]:
            self.assertFalse(self.pack.hit('head',*point))
    def test_tap_from_every_idle_frame(self):
        for i in range(self.pack.clips[IDLE].count):
            t=Transport(self.pack)
            t.update(IDLE,0)
            t.at=float(i)
            seq=[t.update('pet' if j==0 else IDLE,1/60) for j in range(int((self.duration+1.4)*60))]
            self.assertLess(seq.index(('pet',0)),36,i)
            self.assertEqual(seq[-1][0],IDLE)
            idx=[k for n,k in seq if n=='pet']
            self.assertEqual(idx,sorted(idx))
            self.assertEqual(set(idx),set(range(self.count)))
            for n,k in seq:
                if n=='mouse':
                    self.assertTrue(self.pack.clips[n].count<=k<4096)
    def test_hold_then_rearm(self):
        t=Transport(self.pack)
        for cycle in range(2):
            seq=[t.update('pet',.02)[0] for _ in range(int(self.duration*125))]
            self.assertEqual(seq[-1],IDLE)
            self.assertEqual(sum(a=='pet' and b!='pet' for a,b in zip(seq,seq[1:])),1)
            for _ in range(60):t.update(IDLE,.02)
    def test_after_release(self):
        for event in ('typing_normal','mouse','slam'):
            t=Transport(self.pack,1)
            for _ in range(120):t.update(event,.02)
            seq=[t.update('pet' if j==0 else IDLE,.02)[0] for j in range(int((self.duration+6)*50))]
            self.assertIn('pet',seq)
            self.assertEqual(seq[-1],IDLE)
