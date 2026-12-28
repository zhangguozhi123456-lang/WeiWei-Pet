"""Run the filmed upper body, grip and one-shot micro-press on separate clocks."""
from threading import Lock
from collections import deque
import json
import cv2
import numpy as np
from PIL import Image
from .typing_playback import TypingPlayer
from .idle_seek import digest_file


class TapTrack:
    # A hard pairing protects other skins with different hand coordinates.
    MOUSE='a6caefb5499499af378375e19eb588dd1c09c53bad01f33872b4025acceb2f5d'
    LEFT,TOP,W,H=174,936,56,76
    def __init__(self,clip,info):
        path=clip.path.with_suffix('.click.webp')
        if (clip.sha256!=self.MOUSE or clip.cuts.size!=1080 or clip.count!=129
            or info['links']!=digest_file(clip.cuts.links.path)
            or digest_file(path)!=info['sha256']):
            raise ValueError('单击画面与握姿不匹配')
        self.frames=[]
        with Image.open(path) as im:
            if im.size!=(self.W,self.H) or im.n_frames!=5:
                raise ValueError('单击尺寸或时长错误')
            for i in range(5):
                im.seek(i)
                self.frames.append(np.array(im.convert('RGB')))
        self.strokes=((1,2,3,4,5),)
        self.rest=None
        doc=clip.path.with_suffix('.click-c.json')
        if doc.is_file():
            data=json.loads(doc.read_text('utf8'))
            atlas=doc.with_suffix('.webp')
            if (data['version']!=2 or data['base']!=self.MOUSE or data['links']!=info['links']
                    or data['grip']!=26 or data['bounds']!=[146,900,229,1019]
                    or [len(t) for t in data['takes']]!=[5,3,5]
                    or data['frames']!=14 or digest_file(atlas)!=data['sha256']):
                raise ValueError('C 版食指画面与握姿不匹配')
            self.LEFT,self.TOP,self.W,self.H=146,900,83,119
            with Image.open(atlas) as im:
                if im.size!=(self.W,14*self.H) or im.mode!='RGB':
                    raise ValueError('C 版点击尺寸不匹配')
                frames=np.array(im).reshape(14,self.H,self.W,3)
            self.rest=frames[0]
            self.frames=frames[1:]
            self.strokes=((1,2,3,4,5),(6,7,8),(9,10,11,12,13))
        self.buffer={}
        self._arm_lock=Lock()
        self.tiles=None
        self.cuts=clip.cuts
        y,x=np.mgrid[668:1080,:352]
        # Place the seam in the continuous satin, well clear of the hand and keys.
        self.weight=np.minimum(np.clip((y-668)/134,0,1),np.clip((352-x)/40,0,1)).astype(np.float32)[:,:,None]
        self.weight=np.ascontiguousarray(self.weight[:,:,0])
        self.upper=1-self.weight
    @staticmethod
    def encode(head,arm,tap):
        return 4096+((head*512+arm)*16+tap)
    @staticmethod
    def decode(code):
        idx,tap=divmod(code-4096,16)
        return (*divmod(idx,512),tap)
    def pixels(self,i):
        if i<129:
            return self.cuts.main.read_rgba(i)
        return self.cuts.links.read_rgba(i-129)
    def compose(self,code):
        head,arm,tap=self.decode(code)
        src=self.pixels(head)
        with self._arm_lock:
            saved=self.buffer.get(arm)
            if saved is None:
                if len(self.buffer)>=40:
                    self.buffer.pop(next(iter(self.buffer)))
                saved=self.tiles.get(arm) if self.tiles is not None else None
                if saved is None:
                    saved=(src if arm==head else self.pixels(arm))[668:,:352].copy()
                self.buffer[arm]=saved
        if arm!=head:
            # Weights are fixed in shirt fabric. Finger contact and mouse
            # placement always come from one exposure.
            part=src[668:,:352]
            cv2.blendLinear(part,saved,self.upper,self.weight,dst=part)
        # No patch on any moving wrist, entry or release exposure.
        if arm==26 and (tap or self.rest is not None):
            pixels=self.frames[tap-1] if tap else self.rest
            src[self.TOP:self.TOP+self.H,self.LEFT:self.LEFT+self.W,:3]=pixels
        return src


class GripPlayer(TypingPlayer):
    """Only a motion event arms a sweep. Holding the mouse never schedules a tap."""
    # A complete photographed excursion and its calibrated 54 -> 28 return.
    movement=tuple(range(27,49))+tuple(range(135,140))+(28,27)
    def __post_init__(self):
        super().__post_init__()
        self.pending_taps=deque()
        self.tap=0
        self.stroke=()
        self.last_press=None
        self.variant=0
        self.clock=0.
        self.next_due=0.
        self.deadline=0.
        self.spacing=0.
        self.cursor=0
        self.swipe=0
        self.quiet=0.
        self.move_time=0.
        self.switching=False
        self.release_at=0
        self.repeat_count=0
    def press(self,times):
        self.pending_taps.extend(times)
        self.quiet=0.
        self.move_time=0.
    def inputs(self,elapsed,move,switch):
        self.switching=switch
        self.quiet+=elapsed
        self.move_time=max(0.,self.move_time-elapsed)
        if move and not switch and not (self.tap or self.pending_taps):
            self.quiet=0.
            self.move_time=.12
        if switch:
            self.pending_taps.clear()
            self.next_due=0.
            self.move_time=0.
    # Keep the filmed torso and arm on their own timeline. The queue stores
    # only monotonic offsets of unplayed presses, never pointer coordinates.
    MIN_FRAME=.018
    MIN_GAP=.110
    def ready(self):
        return (26<=self.index<100 and not (self.bridge or self.release_at or self.swipe)
                and not (self.cut and self.joining in ('entry','resume')))
    def until_tap(self):
        if not self.ready() or not (self.tap or self.pending_taps):
            return float('inf')
        due=self.deadline if self.tap else max(self.deadline,self.next_due)
        return due-self.clock
    def advance(self,dt,goal,active):
        self.clock+=dt
        alive=super().advance(dt,goal,active)
        if not alive or not self.ready():
            return alive
        if self.tap and self.pending_taps and self.spacing>self.MIN_FRAME:
            # A live click arrived before rebound. Finish the remaining
            # exposures in order, without accelerating the torso.
            if self.clock>=self.next_due-1.e-8:
                self.spacing=self.MIN_FRAME
                self.deadline=min(self.deadline,self.clock+self.spacing)
        if self.until_tap()>1.e-8:
            return True
        if self.tap:
            self.cursor+=1
            if self.cursor==len(self.stroke):
                self.tap=0
                self.deadline=self.clock+self.MIN_FRAME
                return True
        else:
            event=self.pending_taps.popleft()
            gap=event-self.last_press if self.last_press is not None else 1.
            strokes=self.clip.cuts.tap.strokes
            self.variant=0 if gap>=.8 else (self.variant+1)%len(strokes)
            self.stroke=strokes[self.variant]
            self.cursor=0
            self.last_press=event
            # Only replay an interval if both inputs were already buffered.
            # A fresh press on a settled hand must never inherit reach latency.
            self.next_due=self.clock+self.MIN_GAP
            if self.pending_taps:
                gap=self.pending_taps[0]-event
                self.next_due=self.clock+max(self.MIN_GAP,gap)
            # Reserve one neutral contact exposure between two clicks.
            self.spacing=min(1/24,max(self.MIN_FRAME,(gap-self.MIN_FRAME)/len(self.stroke)))
        self.tap=self.stroke[self.cursor]
        self.deadline=(self.clock if not self.cursor else self.deadline)+self.spacing
        return True
    @property
    def phase(self):
        if self.tap:return 'press'
        if self.swipe:return 'move'
        if self.release_at:return 'exit'
        return super().phase
    @property
    def image(self):
        upper=super().image
        if self.bridge or self.index<26 or self.index>=100 or (self.cut and self.joining=='entry'):
            return upper
        if self.release_at:
            arm=129+self.clip.cuts.release[25].start+self.release_at-1
        elif self.swipe:
            arm=self.movement[self.swipe-1]
        else:
            arm=26
        return TapTrack.encode(upper,arm,self.tap)
    def connection(self,active):
        # These joins were authored for the stationary grip. Finish the
        # fingertip stroke or the actual wrist excursion before using one.
        if self.tap or self.swipe or self.release_at:
            return None
        if self.index>=100 and (active or self.pending_taps):
            return self.routes.joins.get((self.track,self.index,self.track))
        if active or self.pending_taps or not self.switching and self.quiet<2.1:
            return None
        dest=self.requested if self.index>=100 else self.track
        return self.routes.joins.get((self.track,self.index,dest))

    def target_speed(self,goal,active):
        if self.tap:return 1.
        if self.swipe:return 1.17 if self.switching and self.routes else 1.
        if self.switching or self.release_at:return 1.2
        return 1.
    def choose_length(self,origin):
        self.shorter=-1
        self.repeat_count+=1
    def next_frame(self,active):
        if self.release_at:
            self.release_at+=1
            if self.release_at>6:
                self.index=100
                self.release_at=0
                self.cut=None
                self.taking_exit=True
                return
            if self.cut:
                super().next_frame(False)
            else:
                self.index=min(99,self.index+1)
            return
        if self.index>=100:
            super().next_frame(active and not self.switching)
            return
        if self.swipe:
            # End the recorded excursion on the nearest matching grip instead
            # of replaying its pause when movement has already stopped.
            if self.move_time<=0:
                if 1<=self.swipe<=2:self.swipe=0
                elif self.routes and self.swipe==3:self.swipe=24
                elif 8<=self.swipe<14:self.swipe=15
                else:self.swipe=(self.swipe+1)%(len(self.movement)+1)
            else:self.swipe=(self.swipe+1)%(len(self.movement)+1)
        if self.index>=26 and not self.cut and not (self.tap or self.swipe or self.pending_taps):
            done=self.switching or (not active and self.quiet>=2.1)
            if self.routes:done=False
            if done and self.index in (28,48,55,96,97,98,99):
                self.release_at=1
                if self.index<=55:
                    self.jump(self.clip.cuts.release[self.index],'release')
                return
            if done and self.index in (67,76):
                self.jump(self.clip.cuts.release[self.index],'release')
                return
        super().next_frame(True)
        if (self.ready() and not (self.tap or self.pending_taps or self.switching)
                and self.move_time>0 and self.quiet<.12):
            self.swipe=1
