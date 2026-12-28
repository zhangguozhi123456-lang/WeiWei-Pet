"""Event arbitration and the layered portrait's motion controller. All time in seconds."""
import math
import random
import datetime as dt
from dataclasses import dataclass, field, replace
from .actions import SHOTS, IDLE, TYPING, SUSTAIN, DEFAULTS
from .portrait import Pose, ease, ramp

@dataclass
class Activity:
    key: bool=False
    held: bool=False
    enter: bool=False
    move: bool=False
    click: bool=False
    pet: bool=False
    cheek: bool=False
    nearby: bool=False
    x: float=0.

class Behavior:
    """Only relative activity times and a velocity estimate survive each poll."""
    def __init__(self, cfg, seed=None):
        self.cfg=cfg
        self.rng=random.Random(seed)
        self.t=self.last=self.working=0.
        self.key=self.mouse=self.rub=self.last_press=self.last_friendly=-100.
        self.rate=0.
        self.special=''
        self.until=0.
        self.cool={}
        self.friendly=0
        self.goal='idle_normal'
        self.attention=0.
        self.next_idle=self.rng.uniform(7,15)
        self.tried=set()
        self.prev_min=None
        self.slept=False
        self.celebrated=''
        self.idle='idle_normal'
        self.click_until=0.
        self.just_pressed=False
        if cfg['greet']:
            self.play('wave')

    def play(self, name, cooldown=0):
        if self.t<self.cool.get(name,-1):
            return False
        self.special=name
        self.until=self.t+SHOTS[name].seconds/self.cfg['speed']
        self.cool[name]=self.t+cooldown
        return True

    def tick(self, elapsed, e, wall=None, video_clips=None):
        # If a dedicated Return action is missing, count the press as part of
        # this phrase. A non-existent one-shot must not block the next line.
        if e.enter and video_clips is not None and 'typing_normal' in video_clips:
            target='enter' if self.cfg['enter_mode']=='日常' else 'slam'
            if target not in video_clips:
                e=replace(e,enter=False,key=True)
        self.t+=elapsed
        t,c,r=self.t,self.cfg,self.rng
        chance=c['chance']/100
        freq=c['frequency']
        self.just_pressed=e.key
        wall=wall or dt.datetime.now()
        day=wall.date().isoformat()
        minute=wall.strftime('%H:%M')
        if self.prev_min != (day,minute):
            self.prev_min=(day,minute)
            if c['off_enabled'] and minute==c['off_work_time'] and self.celebrated!=day:
                self.play('offwork')
                self.celebrated=day
            if minute=='06:00':
                self.slept=False
        if e.key:
            gap=t-self.last_press
            self.rate=.63*self.rate+.37/min(1.2,max(.055,gap)) if gap<.75 else 1
            self.last_press=t
        if e.key or e.held:
            self.key=t
        if e.move or e.click:
            self.mouse=t
            self.attention=e.x
        if e.click:
            self.click_until=t+.24
        if e.pet and c['enable_petting']:
            if t-self.rub>1.35:
                self.friendly+=1
                self.last_friendly=t
            self.rub=t
        if e.cheek:
            self.friendly+=1
            self.last_friendly=t
            self.play(r.choice(['shy','pout']),4)
        if self.friendly>=4 and t-self.last_friendly<1.3 and t-self.rub>.7:
            self.friendly=0
            if r.random()<chance:
                self.play('heart',40)
        if t-self.last_friendly>55:
            self.friendly=0
        if e.enter:
            self.play('enter' if c['enter_mode']=='日常' else 'slam',.9 if c['enter_mode']=='日常' else 1.4)
        if e.key or e.move or e.click or e.pet or e.enter or e.held or e.cheek:
            if t-self.last>100:
                self.working=t
            self.tried.clear()
            self.last=t
            self.idle='idle_normal'
            if self.special not in ('enter','slam','offwork','shy','pout','heart') and not e.cheek:
                if e.key or e.enter or e.click or e.pet or (e.move and self.special!='wave'):
                    self.special=''
            if e.key and self.special in ('shy','pout','heart'):
                self.special=''
        if self.special=='cheek' and isinstance(video_clips,dict) and getattr(video_clips.get('cheek'),'single_take',False):
            # Transport completes the filmed release even after the idle timer is cancelled.
            if e.key or e.held or e.click or e.move or e.pet:
                self.special=''
        if t>=self.until:
            self.special=''
        if t-self.working>=c['stretch_after']>0 and t-self.last<35 and not self.special and freq:
            self.working=t
            if r.random()<chance:
                self.play('stretch',900)
        silent=t-self.last
        def night(when):
            return when<=minute<'06:00' if when<'06:00' else (minute>=when or minute<'06:00')
        if not self.special and silent>1.25 and c['sleep_enabled'] and night(c['sleep_time']):
            self.idle='sleep'
        elif not self.special:
            if self.idle=='sleep' and not (c['sleep_enabled'] and night(c['sleep_time'])) and not 'nap' in self.tried:
                self.idle='idle_normal'
            if freq:
                for marker,setting,pool in [('glance','glance_after',['glance']),('chin','cheek_after',['cheek','idle_think']),
                                            ('nap','nap_after',['yawn','sleepy','sleep'])]:
                    if marker not in self.tried and silent>=c[setting]>0:
                        self.tried.add(marker)
                        if marker!='glance' or r.random()<chance:
                            choice=r.choice(pool)
                            # A missed random draw must not seize input for
                            # the duration of a clip the skin does not have.
                            if video_clips is not None and choice not in video_clips:
                                continue
                            if choice=='sleep':
                                self.idle='sleep'
                            else:
                                started=self.play(choice,20)
                                if started and choice=='cheek' and isinstance(video_clips,dict):
                                    clip=video_clips.get(choice)
                                    if getattr(clip,'single_take',False):
                                        self.until=t+float(clip.times[-1])/c['speed']
                if t>=self.next_idle and silent>2 and self.idle!='sleep':
                    self.next_idle=t+r.uniform(9,21)/freq
                    variants=[i for i in IDLE if i!=self.idle and
                              (video_clips is None or i in video_clips)]
                    self.idle=r.choice(variants) if variants and r.random()<chance else IDLE[0]
                    if c['sleepy_enabled'] and night(c['sleepy_time']) and r.random()<.6:
                        self.play('sleepy',30)
                if (e.nearby and e.move and not e.pet and t>self.cool.get('near',0)
                        and (video_clips is None or 'glance' in video_clips)):
                    self.cool['near']=t+r.uniform(18,36)/freq
                    if r.random()<chance:
                        self.play('glance')
        key_age=t-self.key
        mouse_age=t-self.mouse
        # The filmed hand has its own natural wind-down after movement stops.
        filmed_mouse=getattr(video_clips.get('mouse'),'cuts',None) if isinstance(video_clips,dict) else None
        if self.special:
            self.goal=self.special
        elif (e.pet and c['enable_petting'] and isinstance(video_clips,dict)
              and getattr(video_clips.get('pet'),'single_take',False)):
            # An intentional stroke can arrive while the last key is still fading out.
            self.goal='pet'
        elif filmed_mouse and e.click:
            self.goal='mouse'
        elif (key_age<.69 and (key_age<.23 or mouse_age>.15)
              and (not filmed_mouse or self.key>=self.click_until-.24)):
            # A newer click supersedes the tail of the previous typing phrase.
            self.goal=TYPING[2 if self.rate>6.6 else 1 if self.rate>2.5 else 0]
        elif t-self.rub<.72 and c['enable_petting']:
            self.goal='pet'
        elif mouse_age<(.48 if filmed_mouse else .80):
            self.goal='mouse'
        else:
            self.goal=self.idle
        return self.goal

def stroke(age,duration):
    # Rise from the key, brake, flex the distal joint, then release the pressure.
    u=age/duration
    if not 0<=u<1:
        return 0.
    return (ramp(u,0,.38)*(1-ramp(u,.4,.74))*10.6
            -1.35*ramp(u,.64,.76)*(1-ramp(u,.76,1)))

def pulse(t,a,b,c,d):
    return ramp(t,a,b)*(1-ramp(t,c,d))

def blink(t,at,length=.235):
    u=(t-at)/length
    return pulse(u,0,.31,.41,1.)

def expression(name,t,direction=0.):
    """Targets for a shot in its own time, independent of display refresh."""
    spec=SHOTS[name]
    u=t%spec.seconds
    env=pulse(u,0,spec.start,spec.end,spec.seconds)
    a=Pose()
    if name in TYPING:
        fast=name=='typing_fast'
        a.focus=(.84 if fast else .66)*(1-.85*pulse(u,2.8,3.03,3.42,3.84))
        a.nod=.61 if fast else .41
        a.lift=.4 if fast else .18
    elif name=='mouse':
        a.glance=direction*.78 if direction else -.45
        a.yaw=a.glance*.52
        a.focus=.2
    elif name in ('enter','slam'):
        fun=name=='slam'
        a.nod=(1 if fun else .56)*pulse(u,.32,.65,.72,1.09)
        a.smile=.76*pulse(u,.52,1.,spec.end+.17,spec.seconds)
        a.cheek=.86*pulse(u,.04,.34,.51,.72) if fun else 0
        a.lift=(1.58 if fun else .45)*(pulse(u,0,.33,.42,.63)-.46*pulse(u,.55,.69,.74,.94))
        a.blink=blink(u,.53,.28) if fun else 0.
    elif name=='pet':
        a.focus=-.65*(1-ramp(t,.26,.5))
        a.blink=pulse(t,.43,.78,1.52,1.97)+.18*ramp(t,1.95,2.28)
        a.roll=(direction if abs(direction)>.15 else .66)*ramp(t,.13,.84)
        a.smile=ramp(t,.12,.84)*1.08
        a.nod=-.25
    elif name in ('idle_smile','offwork','wave','heart'):
        a.smile=env*(.62 if name=='idle_smile' else 1.)
        a.roll=.36*env
    elif name in ('idle_look','idle_think','cheek','glance'):
        a.glance=(.69 if name in ('idle_think','cheek') else -.72)*env
        a.focus=(-.46 if name in ('idle_think','cheek') else .38)*env
        if name=='glance':
            a.glance*=1-ramp(t,.55,1.03)
            a.focus=.79*pulse(t,0,.29,.66,.95)
            a.smile=.69*pulse(t,1.15,1.75,2.53,3.41)
        a.yaw=.63*a.glance
        a.roll=.19*env
    elif name=='shy':
        a.focus=.87*env
        a.glance=.82*env
        a.nod=.92*env
        a.smile=env*ramp(t,.32,1.5)
    elif name=='pout':
        a.cheek=env
        a.roll=-.25*env
    elif name in ('sleepy','yawn','sleep'):
        if name=='sleep':
            a.blink=ramp(t,.55,1.53)
            a.nod=ramp(t,.33,2.1)*1.45
            a.roll=.43
        else:
            a.blink=max(.42*env,blink(u,1.,.65),blink(u,2.54,1.94))
            a.nod=1.28*pulse(u,1.7,3.2,3.57,4.56)
            a.roll=.32*env
    elif name=='stretch':
        a.lift=env*1.5
        a.blink=env
    return a

def taps(p,name,t,events):
    fingers=[0.]*8
    wrists=[0.,0.]
    for at,index,height,duration in events:
        s=stroke(t-at,duration)*height
        fingers[index]+=s
        wrists[index//4]+=max(0,stroke(t-at+.035,duration*1.15))*.16*height
    if name=='slam':
        for i in range(8):
            fingers[i]+=stroke(t-.12-.009*abs(i-3),.69)*1.24
        wrists=[pulse(t,.02,.41,.44,.65)*5]*2
    if name=='enter':
        fingers[0]+=stroke(t-.08,.46)
        wrists[0]+=pulse(t,.03,.21,.24,.41)*2
    p.fingers=tuple(fingers)
    p.wrist=tuple(wrists)

class Animator:
    def __init__(self,seed=None):
        self.time=0.
        self.name=''
        self.start=0.
        self.r=random.Random(seed)
        self.next_blink=self.r.uniform(1.6,4.)
        self.last_blink=-1.
        self.duration=.215
        self.blink2=False
        self.pose=Pose()
        self.events=[]
        self.prev=-1
        self.tap_at=-1
        self.breath=0.
        self.period=self.r.uniform(3.9,5.3)
        self.reaction=0.
        self.open=0.
        self.progress=0.
        self.queued=False
        self.click_at=-2.
    def advance(self,dt,goal,activity,cfg):
        dt*=cfg['speed']
        self.time+=dt
        now=self.time
        if self.name!=goal:
            if not (goal in TYPING and self.name in TYPING):
                self.start=now
            self.name=goal
        t=now-self.start
        a=expression(goal,t,activity.x)
        p=self.pose
        if now>=self.next_blink:
            self.last_blink=now
            self.duration=self.r.uniform(.19,.28)
            self.blink2=not self.blink2 and self.r.random()<.12
            self.next_blink=now+(.38 if self.blink2 else self.r.uniform(2.55,6.15))
        if goal in TYPING and (activity.key or (activity.held and now>=self.tap_at)):
            choices=[i for i in range(8) if i!=self.prev and all(j!=i for at,j,_,d in self.events if now-at<d*.8)]
            if choices:
                weights=[(.42 if i in (0,7) else 1.)*(2 if i//4!=self.prev//4 else 1.) for i in choices]
                self.prev=self.r.choices(choices,weights)[0]
                self.events.append((now,self.prev,self.r.uniform(.79,1.05),self.r.uniform(.17,.23)))
                self.tap_at=now+.135
        self.events=[e for e in self.events if now-e[0]<.36]
        taps(p,goal,t,[(at-self.start,j,h,d) for at,j,h,d in self.events])
        if activity.click and goal=='mouse':
            self.reaction=now
            self.queued=True
        reaching=goal=='mouse' and cfg['reach'] and t>.046
        self.progress=max(0.,min(1.,self.progress+(dt/.59 if reaching else -dt/.49)))
        p.reach=ease(self.progress)
        if goal!='mouse':
            self.queued=False
        if p.reach>=.99 and self.queued:
            self.click_at=now
            self.queued=False
        p.click=pulse(now-self.click_at,0,.068,.092,.21)*p.reach
        move=ramp(self.progress,.86,1.)
        p.mouse_x+=(move*(8.3*activity.x+5.6*math.sin(t*2.7))-p.mouse_x)*(1-math.exp(-dt/.13))
        p.mouse_y+=(move*4.6*math.sin(t*2.4+.7)-p.mouse_y)*(1-math.exp(-dt/.13))
        if p.reach>0:
            a.lift+=.65*4*self.progress*(1-self.progress)
        if goal=='idle_normal':
            a.focus=.47*pulse(t%15,6.8,7.2,7.73,8.34)
            a.nod=.22*a.focus
        if goal=='mouse' and self.reaction:
            a.nod=.24*pulse(now-self.reaction,0,.13,.17,.39)
        volume={'克制':.68,'自然':1.,'活泼':1.2}[cfg['style']]
        for attr,delay in [('glance',.049),('focus',.075),('nod',.129),('yaw',.242),('roll',.193),
                           ('smile',.14),('cheek',.117),('lift',.108)]:
            old=getattr(p,attr)
            setattr(p,attr,old+(getattr(a,attr)*volume-old)*(1-math.exp(-dt/delay)))
        self.open+=(a.blink-self.open)*(1-math.exp(-dt/.060))
        p.blink=max(blink(now,self.last_blink,self.duration),self.open)
        self.breath+=dt/self.period
        if self.breath>=1.:
            self.breath%=1.
            self.period=self.r.uniform(3.9,5.2)
        p.breath=math.sin(2*math.pi*self.breath)*(.76+.09*math.sin(now*1.37))
        p.trail+=((p.roll+.42*p.yaw+.27*math.sin(now*.88))-p.trail)*(1-math.exp(-dt/.31))
        p.charm+=((-.45*p.roll+.42*p.breath)-p.charm)*(1-math.exp(-dt/.16))
        return p

def sample(name,t):
    """Seekable, deterministic reference performance. Matches base pose at both ends."""
    spec=SHOTS[name]
    t=max(0,min(t,spec.seconds))
    w=pulse(t,0,min(.45,spec.start),max(spec.seconds-.45,spec.end),spec.seconds)
    p=expression(name,t)
    p.breath=.85*math.sin(t*math.tau/4.7)
    p.trail=.25*math.sin(t*1.5)+.4*p.roll
    p.charm=.34*math.sin(t*1.33)
    if name=='mouse':
        p.reach=pulse(t,.08,.93,6.06,6.93)
        m=pulse(t,1,1.6,5.35,5.93)
        p.mouse_x=m*11*math.sin(t*2.8)
        p.mouse_y=m*5*math.sin(t*1.53)
        p.click=pulse(t,3.13,3.21,3.24,3.36)
        p.lift=.72*4*p.reach*(1-p.reach)
    if name=='idle_normal':
        p.focus=.47*pulse(t,6.8,7.2,7.73,8.34)
        p.nod=.22*p.focus
    if name not in ('sleep','sleepy','yawn','pet','slam'):
        p.blink=max(blink(t,1.8),blink(t,5.4,.27),blink(t,8.22))
    for k,v in vars(p).items():
        if isinstance(v,(float,int)):
            setattr(p,k,v*w)
    seq=[3,5,2,4,6,1,3,7,4,2,5,0,4,3,6,1,5,3,2]
    events=[]
    if name in TYPING:
        rate=[2.1,5.,8.4][TYPING.index(name)]
        for i in range(int(spec.seconds*rate)):
            at=.18+i/rate+.031*math.sin(i*1.4)
            if at<spec.seconds-.29:
                events.append((at,seq[i%len(seq)],.91+.12*math.sin(i*2.47),.21))
    taps(p,name,t,events)
    return p
