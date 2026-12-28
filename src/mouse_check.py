"""Exercise the actual desktop renderer with local event flags and its own QImages."""
from pathlib import Path
import json
import time
import sys
import numpy as np
from PyQt6.QtCore import Qt,QTimer
from PyQt6.QtGui import QImage,QPainter,QColor
from .behavior import Activity
from .mouse_playback import TapTrack
from .silk_pet import SilkPet
from . import env_check


def run(app,folder):
    out=Path(env_check.data_dir())/'qa'/'click-C'/'window'
    out.mkdir(parents=True,exist_ok=True)
    cfg=dict(size=800,greet=False,muted=True,quality='标准',speed=1.,frequency=0,
             sleep_enabled=False,sleepy_enabled=False,off_enabled=False,motion=False)
    if '--mouse-compact' in sys.argv:
        cfg.update(size=382,quality='高画质')
    (folder/'silk.local.json').write_text(json.dumps(cfg),'utf8')
    clock=time.perf_counter
    cases=[('single',.72,1),('burst',6.40,7),('from_keys',14.7,12),('move',23.,0)]
    rhythm=(0.,1.82,2.17,2.45,2.71,2.99,3.15,3.31,3.47,3.63,3.79,3.95,4.11,4.27,4.88)
    cases.append(('rhythm',32.5,len(rhythm)))
    duration=41.5
    sent={}
    shown=[]
    errors=[]
    samples={}
    events={label:[] for label,_,_ in cases}

    class Window(SilkPet):
        stamp=None
        def receive(self,token,frame,stamp):
            super().receive(token,frame,stamp)
            if self.frame is frame:self.stamp=stamp
        def paintEvent(self,event):
            super().paintEvent(event)
            if self.stamp is None:return
            name,k=sent[self.stamp]
            self.stamp=None
            t=clock()-start
            if name!='mouse' or k<4096:
                shown.append((t,name,k,None,None,None))
                return
            head,arm,tap=TapTrack.decode(k)
            scale=self.frame.width()/1080
            # Well inside the fixed grip tile and away from its feathered edge.
            x,y=round(54*scale),round(824*scale)
            im=self.frame.copy(x,y,round(254*scale),round(235*scale))
            key=(arm,tap)
            if key not in samples:samples[key]=im
            buf=im.constBits().asstring(im.sizeInBytes())
            pixels=np.frombuffer(buf,np.uint8).reshape(im.height(),im.width(),4)
            shown.append((t,name,k,arm,tap,pixels))
        def fault(self,token,name,error):
            errors.append([name,str(error)])
            super().fault(token,name,error)

    pet=Window(folder,True)
    pet.tray.hide()
    pet.setWindowFlag(Qt.WindowType.WindowTransparentForInput,True)
    pet.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating,True)
    pet.transport.rng.seed(42)
    pet.behavior.rng.seed(42)
    put=pet.worker.put
    def capture(*args):
        if args:sent[args[-1]]=args[3:5]
        return put(*args)
    pet.worker.put=capture
    def pulse():
        t=clock()-start
        for label,when,total in cases:
            prev=events[label]
            if len(prev)>=total:continue
            delay=rhythm[len(prev)] if label=='rhythm' else len(prev)*.073
            if t>=when+delay:
                prev.append(round(t,4))
                return Activity(click=True)
        return Activity(held=12.4<=t<14.57,move=23.<=t<27.4)
    def finish():
        pet._timer.stop()
        QTimer.singleShot(180,pet.quit_app)
    pet.testing=pulse
    start=pet.last_tick=clock()
    pet.show()
    QTimer.singleShot(round(duration*1000),Qt.TimerType.PreciseTimer,finish)
    app.exec()
    size=pet.render_size()
    stats=dict(platform=app.platformName(),window=pet.width(),render=size,
               requests=len(sent),painted=len(shown),errors=errors,actions=len(pet.pack.clips),
               stopped=not pet.worker.thread.is_alive(),cases={})
    track=pet.pack.clips['mouse'].cuts.tap
    stats['version']='C' if track.rest is not None else 'legacy'
    if pet.pack.failures or pet.pack.flow_errors:
        errors.append(str(pet.pack.failures)+str(pet.pack.flow_errors))
    for i,(label,when,total) in enumerate(cases):
        end=cases[i+1][1] if i+1<len(cases) else duration
        rows=[r for r in shown if when<=r[0]<end]
        grip=[r for r in rows if r[3] is not None]
        if not grip:
            errors.append(label+' no grip')
            continue
        seq=[]
        spans=[]
        onsets=[]
        last=pressed=None
        for t,_,_,a,tap,_ in grip:
            if tap!=last:
                seq.append(tap)
                if tap and not last:
                    pressed=t
                    onsets.append(t)
                if not tap and last and pressed is not None:
                    spans.append(round((t-pressed)*1000,1))
                    pressed=None
                last=tap
        arms={r[3] for r in grip}
        neutral=next((r[-1] for r in grip if r[4]==0 and r[3]==26),None)
        changed=peak=0
        if total and neutral is not None:
            s=size/1080
            # Project the exact union of moving C pixels to the actual Qt
            # surface. Include only the interpolation footprint at each edge.
            mask=np.zeros((1080,1080),np.uint8)
            if track.rest is not None:
                mask[900:1019,146:229]=np.any(track.frames!=track.rest,axis=(0,3))
            else:
                mask[946:1005,181:216]=1
            import cv2
            method=cv2.INTER_LINEAR if size>=.78*1080 else cv2.INTER_AREA
            allowed=cv2.resize(mask.astype(np.float32),(size,size),interpolation=method)>0
            x,y=round(54*s),round(824*s)
            h,w=neutral.shape[:2]
            allowed=allowed[y:y+h,x:x+w]
            settled={}
            for row in grip:
                reference=settled.setdefault(row[4],row[-1])
                if not np.array_equal(row[-1],reference):
                    errors.append([label,'unstable grip',row[4]])
                delta=np.any(row[-1]!=neutral,axis=2)
                if row[4] and delta[allowed].any():changed+=1
                peak=max(peak,int(delta[~allowed].sum()))
        starts=sum(1 for k,r in enumerate(rows) if r[3] is not None and
                   (k==0 or rows[k-1][3] is None))
        expected=[]
        variant=0
        for k,at in enumerate(events[label]):
            if k and at-events[label][k-1]<.8:
                variant=(variant+1)%len(track.strokes)
            else:variant=0
            expected.extend(track.strokes[variant])
            expected.append(0)
        if total:
            passed=(len(events[label])==total and seq==expected and arms=={26}
                    and peak==0 and starts==1
                    # Several torso frames can share one finger exposure.
                    and changed==sum(bool(r[4]) for r in grip) and changed>0)
            if label!='rhythm':passed=passed and events[label][-1]<grip[0][0]
        else:
            passed=bool(seq==[0] and len(arms)>=5 and starts==1)
        if label=='from_keys':
            passed=passed and any(x[1]=='typing_normal' and when-1<x[0]<when for x in shown)
        delays=[round((b-a)*1000,1) for a,b in zip(events[label],onsets)]
        if label=='rhythm':
            passed=passed and len(delays)==len(rhythm) and min(delays[1:])>=0 and max(delays[1:])<160
        stats['cases'][label]=dict(sent=len(events[label]),shown=len(onsets),grip_starts=starts,
            arm_poses=len(arms),grip_frames=len(grip),events=events[label],
            first_grip=round(grip[0][0],4),tap_ms=spans,animated_finger_frames=changed,
            poses=seq,painted_onsets=[round(n,4) for n in onsets],latency_ms=delays,
            changed_pixels_outside_finger=peak if total else None,passed=bool(passed))
    stats['passed']=bool(len(stats['cases'])==len(cases) and all(c['passed'] for c in stats['cases'].values())
                         and not errors and stats['stopped'] and stats['actions']==9)
    (out/'window.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),'utf8')
    if samples:
        # Inspect only the pet surface. Never capture the desktop or other windows.
        stills=[[(26,j) for j in (0,*stroke,0)]+[(26,0)]*(5-len(stroke)) for stroke in track.strokes]
        moving=[(j,0) for j in (26,28,31,35,42,47,26)]
        sample=next(iter(samples.values()))
        w,h=sample.width(),sample.height()
        strip=QImage(7*w,(len(stills)+1)*h,QImage.Format.Format_RGB32)
        strip.fill(QColor('#e6e5e2'))
        painter=QPainter(strip)
        for row,ids in enumerate([*stills,moving]):
            for col,key in enumerate(ids):
                if key in samples:painter.drawImage(col*w,row*h,samples[key])
        painter.end()
        strip.save(str(out/'hand-check.png'))
    return int(not stats['passed'])
