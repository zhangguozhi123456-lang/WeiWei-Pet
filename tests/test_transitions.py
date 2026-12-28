"""Regressions specific to the optional nine-take Silk pack."""
import json
from pathlib import Path
import unittest
from copy import copy

from src.actions import DEFAULTS
from src.behavior import Activity,Behavior
from src.library import Transport,discover,Frames
from src.mouse_playback import TapTrack
from src.transition_data import BASE,Routes,TYPE,MOUSE

ROOT=Path(__file__).resolve().parents[1]
IDLE='idle_normal'
DT=1/90

@unittest.skipUnless((ROOT/'skins/silk/flow.json').is_file(),'Optional personal media')
class TransitionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack=discover()['silk']
        assert not cls.pack.failures and not cls.pack.flow_errors
    def start_at(self,n,i):
        t=Transport(self.pack,43)
        t.update(n,0)
        t.keyboard.index=i
        t.keyboard.taking_exit=i>=self.pack.clips[n].end
        return t
    def test_every_route_at_native_timing(self):
        # Simulate each edit point, including the uncommon reversed requests.
        exposed=set()
        for (n,i,d),link in self.pack.flow.joins.items():
            with self.subTest(origin=n,i=i,destination=d):
                t=self.start_at(n,i)
                next_goal=d
                if n==d and i<link.target:next_goal=MOUSE if n==TYPE else TYPE
                chain=[]
                for _ in range(42):
                    name,k=t.update(next_goal,DT)
                    if BASE<=k<BASE+1024:
                        self.assertEqual(name,n)
                        if not chain or chain[-1]!=k:
                            chain.append(k)
                            exposed.add(k-BASE)
                    elif chain:
                        self.assertEqual((name,k),(d,link.target))
                        break
                else:self.fail('Did not land')
                self.assertEqual(chain,list(range(BASE+link.start,BASE+link.start+link.count)))
        self.assertEqual(exposed,set(range(len(self.pack.flow.owners))))
    def test_corrupt_table_and_wrong_owner(self):
        doc=json.loads((self.pack.folder/'flow.json').read_text('utf8'))
        doc['links']['cuts'][0][4]=17
        with self.assertRaises(ValueError):Routes(self.pack,doc['links'])
        with self.assertRaises(IndexError):self.pack.flow.read(MOUSE,BASE)
    def test_indices_decode_in_random_order(self):
        reader=Frames(self.pack)
        try:
            for k in (3,0,len(self.pack.flow.owners)-1,44,59):
                a=reader.get(512,self.pack.flow.owners[k],BASE+k)
                self.assertEqual(a.shape,(512,512,4))
                self.assertEqual(a[0,0,3],0)
                self.assertEqual(a[258,259,3],255)
        finally:reader.close()
    def test_unmodified_skin_has_no_flow_requirement(self):
        pack=copy(self.pack)
        pack.flow=None
        t=Transport(pack,7)
        for goal in (IDLE,TYPE,MOUSE,'wave',IDLE):
            for _ in range(500):
                n,i=t.update(goal,DT)
                self.assertIsNotNone(n)
                self.assertFalse(BASE<=i<BASE+1024)
    def test_key_or_click_during_a_shot(self):
        for source in ('slam','pet','wave','heart','cheek','sleep'):
            for goal in (TYPE,MOUSE):
                with self.subTest(origin=source,destination=goal):
                    t=Transport(self.pack,3)
                    for j in range(120):t.update(source,DT)
                    t.update(goal,DT,click=goal==MOUSE,key=goal==TYPE)
                    frames=[t.update(IDLE,DT) for j in range(650)]
                    names=[n for n,k in frames]
                    self.assertIn(goal,names)
                    self.assertNotIn(IDLE,names[:names.index(goal)])
                    if goal==MOUSE:self.assertSinglePress(frames)
    def assertSinglePress(self,frames):
        phases=[]
        for n,k in frames:
            if n==MOUSE and k>=4096:
                head,arm,p=TapTrack.decode(k)
                self.assertEqual(arm,26)
                if not phases or phases[-1]!=p:phases.append(p)
        self.assertEqual([x for x in phases if x],[1,2,3,4,5])
    def test_reverse_during_committed_handoff(self):
        for src,i,dst in [(TYPE,117,MOUSE),(MOUSE,119,TYPE)]:
            with self.subTest(origin=src):
                t=self.start_at(src,i)
                for _ in range(5):t.update(dst,DT)
                self.assertEqual(t.phase,'connect')
                t.update(src,DT,click=src==MOUSE,key=src==TYPE)
                seq=[t.update(IDLE,DT) for _ in range(275)]
                self.assertIn((src,0),seq[:20])
                if src==MOUSE:self.assertSinglePress(seq)
    def test_partial_reach_is_not_a_sweep(self):
        for i in (8,10,11,12,13):
            t=self.start_at(MOUSE,i)
            seen=[]
            for _ in range(90):
                n,k=t.update(TYPE,DT)
                if n==TYPE:break
                seen.append(k)
            self.assertEqual(n,TYPE)
            self.assertTrue(all(k<4096 for k in seen))
            self.assertTrue(any(BASE<=k<BASE+1024 for k in seen))
    def test_new_click_wins_over_fading_key(self):
        b=Behavior(dict(DEFAULTS,greet=False,sleep_enabled=False,frequency=0),4)
        b.tick(.016,Activity(key=True),video_clips=self.pack.clips)
        self.assertEqual(b.tick(.03,Activity(click=True),video_clips=self.pack.clips),MOUSE)
        for _ in range(38):
            self.assertFalse(b.tick(.016,Activity(),video_clips=self.pack.clips).startswith('typing_'))
        self.assertTrue(b.tick(.016,Activity(key=True),video_clips=self.pack.clips).startswith('typing_'))
    def test_all_rest_phases_keep_a_brief_key(self):
        clip=self.pack.clips['sleep']
        for f in range(len(clip.rest.index)):
            t=Transport(self.pack,7)
            t.update('sleep',0)
            t.at=float(clip.first)
            t.phase='rest'
            t.rest_at=float(f)
            t.rest_speed=1.
            t.waking=False
            seq=[t.update(TYPE,DT,key=True)]+[t.update(IDLE,DT) for _ in range(310)]
            self.assertIn((TYPE,0),seq)
            self.assertIn(('sleep',clip.count-1),seq)
            self.assertNotIn(IDLE,[n for n,_ in seq[:seq.index((TYPE,0))]])
    def test_rapid_real_events_never_produce_an_invalid_picture(self):
        import random
        r=random.Random(1849)
        t=Transport(self.pack,17)
        for _ in range(18000):
            goal=r.choice([IDLE,MOUSE,TYPE,'typing_fast','slam','pet']) if r.random()<.061 else IDLE
            name,i=t.update(goal,r.uniform(.009,.026),click=goal==MOUSE and r.random()<.4,
                            move=goal==MOUSE,key=goal.startswith('typing_'))
            self.assertIn(name,self.pack.clips)
            if i>=4096:
                self.assertEqual(name,MOUSE)
                head,arm,p=TapTrack.decode(i)
                self.assertLess(head,512)
                self.assertLess(arm,512)
            elif i>=BASE:
                self.assertEqual(self.pack.flow.owners[i-BASE],name)
            elif i>=self.pack.clips[name].count:
                self.assertIn(name,(MOUSE,TYPE))
        for _ in range(1200):t.update(IDLE,DT)
        self.assertEqual(t.name,IDLE)
