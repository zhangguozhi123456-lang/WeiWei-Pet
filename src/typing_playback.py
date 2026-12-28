"""Timed forward routes through a pre-edited two-hand keyboard performance."""

from dataclasses import dataclass
import math
from .transition_data import BASE, TYPE


@dataclass
class TypingPlayer:
    clip: object
    rng: object
    cut: object = None
    index: int = 0
    seconds: float = 0.
    link_at: int = 0
    tempo: float = 1.
    last_repeat: int = -1
    shorter: int = -1
    taking_exit: bool = False
    joining: str = 'entry'
    routes: object = None
    track: str = ''
    requested: str = ''
    bridge: object = None
    bridge_at: int = 0
    transfer: object = None

    def __post_init__(self):
        # First pass always includes the real look up at the screen.
        if self.cut is not None:
            self.index = self.cut.target

    @property
    def phase(self):
        if self.bridge:
            return 'connect'
        if self.cut is not None:
            return self.joining
        if self.taking_exit or self.index >= self.clip.end:
            return 'exit'
        return 'enter' if self.index < self.clip.first else 'loop'

    @property
    def image(self):
        if self.bridge:
            return BASE + self.bridge.start + self.bridge_at
        if self.cut is not None:
            return self.clip.count + self.cut.start + self.link_at
        return self.index

    def jump(self, cut, why):
        self.cut = cut
        self.joining = why
        self.link_at = 0
        self.index = cut.target

    def choose_length(self, origin):
        # A short phrase may postpone the upward glance once, never forever.
        self.shorter = -1
        if origin == self.clip.end-1:
            alternates = [i for i in self.clip.cuts.repeat if i != origin]
            self.shorter = self.rng.choice(alternates+[-1])

    def next_frame(self, active):
        if self.cut is not None:
            self.link_at += 1
            if self.link_at >= self.cut.count:
                self.cut = None
            return
        cuts = self.clip.cuts
        i = self.index
        if self.taking_exit or i >= self.clip.end:
            if active and i in cuts.resume:
                self.taking_exit = False
                self.shorter = -1
                self.jump(cuts.resume[i], 'resume')
            else:
                self.index += 1
        elif not active and i in cuts.release and not (self.routes and self.track==TYPE):
            self.taking_exit = True
            self.jump(cuts.release[i], 'release')
        elif active and i in cuts.repeat and (i == self.shorter or i == self.clip.end-1):
            self.last_repeat = i
            self.jump(cuts.repeat[i], 'repeat')
            self.choose_length(i)
        else:
            self.index += 1
            if self.index >= self.clip.end:
                self.taking_exit = True

    def target_speed(self, goal, active):
        # A fresh key changes the tempo, never the source position. A short
        # connection always completes, even on a direction change mid-frame.
        pace = {'typing_slow':.85,'typing_normal':1.,'typing_fast':1.19}
        target = pace.get(goal,1.) if self.phase=='loop' else 1.
        if not active and self.cut is None and self.index < 111:
            target = 1.23
        return target

    def connection(self, active):
        # A recorded release can be shortened only at a reviewed pose.
        # Resuming mid-release follows a separate forward path.
        if self.track != TYPE:
            return None
        if not active and self.requested != self.track:
            cross = self.routes.joins.get((self.track, self.index, self.requested))
            if cross:
                return cross
        route = self.routes.joins.get((self.track, self.index, self.track))
        if route and (route.target < self.index) == active:
            return route
        return None

    def advance(self, dt, goal, active):
        target = self.target_speed(goal, active)
        self.tempo += (target-self.tempo) * (1.-math.exp(-9.*dt))
        self.seconds += dt*self.tempo
        while self.index < self.clip.count:
            length = (1./self.clip.fps if self.cut or self.bridge else
                      self.clip.times[self.index+1]-self.clip.times[self.index])
            if self.seconds+1.e-9 < length:
                return True
            self.seconds = max(0., self.seconds-length)
            if self.bridge:
                self.bridge_at += 1
                if self.bridge_at == self.bridge.count:
                    route, self.bridge = self.bridge, None
                    if route.destination != self.track:
                        self.transfer = route
                        return False
                    self.index = route.target
                    self.taking_exit = self.index >= self.clip.end
                    self.shorter = -1
                continue
            if self.routes and not self.cut:
                self.bridge = self.connection(active)
                if self.bridge:
                    self.bridge_at = 0
                    continue
            self.next_frame(active)
        return False

class MousePlayer(TypingPlayer):
    """A recorded grip, sweeps and two natural presses. Never rewind a click."""
    pressing = False

    def press(self):
        # A late click during release must not force an entire second sweep.
        self.pressing = self.index <= max(self.clip.cuts.presses, default=-1)
        self.shorter = -1

    def cancel_if_switching(self, switching):
        if switching:
            self.pressing = False

    def next_frame(self, active):
        # Brief clicks take the matching grip directly into the recorded tap.
        # While the cursor keeps moving, leave the original sweep intact.
        if self.pressing and not active and self.cut is None and self.index in self.clip.cuts.press:
            self.jump(self.clip.cuts.press[self.index], 'press')
            return
        if self.cut is None and self.index in self.clip.cuts.presses:
            self.pressing = False
        super().next_frame(active or self.pressing)

    def target_speed(self, goal, active):
        if self.cut:
            return 1.
        if not active:
            return 1.24 if self.index < self.clip.count-9 else 1.
        if self.pressing and self.phase=='loop':
            return 1.09
        return 1.
