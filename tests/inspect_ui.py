"""Check the filmed workbench on its own Windows surface without desktop input."""
import json
import time
from pathlib import Path
from unittest.mock import patch
from PyQt6.QtWidgets import QApplication, QCheckBox
from PyQt6.QtTest import QTest
from src.preview import Inspector
from src.mouse_playback import TapTrack
from src.actions import SHOTS


def check():
    root=Path('qa/workbench-cleanup-C')
    root.mkdir(parents=True,exist_ok=True)
    path=root/'checked.json'
    app=QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    w=Inspector()
    w.show()
    QTest.qWait(250)
    shots={}
    sims={}
    try:
        assert set(w.names)==set(w.pack.clips)
        assert w.list.count()==len(w.pack.clips)==9
        assert not hasattr(w,'legacy') and not hasattr(w,'skin')
        assert not any('旧版' in x.text() for x in w.findChildren(QCheckBox))
        assert not w.back.isVisible() and not w.load_ref.isVisible()
        assert w.grab().save(str(root/'workbench.png'))
        for i,name in enumerate(w.names):
            w.list.setCurrentRow(i)
            if i==0:w.choose(i)
            QTest.qWait(230)
            assert w.name==name and w.title.text()==SHOTS[name].title
            assert w.index>0 and w.playing and not w.stage.out.isNull()
            assert w.total==w.pack.clips[name].count
            shots[name]=w.total
            w.go(w.total-1)
            assert w.index==w.total-1
            w.go(w.index-1)
            assert w.index==w.total-2
            w.timeline.setValue(0)
            assert w.index==0
            w.timeline.setValue(2)
            assert w.index==2
            w.go(0)
            assert w.index==0
        w.choose(w.names.index('pet'))
        w.go(68)
        reference=w.stage.out.copy()
        w.points.setChecked(True)
        assert w.stage.showpoints and w.stage.anchors
        w.points.setChecked(False)
        w.color.setCurrentIndex(4)
        w.compare.setChecked(True)
        app.processEvents()
        assert w.load_ref.isVisible() and not w.stage.ref.isNull()
        assert w.stage.out==reference
        with patch('src.preview.QFileDialog.getOpenFileName',return_value=(str(w.pack.folder/'poster.png'),'PNG')):
            w.load_ref.click()
        assert w.old and w.stage.ref and w.stage.out==reference
        w.compare.setChecked(False)
        w.color.setCurrentIndex(0)
        assert w.stage.ref is None and not w.load_ref.isVisible()
        w.choose(w.names.index('heart'))
        stats=[]
        for i in range(4):
            w.rate.setCurrentIndex(i)
            pos=w.at
            start=time.perf_counter()
            QTest.qWait(360)
            stats.append(round((w.at-pos)/(time.perf_counter()-start),3))
        assert all(a<b for a,b in zip(stats,stats[1:])),stats
        w.rate.setCurrentIndex(2)
        w.timer.stop()
        # Drive the same timer and renderer deterministically across all
        # simulated inputs, including the C composite and the Enter take.
        def advance():
            w.last=time.perf_counter()-1/30
            w.tick()
            app.processEvents()
            assert w.playing and w.live_frame and '失败' not in w.notice.text()
        for cmd,target in [('key','typing_normal'),('move','mouse'),('click','mouse'),
                           ('enter','slam'),('pet','pet'),('mixed','slam')]:
            w.choose(w.names.index('heart'))
            w.sim_buttons[cmd].click()
            assert w.live and w.back.isVisible() and not w.loop.isEnabled()
            seen=set()
            taps=[]
            arms=set()
            for step in range(310 if cmd=='mixed' else 78):
                advance()
                name,code=w.live_frame
                seen.add(name)
                if name=='mouse' and code>=4096:
                    head,arm,tap=TapTrack.decode(code)
                    arms.add(arm)
                    if not taps or taps[-1]!=tap:taps.append(tap)
                    if cmd=='click' and tap==3:
                        w.toggle()
                        paused=w.stage.out.copy()
                        w.compare.setChecked(True)
                        w.points.setChecked(True)
                        assert w.stage.out==paused and not w.playing
                        w.points.setChecked(False)
                        w.compare.setChecked(False)
                        assert w.stage.out==paused
                        assert w.grab().save(str(root/'click.png'))
                        w.toggle()
            assert target in seen,(cmd,seen)
            if cmd=='move':assert taps==[0] and len(arms)>1
            if cmd=='click':assert [t for t in taps if t]==[1,2,3,4,5] and arms=={26}
            if cmd=='mixed':assert {'mouse','typing_normal','slam'}<=seen
            sims[cmd]=sorted(seen)
            w.back.click()
            assert w.name=='heart' and not w.live and w.loop.isEnabled()
            assert w.timeline.isEnabled() and not w.back.isVisible()
        w.sim_buttons['enter'].click()
        advance()
        w.go(5)
        assert not w.live and w.name=='slam' and w.names[w.list.currentRow()]=='slam'
        w.loop.setChecked(False)
        w.go(w.total-1)
        w.toggle()
        w.last=time.perf_counter()-.14
        w.tick()
        assert not w.playing and w.index==w.total-1
        w.loop.setChecked(True)
        w.toggle()
        w.last=time.perf_counter()-.14
        w.tick()
        assert w.playing and w.index<6
    finally:
        w.close()
    with patch('src.preview.discover',return_value={}):
        empty=Inspector()
        empty.show()
        app.processEvents()
        assert '没有可播放' in empty.centralWidget().text()
        empty.close()
    result=dict(platform=app.platformName(),shots=shots,simulations=sims,rates=stats,passed=True)
    path.write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8')
    print('Windows preview OK',len(shots),len(sims),stats)

if __name__=='__main__':
    check()
