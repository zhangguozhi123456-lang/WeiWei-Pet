# Modified for WeiWei Desktop Pet v1.0.0 (2026-12-28). See NOTICE.md.
"""Personal GogaPet entry point. Run --preview for the independent inspector."""
from __future__ import annotations
import os
from pathlib import Path
import sys
import tempfile
import main as upstream
from src import env_check

def typing_selftest(pet, app, mouse=False):
    """Exercise the packaged renderer with input flags. Inject no keystrokes."""
    import time
    from PyQt6.QtCore import QTimer
    from src.behavior import Activity
    pet.behavior.special=''
    pet.settings.update(enter_mode='日常',greet=False,muted=True,sleep_enabled=False,
                        sleepy_enabled=False,off_enabled=False,chance=0,frequency=0)
    pet.transport.rng.seed(1)
    started=time.perf_counter()
    next_key=0.
    keys=0
    frames={}
    phases=[]
    sent={}
    previous=pet.worker.put
    def request(*args):
        if args:
            sent[args[-1]]=(args[3],pet.transport.phase)
        return previous(*args)
    def shown(token,image,stamp):
        key,phase=sent.pop(stamp,('',None))
        frames[key]=frames.get(key,0)+1
        if not phases or phases[-1]!=(key,phase):
            phases.append((key,phase))
    def pulse():
        nonlocal next_key,keys
        t=time.perf_counter()-started
        if .9<=t<7.3 and t>=next_key:
            next_key=t+.19
            keys+=1
            if mouse:
                return Activity(move=True,click=keys%8==0)
            return Activity(enter=True) if keys%11==0 else Activity(key=True)
        return Activity()
    pet.worker.put=request
    pet.worker.ready.connect(shown)
    pet.testing=pulse
    pet.show()
    QTimer.singleShot(13600 if mouse else 10900,pet.quit_app)
    app.exec()
    label='mouse' if mouse else 'typing_normal'
    idle='idle_normal'
    independent=mouse and getattr(getattr(pet.pack.clips.get(label),'cuts',None),'tap',None)
    gestures=({(label,'press'),(label,'move')} if independent else {(label,'repeat')})
    exits=[phase for key,phase in phases if key==label and phase!='connect']
    releases=sum(v=='exit' and (not i or exits[i-1]!='exit') for i,v in enumerate(exits))
    ok=bool(pet.paints and not pet.worker.thread.is_alive() and not pet.pack.failures
            and frames.get(label,0)>=90 and frames.get(idle,0)>=25
            and phases and phases[0][0]==phases[-1][0]==idle
            and gestures.issubset(set(phases)) and (label,'exit') in phases
            and releases==1
            and pet.animator.time==0 and pet.frame.hasAlphaChannel())
    env_check.emit(f'Silk frames={pet.count} paints={pet.paints} delivered={frames} '
                   f'phases={phases} errors={pet.pack.failures} PASS={ok}\n',
                   'mouse-self-test.txt' if mouse else 'typing-self-test.txt')
    return int(not ok)

def pet_selftest(pet, app, action='pet'):
    """Check the distributed build's own WebP and playback state, without OS input."""
    import time
    from PyQt6.QtCore import QTimer,Qt
    from src.behavior import Activity
    clip=pet.pack.clips.get(action)
    if not clip or not clip.single_take:
        pet.shutdown()
        return 1
    pet.settings.update(greet=False,muted=True,sleep_enabled=False,sleepy_enabled=False,
                        off_enabled=False,enable_petting=True,frequency=0,chance=0,motion=False)
    pet.behavior.special=''
    pet.setWindowFlag(Qt.WindowType.WindowTransparentForInput,True)
    pet.tray.hide()
    pet.transport.rng.seed(3)
    sent={}
    seen=[]
    original=pet.worker.put
    start=time.perf_counter()
    def request(*args):
        if args:
            sent[args[-1]]=args[3:5]
        return original(*args)
    def shown(token,img,stamp):
        seen.append(sent.pop(stamp))
    dur=clip.times[-1]
    def pulse():
        t=time.perf_counter()-start
        if action in ('heart','cheek','sleep','wave'):return Activity()
        return Activity(pet=1.93<t<2.67+dur)
    pet.worker.put=request
    pet.worker.ready.connect(shown)
    pet.testing=pulse
    pet.show()
    if action=='heart':QTimer.singleShot(1930,pet.show_heart)
    if action=='cheek':QTimer.singleShot(1930,pet.show_cheek)
    if action=='sleep':QTimer.singleShot(1930,pet.show_sleep)
    if action=='wave':QTimer.singleShot(1930,pet.show_wave)
    QTimer.singleShot(round(1000*(4.16+dur)),pet.quit_app)
    app.exec()
    seq=[k for name,k in seen if name==action]
    ok=bool(seq and seq==sorted(set(seq)) and len(seq)>=clip.count*.84 and
            seq[0]<3 and seq[-1]>=clip.count-3 and seen[0][0]==seen[-1][0]=='idle_normal'
            and not pet.worker.thread.is_alive() and not pet.pack.failures and pet.frame.hasAlphaChannel()
            and pet.animator.time==0 and pet.paints>0)
    env_check.emit(f'{action} response frames={len(seq)}/{clip.count} paints={pet.paints} PASS={ok}\n',
                   f'{action}-self-test.txt')
    return int(not ok)



def flow_selftest(pet,app):
    """Verify the optional sampler and real delivery of both direct handoffs."""
    import time
    from PyQt6.QtCore import QTimer, Qt
    from src.behavior import Activity
    p=pet.pack
    pet.settings.update(greet=False,muted=True,enter_mode='趣味',sleep_enabled=False,
                        sleepy_enabled=False,off_enabled=False,chance=0,frequency=0,motion=False)
    pet.behavior.special=''
    pet.setWindowFlag(Qt.WindowType.WindowTransparentForInput,True)
    pet.tray.hide()
    pending={}
    delivered=[]
    original=pet.worker.put
    start=time.perf_counter()
    def request(*job):
        if job:pending[job[-1]]=job[3:5]
        return original(*job)
    def record(token,img,stamp):
        delivered.append(pending.pop(stamp))
    last=-1.
    fired=False
    def pulse():
        nonlocal last,fired
        t=time.perf_counter()-start
        if t>=10.9 and not fired:
            fired=True
            return Activity(enter=True)
        if t-last<.16:return Activity()
        last=t
        return Activity(key=.6<t<3.26 or 7.49<t<10.86,move=3.26<=t<5.88,click=5.88<=t<7.49)
    pet.worker.put=request
    pet.worker.ready.connect(record)
    pet.testing=pulse
    pet.show()
    QTimer.singleShot(17200,pet.quit_app)
    app.exec()
    bridges={n for n,k in delivered if 2048<=k<3072}
    ready=(len(p.clips)==9 and not p.failures and p.flow and not p.flow_errors
           and getattr(p.clips['mouse'].cuts.tap,'tiles',None)
           and all(clip.reader or clip.cuts for clip in p.clips.values()))
    ok=bool(ready and pet.paints and delivered and not pet.worker.thread.is_alive()
            and bridges=={'typing_normal','mouse'} and delivered[-1][0]=='idle_normal'
            and any(n=='slam' for n,i in delivered) and pet.frame.hasAlphaChannel())
    env_check.emit(f'Flow frames={len(delivered)} connects={sorted(bridges)} '
                   f'errors={p.failures or p.flow_errors} PASS={ok}\n','flow-self-test.txt')
    return int(not ok)


def main():
    upstream.APP_NAME='薇薇姐桌面宠物'
    upstream.MUTEX_NAME=r'Local\WeiWeiDesktopPet_F5E1'
    if '--version' in sys.argv:
        env_check.emit('WeiWei Desktop Pet '+upstream.APP_VERSION+'\n')
        return 0
    if '--check' in sys.argv:
        env_check.REQUIRED_MODULES+=(('cv2','opencv-python','局部动画'),('psutil','psutil','性能监测'))
        rows=env_check.collect(False)
        from src.library import discover
        packs=discover()
        rows.append(env_check.Row('人物资源','、'.join(packs) or '未找到薇薇姐素材', 'silk' in packs and len(packs['silk'].clips)==9 and not packs['silk'].failures and not packs['silk'].flow_errors))
        env_check._force_utf8_stdout()
        env_check.emit(env_check.render(rows).replace('python main.py','python silk.py').replace('GogaPet','薇薇姐'))
        return int(any(not r.ok and r.fatal for r in rows))
    from PyQt6.QtWidgets import QApplication,QMessageBox
    from PyQt6.QtGui import QIcon
    from PyQt6.QtCore import QTimer
    from src.library import ICON
    app=QApplication(sys.argv)
    app.setApplicationName('薇薇姐')
    app.setWindowIcon(QIcon(str(ICON)))
    if '--preview' in sys.argv:
        from src.preview import Inspector
        panel=Inspector()
        panel.show()
        if '--selftest' in sys.argv:
            QTimer.singleShot(2100,panel.close)
        return app.exec()
    from src.silk_pet import SilkPet
    app.setQuitOnLastWindowClosed(False)
    if '--selftest' in sys.argv:
        with tempfile.TemporaryDirectory(dir=env_check.data_dir()) as folder:
            if '--mouse-queue-selftest' in sys.argv:
                from src.mouse_check import run
                return run(app,Path(folder))
            pet=SilkPet(Path(folder),True)
            if '--flow-selftest' in sys.argv:
                return flow_selftest(pet,app)
            if '--wave-selftest' in sys.argv:
                return pet_selftest(pet,app,'wave')
            if '--sleep-selftest' in sys.argv:
                return pet_selftest(pet,app,'sleep')
            if '--cheek-selftest' in sys.argv:
                return pet_selftest(pet,app,'cheek')
            if '--heart-selftest' in sys.argv:
                return pet_selftest(pet,app,'heart')
            if '--pet-selftest' in sys.argv:
                return pet_selftest(pet,app)
            if '--mouse-selftest' in sys.argv:
                return typing_selftest(pet,app,mouse=True)
            if '--typing-selftest' in sys.argv:
                return typing_selftest(pet,app)
            pet.show()
            QTimer.singleShot(2400,pet.quit_app)
            app.exec()
            ok=pet.count>0 and pet.paints>0 and not pet.worker.thread.is_alive() and not pet.pack.failures
            env_check.emit(f'Silk skin={pet.pack.name} frames={pet.count} paints={pet.paints} PASS={ok}\n','self-test.txt')
            return int(not ok)
    if not upstream._ensure_single_instance():
        return 0
    upstream._install_crash_handler()
    try:
        pet=SilkPet()
    except Exception as exc:
        QMessageBox.critical(None,'薇薇姐无法启动',str(exc))
        return 1
    pet.show()
    return app.exec()

if __name__=='__main__':
    raise SystemExit(main())
