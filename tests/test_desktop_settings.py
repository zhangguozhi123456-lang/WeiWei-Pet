"""Regression checks for the preferences used by the filmed desktop."""
import datetime
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from src import preferences as prefs
from src.behavior import Behavior,Activity


class DesktopSettings(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path=Path(d.name)/'silk.local.json'

    def test_upgrade_and_save(self):
        saved=dict(off_work_time='17:12',sleep_time='22:41',sleep_enabled=False,
                   size=382,quality='高画质',greet=False,chance=68,enter_mode='趣味',
                   cheek_after=112,nap_after=432,work_accum_sec=32,
                   pos=[-150,87],timer_mode='countdown')
        old=dict(motion=True,style='活泼',reach=False,glance_after=30,stretch_after=1,
                 sleepy_enabled=True,sleepy_time='19:00',off_enabled=True)
        for freq,value in [(0,0.),(0.,0.),(.5,1.),(1.,1.),(1.65,1.)]:
            with self.subTest(previous=freq):
                self.path.write_text(json.dumps(dict(saved,**old,frequency=freq)),encoding='utf8')
                cfg=prefs.load(self.path)
                self.assertFalse(cfg['motion'])
                self.assertEqual(cfg['frequency'],value)
                prefs.save(self.path,cfg)
                raw=json.loads(self.path.read_text('utf8'))
                self.assertTrue(old.keys().isdisjoint(raw))
                self.assertEqual({key:raw[key] for key in saved},saved)
                self.assertEqual(prefs.load(self.path),cfg)

    def test_old_timers_cannot_block_input(self):
        cfg=prefs.load(self.path)
        cfg.update(greet=False,chance=100,sleep_enabled=False,nap_after=0,cheek_after=0)
        b=Behavior(cfg,42)
        clips={'idle_normal':object(),'mouse':object()}
        for hour in (13,18,22):
            t=datetime.datetime(2026,12,28,hour)
            self.assertEqual(b.tick(3600,Activity(move=True,nearby=True),t,clips),'mouse')
            self.assertEqual(b.tick(40,Activity(),t,clips),'idle_normal')
            self.assertFalse(b.special)

    def test_unavailable_idle_draw_does_not_block_click(self):
        cfg=dict(prefs.load(self.path),greet=False,cheek_after=1,nap_after=0,sleep_enabled=False)
        b=Behavior(cfg,42)
        clips={'idle_normal':object(),'mouse':object(),'cheek':object()}
        t=datetime.datetime(2026,12,28,13)
        with patch.object(b.rng,'choice',return_value='idle_think'):
            self.assertEqual(b.tick(1.1,Activity(),t,clips),'idle_normal')
        self.assertEqual(b.tick(.01,Activity(click=True),t,clips),'mouse')

    def test_night_and_random_controls_are_independent(self):
        cfg=dict(prefs.load(self.path),greet=False,frequency=0.,sleep_time='21:45',
                 sleep_enabled=True,cheek_after=1,nap_after=2)
        b=Behavior(cfg,42)
        t=datetime.datetime(2026,12,28,12)
        clips={'idle_normal':object(),'sleep':object(),'cheek':object()}
        self.assertEqual(b.tick(10,Activity(),t,clips),'idle_normal')
        self.assertEqual(b.tick(1,Activity(),t.replace(hour=22),clips),'sleep')
