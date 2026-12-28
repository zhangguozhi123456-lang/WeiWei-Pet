# Modified for WeiWei Desktop Pet v1.0.0 (2026-12-28). See NOTICE.md.
"""Independent local inspection console with a seekable and a live simulation mode."""
import os,time
import bisect
import psutil
import numpy as np
from PyQt6.QtCore import Qt,QTimer,QRect,QPoint
from PyQt6.QtGui import QColor,QPainter,QPen,QShortcut,QKeySequence
from PyQt6.QtWidgets import (QMainWindow,QLabel,QWidget,QPushButton,QHBoxLayout,QVBoxLayout,
                             QCheckBox,QSlider,QComboBox,QListWidget,QFileDialog,QFrame,QMessageBox)
from .library import discover,Frames,qimage,Transport
from .preferences import theme,label
from .actions import SHOTS,DEFAULTS
from .behavior import Behavior,Activity

class Stage(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(360,360)
        self.out=None
        self.ref=None
        self.bg=0
        self.anchors={}
        self.showpoints=False
    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect=self.rect()
        if self.bg==0:
            p.fillRect(rect,QColor('#e9e8ed'))
            for y in range(0,self.height(),19):
                for x in range((y//19)%2*19,self.width(),38):
                    p.fillRect(x,y,19,19,QColor('#f4f3f6'))
        else:
            p.fillRect(rect,QColor(['','#000000','#ffffff','#808080','#365a96','#266456'][self.bg]))
        size=min(rect.width(),rect.height())
        dst=QRect((self.width()-size)//2,(self.height()-size)//2,size,size)
        if self.ref is not None:
            side=min(self.width()//2,self.height())
            dst=QRect(self.width()//2,(self.height()-side)//2,side,side)
            p.drawImage(dst.translated(-side,0),self.ref)
            p.setPen(QColor('#897a99'))
            p.drawLine(dst.left(),0,dst.left(),self.height())
        if self.out is not None:
            p.drawImage(dst,self.out)
        if self.showpoints:
            for title,(xx,yy) in self.anchors.items():
                center=dst.topLeft()+QPoint(round(xx*dst.width()/1536),round(yy*dst.height()/1536))
                p.setPen(QPen(QColor('#fffdfa'),1.6))
                p.setBrush(QColor('#d04569'))
                p.drawEllipse(center,4,4)
                caption=QRect(center.x()+6,center.y()-10,len(title)*13+10,20)
                p.fillRect(caption,QColor('#bb392541'))
                p.drawText(caption,Qt.AlignmentFlag.AlignCenter,title)
        p.end()

def button(text,fn):
    b=QPushButton(text)
    b.clicked.connect(lambda _:fn())
    return b

class Inspector(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('薇薇姐   ·   动画工作台')
        self.setStyleSheet(theme('浅色'))
        self.resize(1030,805)
        self.packs={k:p for k,p in discover().items() if p.clips}
        if not self.packs:
            hint=QLabel('没有可播放的动画，请检查皮肤素材后重新打开工作台。')
            hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.setCentralWidget(hint)
            self.resize(490,180)
            return
        self.pack=self.packs.get('silk') or next(iter(self.packs.values()))
        self.frames=Frames(self.pack,100)
        self.last=time.perf_counter()
        self.stats_at=self.last
        self.proc=psutil.Process()
        self.proc.cpu_percent()
        self.draws=0
        self.speed=1.
        self.name=None
        self.live=False
        self.playing=True
        self.at=0.
        self.old=None
        self.live_frame=None
        self.cfg=dict(DEFAULTS,greet=False,off_enabled=False,sleep_enabled=False,
                      sleepy_enabled=False,frequency=0.,chance=0)
        body=QWidget()
        body.setObjectName('body')
        self.setCentralWidget(body)
        layout=QHBoxLayout(body)
        layout.setContentsMargins(18,18,18,15)
        layout.setSpacing(19)
        sidebar=QVBoxLayout()
        layout.addLayout(sidebar)
        sidebar.addWidget(label('薇薇姐   /   动画工作台','title'))
        if len(self.packs)>1:
            self.skin=QComboBox()
            for key,pack in self.packs.items():
                self.skin.addItem(pack.name,key)
            self.skin.setCurrentIndex(self.skin.findData(self.pack.folder.name))
            self.skin.currentIndexChanged.connect(self.select_pack)
            sidebar.addWidget(self.skin)
        self.summary=label('')
        sidebar.addWidget(self.summary)
        self.list=QListWidget()
        self.list.setFixedWidth(215)
        self.list.setStyleSheet('QListWidget::item { padding: 12px 14px; }')
        self.list.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        sidebar.addWidget(self.list)
        self.list.currentRowChanged.connect(self.choose)
        self.list.itemClicked.connect(self.clicked)
        right=QVBoxLayout()
        right.setSpacing(10)
        layout.addLayout(right,1)
        head=QHBoxLayout()
        self.title=label('','title')
        self.kind=label('')
        head.addWidget(self.title)
        head.addWidget(self.kind)
        head.addStretch()
        self.points=QCheckBox('基准锚点')
        self.points.toggled.connect(self.toggle_points)
        head.addWidget(self.points)
        self.color=QComboBox()
        self.color.addItems(['透明网格','纯黑','纯白','中灰','深蓝','松绿'])
        self.color.currentIndexChanged.connect(self.background)
        head.addWidget(self.color)
        right.addLayout(head)
        self.stage=Stage()
        right.addWidget(self.stage,1)
        self.timeline=QSlider(Qt.Orientation.Horizontal)
        self.timeline.valueChanged.connect(self.seek)
        right.addWidget(self.timeline)
        row=QHBoxLayout()
        right.addLayout(row)
        row.addWidget(button('首帧',lambda:self.go(0)))
        row.addWidget(button('−1',lambda:self.go(self.index-1)))
        self.play=button('暂停',self.toggle)
        self.play.setObjectName('primary')
        row.addWidget(self.play)
        row.addWidget(button('+1',lambda:self.go(self.index+1)))
        row.addWidget(button('尾帧',lambda:self.go(self.total-1)))
        self.loop=QCheckBox('循环')
        self.loop.setChecked(True)
        row.addWidget(self.loop)
        self.rate=QComboBox()
        self.rate.addItems(['0.25 ×','0.5 ×','1 ×','2 ×'])
        self.rate.setCurrentIndex(2)
        self.rate.currentIndexChanged.connect(self.change_rate)
        row.addWidget(self.rate)
        row.addStretch()
        self.counter=label('')
        row.addWidget(self.counter)
        low=QFrame()
        low.setObjectName('card')
        controls=QVBoxLayout(low)
        controls.setContentsMargins(14,11,14,11)
        test=QHBoxLayout()
        test.addWidget(label('模拟输入'))
        self.sim_buttons={}
        for title,cmd in [('键盘','key'),('移动','move'),('单击','click'),('回车','enter'),('摸头','pet'),('交替','mixed')]:
            btn=button(title,lambda cmd=cmd:self.simulate(cmd))
            self.sim_buttons[cmd]=btn
            test.addWidget(btn)
        test.addStretch()
        self.back=button('返回单段',lambda:self.choose(self.list.currentRow()))
        test.addWidget(self.back)
        self.inputs=low
        controls.addLayout(test)
        right.addWidget(low)
        self.compare=QCheckBox('左侧对照')
        self.compare.toggled.connect(self.redraw)
        self.load_ref=button('载入对照图…',self.compare_with)
        self.load_ref.hide()
        self.compare.toggled.connect(self.load_ref.setVisible)
        sidebar.addWidget(self.compare)
        sidebar.addWidget(self.load_ref)
        status=QHBoxLayout()
        self.notice=label('')
        status.addWidget(self.notice)
        status.addStretch()
        self.metrics=label('')
        status.addWidget(self.metrics)
        right.addLayout(status)
        self.timer=QTimer(self)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self.tick)
        self.timer.start(16)
        self.fill()
        for key,fn in [('Space',self.toggle),('Left',lambda:self.go(self.index-1)),('Right',lambda:self.go(self.index+1))]:
            shortcut=QShortcut(QKeySequence(key),self)
            shortcut.activated.connect(fn)
    def change_rate(self,i):
        self.speed=(.25,.5,1.,2.)[i]
        self.last=time.perf_counter()
    def background(self,i):
        self.stage.bg=i
        self.stage.update()
    def toggle_points(self,checked):
        self.stage.showpoints=checked
        self.stage.update()
    def fill(self):
        # One index space for selection, stepping, and leaving simulation.
        self.names=tuple(name for name in SHOTS if name in self.pack.clips)
        self.list.blockSignals(True)
        self.list.clear()
        for name in self.names:
            seconds=self.pack.clips[name].times[-1]
            title=SHOTS[name].title.ljust(4,'　')
            self.list.addItem(f'{title}     {seconds:.2f} 秒')
            self.list.item(self.list.count()-1).setToolTip(self.pack.label(name))
        self.list.setCurrentRow(0)
        self.list.blockSignals(False)
        self.summary.setText(f'{len(self.names)} 个动作')
        self.points.setVisible(bool(self.pack.meta.get('anchors')))
        self.points.setChecked(False)
        have=self.pack.clips
        self.cfg['enter_mode']='趣味' if 'slam' in have else '日常'
        commands={'key':'typing_normal','move':'mouse','click':'mouse',
                  'enter':'slam' if 'slam' in have else 'enter','pet':'pet'}
        available={k for k,v in commands.items() if v in have}
        if len(available)==len(commands):
            available.add('mixed')
        self.inputs.setVisible(bool(available) and 'idle_normal' in have)
        for key,btn in self.sim_buttons.items():
            btn.setVisible(key in available)
        self.choose(0)
    def select_pack(self):
        self.frames.close()
        self.pack=self.packs[self.skin.currentData()]
        self.frames=Frames(self.pack,100)
        self.fill()
    def clicked(self,item):
        if self.live:
            self.choose(self.list.row(item))
    def choose(self,i):
        if not 0<=i<len(self.names):
            return
        self.list.blockSignals(True)
        self.list.setCurrentRow(i)
        self.list.blockSignals(False)
        self.name=self.names[i]
        self.live=False
        self.live_frame=None
        self.back.hide()
        self.loop.setEnabled(True)
        self.timeline.setEnabled(True)
        self.playing=True
        self.play.setText('暂停')
        self.at=0.
        self.stamp=None
        self.redraw()
        self.last=time.perf_counter()
    def describe(self,name):
        self.name=name
        c=self.pack.clips[name]
        self.fps=c.fps
        self.total=c.count
        self.timeline.blockSignals(True)
        self.timeline.setRange(0,self.total-1)
        self.timeline.blockSignals(False)
        self.title.setText(SHOTS[name].title)
        self.kind.setText('模拟 · '+self.sim_buttons[self.cmd].text() if self.live else '单段预览')
        text=f'原片 {self.fps:g} fps'
        if self.compare.isChecked():
            text=('左侧为本地对照图' if self.old else '左侧为基准图')+'    ·    '+text
        self.notice.setText(text)
    @property
    def index(self):
        times=self.pack.clips[self.name].times
        return min(self.total-1,max(0,bisect.bisect_right(times,self.at)-1))
    def toggle(self):
        self.playing=not self.playing
        self.play.setText('暂停' if self.playing else '播放')
    def go(self,index):
        if self.live:
            self.choose(self.names.index(self.name))
        self.playing=False
        self.play.setText('播放')
        i=max(0,min(index,self.total-1))
        self.at=self.pack.clips[self.name].times[i]
        self.redraw()
    def seek(self,i):
        if not self.live:
            self.go(i)
    def compare_with(self):
        from PIL import Image
        file,_=QFileDialog.getOpenFileName(self,'选择本地对照素材',str(self.pack.folder),'WebP 或 PNG (*.webp *.png)')
        if file:
            try:
                image=Image.open(file)
                if self.old:
                    self.old.close()
                self.old=image
                self.compare.setChecked(True)
                self.redraw()
            except Exception as exc:
                QMessageBox.warning(self,'载入失败',str(exc))
    def simulate(self,cmd):
        if not self.live:
            self.brain=Behavior(self.cfg,42)
            self.transport=Transport(self.pack)
        self.live=True
        self.back.show()
        self.loop.setEnabled(False)
        self.timeline.setEnabled(False)
        self.last=time.perf_counter()
        self.playing=True
        self.play.setText('暂停')
        self.cmd=cmd
        self.simtime=0.
        self.last_cmd=None
        self.fire=-1.
    def tick(self):
        now=time.perf_counter()
        dt=min(.16,now-self.last)*self.speed
        self.last=now
        if now-self.stats_at>=1:
            self.metrics.setText(f'预览 {self.draws/(now-self.stats_at):.1f} fps    CPU {self.proc.cpu_percent()/os.cpu_count():.1f}%    {self.proc.memory_info().rss/1048576:.0f} MB')
            self.draws=0
            self.stats_at=now
        if not self.playing:
            return
        if self.live:
            self.simtime+=dt
            e=Activity(x=-.69)
            cmd=self.cmd
            if cmd=='mixed':
                cmd=('key','move','key','enter','pet','click')[int(self.simtime/1.5)%6]
            # The previous one-shot's quiet period must not swallow the
            # next keyboard or pointer event in the mixed preview.
            if cmd!=self.last_cmd:
                self.last_cmd=cmd
                self.fire=self.simtime
            if self.simtime>=self.fire and (self.simtime<2.1 or self.cmd=='mixed'):
                setattr(e,cmd,True)
                self.fire=self.simtime+(.117 if cmd not in ('enter','click') else 2.2)
            goal=self.brain.tick(dt,e,video_clips=self.pack.clips)
            name,index=self.transport.update(goal,dt,e.click,e.move,key=e.key)
            if name not in self.pack.clips:
                return
            self.live_frame=(name,index)
            clip=self.pack.clips[name]
            slot=index if index<clip.count else int(self.transport.at)
            self.at=clip.times[max(0,min(clip.count-1,slot))]
            self.redraw()
        else:
            self.at+=dt
            end=self.pack.clips[self.name].times[-1]
            if self.at>=end:
                if self.loop.isChecked():
                    self.at%=end
                else:
                    self.go(self.total-1)
                    return
            if self.stamp!=self.index:
                self.redraw()
    def redraw(self,*_):
        # A composed click or transition has its own frame code. Repainting
        # a paused simulation must preserve it when comparison is toggled.
        if self.live and self.live_frame is not None:
            name,index=self.live_frame
            self.describe(name)
        else:
            self.describe(self.name)
            name,index=self.name,self.index
        n=min(1040,max(360,round(self.stage.height()*self.devicePixelRatioF())))
        try:
            arr=self.frames.get(n,name,index)
            self.stage.out=qimage(arr)
            self.stage.ref=None
            if self.compare.isChecked():
                if self.old:
                    from .video_pet import _rgba_to_premult
                    self.old.seek(min(self.old.n_frames-1,int(self.index*self.old.n_frames/self.total)))
                    self.stage.ref=qimage(_rgba_to_premult(np.asarray(self.old.convert('RGBA'))))
                else:
                    self.stage.ref=qimage(self.frames.get(n))
        except Exception:
            self.playing=False
            self.play.setText('播放')
            self.notice.setText('读取失败，已退回基准')
            self.stage.out=qimage(self.frames.get(n))
        self.stage.anchors=self.pack.meta.get('anchors',{})
        self.stage.update()
        self.timeline.blockSignals(True)
        self.timeline.setValue(self.index)
        self.timeline.blockSignals(False)
        self.stamp=self.index
        self.draws+=1
        self.counter.setText(f'{self.at:.2f} 秒   ·   {self.index+1} / {self.total} 帧')
    def closeEvent(self,event):
        if not self.packs:
            event.accept()
            return
        self.timer.stop()
        self.frames.close()
        if self.old:
            self.old.close()
        event.accept()
