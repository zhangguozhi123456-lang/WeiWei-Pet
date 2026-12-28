"""Skin pack discovery, WebP phase transport, bounded decode and rendering."""
import sys, json, queue, threading
import bisect,random
from pathlib import Path
from collections import OrderedDict
from dataclasses import dataclass
import numpy as np
from PIL import Image
import cv2
from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtGui import QImage
from . import env_check
from .video_pet import _rgba_to_premult
from .portrait import Portrait,Pose
from .actions import SHOTS,SUSTAIN
from .typing_playback import TypingPlayer, MousePlayer
from .mouse_playback import GripPlayer, TapTrack
from .webp_seek import MotionCuts, IndependentWebP
from .transition_data import attach as attach_transitions, BASE, MOUSE, TYPE
from .idle_seek import IdleIndex, digest_file

HOME=Path(env_check.data_dir())
ROOT=Path(sys.executable).parent if getattr(sys,'frozen',False) else Path(env_check.resource_dir())
PACKS=ROOT/'skins'
BUNDLE=Path(env_check.resource_dir())
ICON=ROOT/'silk.ico' if (ROOT/'silk.ico').is_file() else BUNDLE/'silk.ico'

def discover():
    packs={}
    bundled=BUNDLE/'skins'
    folders=(sorted(bundled.glob('*')) if bundled!=PACKS else [])+sorted(PACKS.glob('*'))
    for folder in folders:
        try:
            meta=json.loads((folder/'meta.json').read_text('utf-8-sig'))
            if not isinstance(meta,dict) or not (folder/'poster.png').exists():
                continue
            with Image.open(folder/'poster.png') as pic:
                if pic.width!=pic.height or pic.width>4096 or 'A' not in pic.getbands():
                    continue
                pic.verify()
            packs[folder.name]=Pack(folder,meta)
        except (OSError,ValueError,TypeError,SyntaxError,Image.DecompressionBombError):
            continue
    return packs

class Pack:
    def __init__(self,folder,meta):
        self.folder=folder
        self.name=meta.get('name',folder.name)
        self.meta=meta
        self.rig=meta.get('rig')=='silk-v1'
        self.clips={}
        self.failures={}
        self.poster=_rgba_to_premult(np.asarray(Image.open(folder/'poster.png').convert('RGBA')))
        for name,shot in SHOTS.items():
            path=folder/(name+'.webp')
            if not path.is_file():
                continue
            try:
                extra=folder/(name+'.json')
                data=json.loads(extra.read_text('utf-8-sig')) if extra.is_file() else {}
                with Image.open(path) as im:
                    count=im.n_frames
                    if im.width!=im.height or im.width>4096 or count<2 or count>3600 or 'A' not in im.getbands():
                        raise ValueError('需要正方形透明动画')
                    fps=float(data.get('fps',count/shot.seconds))
                    if not 1<=fps<=120:
                        raise ValueError('帧率异常')
                    first=max(1,min(count-1,int(data.get('loop_start',count*shot.start/shot.seconds))))
                    end=max(first+1,min(count-1,int(data.get('loop_end',count*shot.end/shot.seconds))))
                    spans=data.get('durations_ms',[])
                    if len(spans)!=count or not all(type(v)==int and 0<v<60000 for v in spans):
                        spans=[]
                    times=np.cumsum([0]+spans)/1000 if spans else np.arange(count+1)/fps
                    matches=frozenset(i for i in data.get('base_matches',()) if isinstance(i,int) and 0<=i<count)
                    cuts=None
                    if name in ('typing_normal','mouse') and data.get('transitions'):
                        if data['frames']!=count or data['size']!=im.width or not spans:
                            raise ValueError('动画与帧时间不一致')
                        cuts=MotionCuts(path,data)
                    rest=None
                    if name=='sleep' and data.get('rest'):
                        r=data['rest']
                        if (r['main_sha256']!=data['sha256'] or digest_file(path)!=data['sha256']
                                or count!=data['frames'] or im.width!=data['size'] or not spans
                                or r['source_sha256']!=data['checks']['source_sha256']
                                or r['fps']!=24 or r['frames']!=60 or end-first!=20):
                            raise ValueError('休息片段和起身帧不匹配')
                        rest=IndependentWebP(folder/'sleep.rest.webp',im.width,r['frames'],r['sha256'])
                    self.clips[name]=Clip(path,count,fps,first,end,data.get('seams',{}),times,
                        matches,max(.1,min(float(data.get('weight',1)),20)),data.get('source','video'),cuts,data.get('sha256',''),
                        shared_entry=data.get('shared_entry',''),
                        rest=rest,single_take=name in ('pet','heart','cheek','sleep','wave') and data.get('playback')=='once')
            except Exception as exc:
                self.failures[name]=str(exc)
        idle=self.clips.get('idle_normal')
        for name in ('typing_normal','mouse'):
            action=self.clips.get(name)
            if not action or not action.cuts:
                continue
            cuts=action.cuts
            if (not idle or idle.count!=cuts.idle_count or idle.sha256!=cuts.idle_sha256
                    or digest_file(idle.path)!=cuts.idle_sha256):
                self.failures[name]='待机与动作衔接不匹配，已保留待机。'
                self.clips.pop(name)
            elif name=='mouse' and action.path.with_suffix('.click.json').is_file():
                try:
                    spec=json.loads(action.path.with_suffix('.click.json').read_text('utf8'))
                    cuts.tap=TapTrack(action,spec)
                except (ValueError,KeyError,TypeError,OSError) as exc:
                    self.failures['mouse_click']=str(exc)
            elif cuts.idle_index:
                # Optional acceleration. Missing/corrupt cache falls back to the original WebP.
                try:
                    idle.reader=IdleIndex(idle.path,cuts.size,idle.count,idle.sha256,cuts.idle_index)
                except (ValueError,OSError):
                    idle.reader=None
        attach_transitions(self)
    def label(self,name):
        if name in self.clips:
            return {'offline-test':'本地测试 · 非可灵','local-rig':'旧版分层 · 导出',
                    'approved-video':'已验收视频','review-candidate':'待复核视频'}.get(self.clips[name].source,'透明 WebP')
        if name in self.failures:
            return '损坏 · 已回退'
        if self.rig:
            return '缺片 · 旧版预览' if SHOTS[name].local else '缺片 · 旧版替代'
        return '基准图'
    def hit(self,name,x,y):
        regions=self.meta.get(name,[])
        if name=='head':
            regions=[regions] if regions else []
        return any(((x-cx)/rx)**2+((y-cy)/ry)**2<=1 for cx,cy,rx,ry in regions if rx and ry)

@dataclass
class Clip:
    path:Path
    count:int
    fps:float
    first:int
    end:int
    seams:dict
    times:object=None
    matches:frozenset=frozenset()
    weight:float=1.
    source:str='video'
    cuts:object=None
    sha256:str=''
    reader:object=None
    shared_entry:str=''
    single_take:bool=False
    rest:object=None

    def advance(self,frame,seconds):
        if self.times is None:
            return frame+seconds*self.fps
        old=int(frame)
        elapsed=self.times[old]+(frame-old)*(self.times[old+1]-self.times[old])+seconds
        if elapsed<0:
            return -1.
        if elapsed>=self.times[-1]:
            return float(self.count)
        i=bisect.bisect_right(self.times,elapsed)-1
        return i+(elapsed-self.times[i])/(self.times[i+1]-self.times[i])

class Transport:
    """BASE → entry → repeatable section → exit → BASE. Never dissolve two full images."""
    def __init__(self,pack,seed=None):
        self.pack=pack
        self.flow=getattr(pack,"flow",None)
        self.name=None
        self.phase='base'
        self.at=0.
        self.weight=1.
        self.elapsed=0.
        self.pending=None
        self.film_rate=1.
        self.consumed=None
        self.mouse_hold=0.
        self.clicked=False
        self.rng=random.Random(seed)
        self.last_idle=None
        self.idle_choice=None
        self.return_link=None
        self.once={'enter','slam','offwork'}
        self.once.update(name for name,clip in pack.clips.items() if getattr(clip,'single_take',False))
        self.prefer_video=True
        self.keyboard=None
        self.input_clock=0.
        self.queued_presses=[]
    def choose_idle(self):
        names=[k for k in self.pack.clips if k.startswith('idle_')]
        if self.name in names:
            return self.name
        if self.idle_choice in names:
            return self.idle_choice
        if len(names)>1 and self.last_idle in names:
            names.remove(self.last_idle)
        if not names:
            return None
        self.idle_choice=self.rng.choices(names,weights=[self.pack.clips[n].weight for n in names])[0]
        return self.idle_choice
    def resolve(self,goal):
        if goal.startswith('idle_'):
            return self.choose_idle()
        if goal in self.pack.clips and goal!=self.consumed:
            return goal
        if goal.startswith('typing_') and 'typing_normal' in self.pack.clips:
            return 'typing_normal'
        if self.prefer_video:
            return self.choose_idle()
        return None
    def until_exposure(self, speed):
        # Seconds to the next source boundary. Poll for fresh input in
        # between, but avoid rounding every exposure to a fixed timer grid.
        if self.return_link:
            _,at=self.return_link
            return (1.+int(at)-at)/(self.pack.clips[MOUSE].fps*speed)
        if self.keyboard:
            k=self.keyboard
            duration=(1./k.clip.fps if k.bridge or k.cut else
                      k.clip.times[k.index+1]-k.clip.times[k.index])
            scale=1. if isinstance(k,GripPlayer) else speed
            left=(duration-k.seconds)/(k.tempo*scale)
            return min(left,k.until_tap()) if isinstance(k,GripPlayer) else left
        if self.phase=='rest':
            rate=24*self.rest_speed*(1.55 if self.waking else 1.)
            return (1.+int(self.rest_at)-self.rest_at)/(speed*rate)
        c=self.pack.clips.get(self.name)
        if not c or not 0<=self.at<c.count:return .016
        i=int(self.at)
        return (1.+i-self.at)*(c.times[i+1]-c.times[i])/(speed*self.film_rate)

    def _deliver_clicks(self):
        if isinstance(self.keyboard,GripPlayer):
            self.keyboard.press(self.queued_presses)
        else:
            self.keyboard.press()

    def _enter_keyboard(self, name, cut=None):
        self.name=name
        self.pending=None
        player=MousePlayer if name=='mouse' else TypingPlayer
        if name=='mouse' and getattr(self.pack.clips[name].cuts,'tap',None):
            player=GripPlayer
        self.keyboard=player(self.pack.clips[name],self.rng,cut)
        self.keyboard.routes=self.flow
        self.keyboard.track=name
        if name=='mouse' and self.queued_presses:
            self._deliver_clicks()
        self.queued_presses=[]
        self.elapsed=0.
        self.weight=0.
        self.clicked=False
        self.mouse_hold=0.
        self.at=self.keyboard.index
        self.phase=self.keyboard.phase
        return self.name,self.keyboard.image

    def _handoff(self,join):
        # Never play the common poster or restart the destination from zero.
        # A newer request is kept until this short connection has landed.
        pending=self.pending
        left=self.keyboard.seconds
        name=join.destination
        if name in (TYPE,MOUSE):
            self._enter_keyboard(name)
            self.keyboard.index=join.target
            self.keyboard.seconds=min(left,1./self.keyboard.clip.fps)
            self.phase=self.keyboard.phase
        else:
            self.keyboard=None
            self.name=name
            self.phase='enter'
            self.elapsed=0.
        self.pending=pending if pending!=name else None
        self.at=float(join.target)
        return name,join.target

    def update(self,goal,step,click=False,move=False,real_step=None,key=False):
        self.input_clock+=step if real_step is None else real_step
        # Preserve one-shot intent through a slow return to the common keyboard pose.
        if goal!=self.consumed:
            self.consumed=None
        candidate=self.resolve(goal)
        if self.pending not in self.pack.clips:
            self.pending=None
        if (goal in self.once and candidate==goal and candidate!=self.name
                and (goal!='pet' or self.pending not in self.once)):
            self.pending=candidate
        if self.name and self.name.startswith('idle_') and candidate and not candidate.startswith('idle_') and self.pending not in self.once:
            self.pending=candidate
        # A brief input can expire while the other hand motion is returning.
        # Keep the newest intent until the actual keyboard pose is reached.
        crossing=self.keyboard and self.keyboard.bridge and self.keyboard.bridge.destination!=self.name
        if (self.keyboard and self.pending not in self.once
                and candidate in (MOUSE,TYPE) and self.pack.clips[candidate].cuts):
            # Retain the goal until the join lands, even if click activity expires.
            self.pending=candidate if crossing or candidate!=self.name else None
        # A tap that ends before a filmed gesture lands used to vanish.
        # Buffer events, not the idle/typing tail of the previous gesture.
        if self.flow and self.pending not in self.once and self.name in self.once:
            if click or key or move:
                self.pending=MOUSE if click or (move and not key) else TYPE
        if click and ((candidate=='mouse' and goal=='mouse') or
                      (self.flow and self.pending==MOUSE)):
            self.queued_presses.append(self.input_clock)
        if self.pending:
            candidate=self.pending
        if candidate!='mouse':
            self.queued_presses=[]
        if self.return_link is not None:
            # Use only the pre-reach frames, ending with both hands on the keyboard.
            cut,t=self.return_link
            mouse=self.pack.clips.get('mouse')
            if mouse and candidate in ('slam','pet','heart','cheek','sleep','wave'):
                t+=step*mouse.fps
                if t<cut.count:
                    self.return_link=cut,t
                    return 'mouse',mouse.count+cut.start+int(t)
            self.return_link=None
            self.name=None
        if self.name not in self.pack.clips:
            self.name=None
        if not self.name:
            if self.prefer_video:
                self.weight=0.
            self.weight=max(0,self.weight-step*5.8) if candidate else min(1,self.weight+step*4)
            if not candidate or self.weight>.001:
                self.phase='settle' if candidate else 'base'
                return None,0
            if self.pack.clips[candidate].cuts:
                return self._enter_keyboard(candidate)
            self.name=candidate
            self.pending=None
            self.phase='enter'
            self.at=0.
            self.elapsed=0.
            self.clicked=False
            self.mouse_hold=0.
            if self.name.startswith('idle_'):
                self.last_idle=self.name
                self.idle_choice=None
            if self.name=='mouse' and click:
                self.clicked=True
            return self.name,0
        c=self.pack.clips[self.name]
        self.elapsed+=step
        if self.name=='mouse' and click:
            self.clicked=True
        leaving=candidate!=self.name
        typing=self.name.startswith('typing_') and goal.startswith('typing_') and not self.pending
        if typing:
            leaving=False
        if c.rest and self.phase=='rest':
            # Only the first part of the breathing track runs forward in the take.
            # Resume at the corresponding original frame and keep the entire lift.
            self.waking |= leaving
            if self.waking and (self.rest_at<=2*(c.end-c.first-1) or
                                self.flow and self.rest_at<=45):
                # The end of the first exhale still matches pose 79.
                self.at=min(c.end-1.,c.first+self.rest_at*.5)
                self.phase='exit'
            else:
                self.rest_at+=step*24*self.rest_speed*(1.55 if self.waking else 1.)
                length=len(c.rest.index)
                if self.rest_at>=length:
                    self.rest_at%=length
                    self.rest_speed=self.rng.uniform(.86,1.04)
                return self.name,c.count+int(self.rest_at)
        if c.cuts and self.keyboard is not None:
            # These initial exposures still have both hands on the keyboard.
            # If the request changed during a join, avoid a redundant reach.
            if (self.flow and self.pending and leaving and not self.keyboard.cut
                    and not self.keyboard.bridge and self.keyboard.index<=(6 if self.name==MOUSE else 3)
                    and not getattr(self.keyboard,'pending_taps',None)):
                self.name=self.keyboard=None
                return self.update(goal,0)
            if self.name=='mouse':
                switching=leaving and (self.pending is not None or not candidate or not candidate.startswith('idle_'))
                if isinstance(self.keyboard,GripPlayer):
                    step=real_step if real_step is not None else step
                    self.keyboard.inputs(step,move and not click and not leaving,switching)
                elif switching:
                    self.keyboard.cancel_if_switching(True)
                if self.queued_presses and not crossing:
                    self._deliver_clicks()
                    self.queued_presses=[]
            self.keyboard.requested=candidate
            if self.keyboard.advance(step,goal,not leaving):
                self.phase=self.keyboard.phase
                self.at=self.keyboard.index
                return self.name,self.keyboard.image
            if self.keyboard.transfer:
                held=self.queued_presses
                frame=self._handoff(self.keyboard.transfer)
                if held and self.pending==MOUSE:
                    self.queued_presses=held
                return frame
            # A new press after the hand has already left the mouse must
            # survive the last few frames of the keyboard return.
            if isinstance(self.keyboard,GripPlayer) and self.keyboard.pending_taps:
                self.queued_presses=list(self.keyboard.pending_taps)
                self.pending='mouse'
            self.keyboard=None
            self.name=None
            self.at=0.
            self.phase='base'
            return self.update(goal,0,click and not self.flow)
        if leaving and self.name=='idle_normal' and candidate in ('slam','pet','heart','cheek','sleep','wave'):
            mouse=self.pack.clips.get('mouse')
            entry=self.pack.clips[candidate].shared_entry
            if entry and mouse and mouse.cuts and mouse.sha256==entry and int(self.at) not in c.matches:
                # Keep the pending one-shot through a blink, even after the key is up.
                links=mouse.cuts.entry
                i=int(self.at)
                if i in links:
                    self.return_link=links[i],0.
                    self.phase='return_link'
                    return 'mouse',mouse.count+links[i].start
                after=c.advance(self.at,step)
                for j in range(i+1,int(after)+1):
                    if j in links or j in c.matches:
                        self.at=float(j)
                        return self.name,j
        if leaving and self.name=='idle_normal' and candidate in ('typing_normal','mouse'):
            cuts=self.pack.clips[candidate].cuts
            if cuts and c.sha256==cuts.idle_sha256:
                # Do not force the eyes open when an input falls mid-blink.
                # Follow the idle until its next reviewed departure point.
                after=c.advance(self.at,step)
                index=int(self.at)
                if index in cuts.entry:
                    return self._enter_keyboard(candidate,cuts.entry[index])
                if index in c.matches and (index<min(cuts.entry) or index>max(cuts.entry)):
                    return self._enter_keyboard(candidate)
                if after>=c.count:
                    return self._enter_keyboard(candidate)
                # A slow GUI tick must not skip over a narrow departure point.
                self.at=next((j for j in range(index+1,int(after)+1) if j in cuts.entry),after)
                self.phase='finish'
                return self.name,int(self.at)
        repeatable=self.name in SUSTAIN and self.name not in self.once
        if leaving and (self.name.startswith('idle_') or repeatable) and int(self.at) in c.matches:
            self.name=None
            self.at=0.
            self.phase='base'
            # Both sides were matched to the identical keyboard pose by the importer.
            return self.update(goal,0,click and not self.flow)
        if not leaving and self.phase=='finish':
            self.phase='loop'
        if leaving and self.phase in ('enter','loop') and self.name not in self.once:
            if self.at<c.first and c.source not in ('approved-video','review-candidate','offline-test'):
                self.phase='reverse'
            else:
                # Optional import-time nearest compatible return, using face and hands.
                match=c.seams.get(str(int(self.at))) if isinstance(c.seams,dict) else None
                if isinstance(match,int) and c.end<=match<c.count:
                    self.at=float(match)
                    self.phase='exit'
                else:
                    self.phase='finish'
        if leaving and self.phase=='finish' and not self.name.startswith('idle_'):
            # Search every subsequent frame, not just the instant the event arrived.
            match=c.seams.get(str(int(self.at))) if isinstance(c.seams,dict) else None
            if isinstance(match,int) and c.end<=match<c.count:
                self.at=float(match)
                self.phase='exit'
        if self.phase=='reverse' and not leaving:
            self.phase='enter'
        if self.phase=='loop' and self.name=='mouse' and self.clicked:
            # Use the authored click on the next pass. Approach it faster only
            # when already nearby; never skip across the hand's path.
            click_frame=c.count*3.2/7
            distance=click_frame-self.at
            if 0<=distance<.45*c.fps:
                self.mouse_hold=1.47
            if -.1*c.fps<=distance<=0:
                self.mouse_hold=0.
                self.clicked=False
        speed=1.
        if self.name=='mouse' and self.phase=='loop' and self.mouse_hold:
            speed=self.mouse_hold
        if self.name.startswith('typing_') and goal.startswith('typing_') and self.phase=='loop':
            pace={'typing_slow':.79,'typing_normal':1.,'typing_fast':1.22}
            speed=pace[goal]/pace[self.name]
        if self.phase in ('reverse','finish'):
            speed=1.16 if self.name.startswith('idle_') else 1.32
        if self.flow and self.name in self.once and leaving and (self.pending or candidate in (TYPE,MOUSE)):
            # Preserve the entire photographed action. Ease the return home
            # when a user is already typing, clicking or queuing a new gesture.
            u=max(0.,min(1.,(self.at-c.end+9.)/12.))
            speed+=u*u*(3.-2.*u)*(.23 if c.rest else .13)
        self.film_rate=speed
        if self.phase=='reverse':
            self.at=c.advance(self.at,-step*speed)
        else:
            self.at=c.advance(self.at,step*speed)
        if self.at>=c.first and self.phase=='enter':
            if c.rest and goal=='sleep' and not leaving:
                self.phase='rest'
                self.rest_at=0.
                self.waking=False
                self.rest_speed=self.rng.uniform(.86,1.04)
                return self.name,c.count
            self.phase='loop'
        if self.at>=c.end and self.phase in ('loop','finish'):
            if repeatable and not leaving and c.end>c.first:
                self.at=c.first+(self.at-c.end)%(c.end-c.first)
            else:
                self.phase='exit'
        if self.at>=c.count or self.at<0:
            if not repeatable and self.name==goal and not self.name.startswith('idle_'):
                self.consumed=goal
            self.name=None
            self.phase='base'
            self.at=0.
            if self.pending or (self.prefer_video and self.resolve(goal)):
                return self.update(goal,0,click and not self.flow)
            return None,0
        return self.name,int(self.at)

class Frames:
    def __init__(self,pack,limit=176):
        self.pack=pack
        self.maxbytes=limit*1024**2
        self.cache=OrderedDict()
        self.bytes=0
        self.path=None
        self.reader=None
        self.cursor=0
        self.rig=None
        self.size=None
    def close(self):
        if self.reader:
            self.reader.close()
        self.reader=None
        self.path=None
        self.cache.clear()
        self.bytes=0
        self.rig=None
    def get(self,n,name=None,index=0,pose=None):
        if not name and pose is not None and self.pack.rig:
            if self.size!=n or self.rig is None:
                self.rig=Portrait(self.pack.poster,n)
                self.size=n
            return self.rig.frame(pose)
        key=(name,index,n)
        if key in self.cache:
            self.cache.move_to_end(key)
            return self.cache[key]
        if name in self.pack.clips:
            clip=self.pack.clips[name]
            if BASE<=index<BASE+1024 and name in (TYPE,MOUSE) and getattr(self.pack,'flow',None):
                rgba=self.pack.flow.read(name,index)
                return self.store(key,cv2.cvtColor(rgba,cv2.COLOR_RGBA2mRGBA),n)
            if clip.rest and index>=clip.count:
                rgba=clip.rest.read_rgba(index-clip.count)
                return self.store(key,cv2.cvtColor(rgba,cv2.COLOR_RGBA2mRGBA),n)
            if clip.reader:
                try:
                    pixels=clip.reader.read_rgba(index)
                except Exception:
                    clip.reader=None
                else:
                    return self.store(key,cv2.cvtColor(pixels,cv2.COLOR_RGBA2mRGBA),n)
            if clip.cuts:
                if index>=4096 and name=='mouse' and getattr(clip.cuts,'tap',None):
                    rgba=clip.cuts.tap.compose(index)
                    return self.store(key,cv2.cvtColor(rgba,cv2.COLOR_RGBA2mRGBA),n)
                reader=clip.cuts.main if index<clip.count else clip.cuts.links
                slot=index if index<clip.count else index-clip.count
                raw=cv2.cvtColor(reader.read_rgba(slot),cv2.COLOR_RGBA2mRGBA)
                return self.store(key,raw,n)
            path=clip.path
            if self.path!=path:
                if self.reader:
                    self.reader.close()
                self.reader=Image.open(path)
                self.path=path
                self.cursor=0
            # Pillow re-decodes every preceding WebP frame on a backward seek.
            # Fill small gaps on the first pass so that one missed timer tick
            # cannot cause a long decode stall on the next lap.
            if self.pack.clips[name].count*n*n*4<=self.maxbytes and 0<index-self.cursor<=6:
                for skipped in range(self.cursor,index):
                    self.reader.seek(skipped)
                    self.store((name,skipped,n),self.decode(),n)
            self.reader.seek(index)
            raw=self.decode()
            self.cursor=index+1
        else:
            raw=self.pack.poster
        return self.store(key,raw,n)
    def decode(self):
        return cv2.cvtColor(np.asarray(self.reader.convert('RGBA')),cv2.COLOR_RGBA2mRGBA)
    def store(self,key,raw,n):
        if key in self.cache:
            self.bytes-=self.cache.pop(key).nbytes
        # Near native size, area integration costs more than the entire
        # presentation budget on some CPUs. Keep area filtering for miniatures.
        if raw.shape[:2]==(n,n):
            out=raw
        else:
            method=cv2.INTER_LINEAR if n>=.78*raw.shape[1] else cv2.INTER_AREA
            out=cv2.resize(raw,(n,n),interpolation=method)
        while self.cache and self.bytes+out.nbytes>self.maxbytes:
            self.bytes-=self.cache.popitem(last=False)[1].nbytes
        self.cache[key]=out
        self.bytes+=out.nbytes
        return out

def qimage(arr):
    h,w=arr.shape[:2]
    return QImage(arr.data,w,h,w*4,QImage.Format.Format_RGBA8888_Premultiplied).copy()

class RenderWorker(QObject):
    """One replaceable request and one completed frame. Never queue stale work."""
    ready=pyqtSignal(int,object,object)
    failed=pyqtSignal(int,str,str)
    def __init__(self):
        super().__init__()
        self.parallel=False
        self.requests=queue.Queue(1)
        self.thread=threading.Thread(target=self.run,name='Silk frame decoder',daemon=True)
        self.thread.start()
    def put(self,*job):
        try:
            self.requests.get_nowait()
        except queue.Empty:
            pass
        self.requests.put_nowait(job)
    def stop(self):
        self.put()
        self.thread.join()
    def run(self):
        # A second lane starts only if the first is still decoding. Independent
        # reads can overlap, but delivery must follow capture order. Backlog
        # stays bounded to two jobs in flight and one replaceable request.
        from concurrent.futures import ThreadPoolExecutor
        readers=threading.local()
        slots=threading.BoundedSemaphore(2)
        pool=previous=None

        def close_reader():
            if getattr(readers,'frames',None):
                readers.frames.close()
                readers.frames=None

        def decode(job,prev=None,done=None):
            token,pack,n,name,index,pose,stamp=job
            try:
                try:
                    frames=getattr(readers,'frames',None)
                    if frames is None or frames.pack is not pack:
                        close_reader()
                        readers.frames=frames=Frames(pack,limit=88 if done else 176)
                    frame=qimage(frames.get(n,name,index,pose))
                    error=None
                except Exception as exc:
                    error=str(exc)
                if prev:prev.wait()
                if error is None:self.ready.emit(token,frame,stamp)
                else:self.failed.emit(token,name or '',error)
            finally:
                if done:done.set()
                slots.release()

        try:
            while True:
                slots.acquire()
                job=self.requests.get()
                if not job:break
                if self.parallel and getattr(job[1],'flow',None):
                    if pool is None:
                        close_reader()
                        pool=ThreadPoolExecutor(max_workers=2,thread_name_prefix='Silk WebP')
                    done=threading.Event()
                    pool.submit(decode,job,previous,done)
                    previous=done
                else:
                    if pool:
                        pool.shutdown()
                        pool=previous=None
                    decode(job)
        finally:
            if pool:pool.shutdown()
            close_reader()
