# Modified for WeiWei Desktop Pet v1.0.0 (2026-12-28). See NOTICE.md.
"""Windows host for the calibrated portrait. Uses GogaPet's windows and Win32 helpers."""
import ctypes
import math
import time
import subprocess
import sys
from dataclasses import replace
from pathlib import Path
from PyQt6.QtCore import QTimer, Qt, QPoint, QTime, QRect
from PyQt6.QtGui import QPainter,QIcon,QCursor
from PyQt6.QtWidgets import QApplication,QMenu,QSystemTrayIcon,QWidget,QMessageBox
from .video_pet import (VideoPetWidget,GlobalInputDetector,POINT,_enforce_win32_topmost,
                        WorkTimerCard,TodoWindow,KeySoundPlayer,VK_RETURN)
from .actions import DEFAULTS, SHOTS
from .behavior import Behavior,Activity,Animator
from .library import HOME,ROOT,ICON,discover,RenderWorker,Frames,qimage,Transport
from .preferences import Settings,theme,load,save

class ActivityDetector(GlobalInputDetector):
    """Discard label information; poll button edges without hooks or a keystroke log."""
    def __init__(self):
        super().__init__()
        self.buttons=set()
    def read(self,widget):
        e=Activity()
        down=set()
        poll=self._user32.GetAsyncKeyState
        for key in self._watched_vks:
            flags=poll(key)
            if flags & 0x8000:
                down.add(key)
                if key!=VK_RETURN:
                    e.held=True
            if flags & 0x8001 and key not in self._prev_down:
                if key==VK_RETURN:
                    e.enter=True
                else:
                    e.key=True
        self._prev_down=down
        buttons=set()
        for k in (1,2,4):
            flag=poll(k)
            if flag&0x8001 and k not in self.buttons:
                e.click=True
            if flag&0x8000:
                buttons.add(k)
        self.buttons=buttons
        pos=QCursor.pos()
        x,y=pos.x(),pos.y()
        dist=abs(x-self._prev_cursor[0])+abs(y-self._prev_cursor[1])
        self._prev_cursor=(x,y)
        self._mouse_accum=.68*self._mouse_accum+dist
        e.move=self._mouse_accum>=2
        if e.move:
            self._mouse_accum=0.
        local=widget.mapFromGlobal(pos)
        xx=local.x()*1536/widget.width()
        yy=local.y()*1536/widget.height()
        e.nearby=-175<xx<1711 and -150<yy<1630
        e.x=max(-1.,min(1.,(xx-778)/290))
        if not widget.settings['passthrough']:
            if (widget.settings['enable_petting'] and widget.pack.hit('head',xx,yy)
                    and 0<dist<widget.width()*.18 and not buttons and not e.click):
                e.pet=True
                e.move=False
            if widget.rect().contains(local):
                e.click=False
        if widget._drag_pos is not None:
            e.pet=e.move=e.click=False
        return e

def show_preview():
    command=[sys.executable,'--preview'] if getattr(sys,'frozen',False) else [str(Path(sys.executable).with_name('pythonw.exe')),str(ROOT/'silk.py'),'--preview']
    subprocess.Popen(command,cwd=ROOT)

class SilkPet(VideoPetWidget):
    # Reuse GogaPet's frame and input primitives, supply a new controller instead
    # of starting the original loader (it unconditionally opens cartoon poses).
    def __init__(self,config=None,testing=False):
        QWidget.__init__(self)
        self.testing=testing
        self.config=config or HOME/'config'
        self.path=self.config/'silk.local.json'
        self.settings=load(self.path)
        self.packs=discover()
        if not self.packs:
            raise RuntimeError('未找到有效的 skins 目录。请完整解压绿色包。')
        self._drag_pos=self._press_pos=None
        self._drag_moved=self._dbl_clicked=self._menu_open=self.paused=self.closing=False
        self.panel=None
        self._click_timer=QTimer(self)
        self._click_timer.setSingleShot(True)
        self._click_timer.setInterval(QApplication.doubleClickInterval())
        self._click_timer.timeout.connect(self.toggle_work_timer)
        self.timer_card=WorkTimerCard(self.settings)
        self.timer_card.settings_dirty.connect(self.persist)
        self.todo_win=TodoWindow(str(self.config/'todos.json'))
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setMouseTracking(True)
        self.setWindowTitle('薇薇姐 · 桌面陪伴')
        self.setWindowIcon(QIcon(str(ICON)))
        self._apply_window_flags(True)
        self.setFixedSize(self.settings['size'],self.settings['size'])
        self.restore()
        self.behavior=Behavior(self.settings)
        self.animator=Animator()
        self.input_detector=ActivityDetector()
        self.key_sound=KeySoundPlayer('off' if self.settings['muted'] else 'mahjong')
        self.worker=RenderWorker()
        self._present=QTimer(self)
        self._present.setSingleShot(True)
        self._present.setTimerType(Qt.TimerType.PreciseTimer)
        self._present.timeout.connect(self._show_ready)
        self._staged=None
        self.worker.ready.connect(self._stage)
        self.worker.failed.connect(self.fault)
        self.token=0
        self.frame=None
        self.last_request=None
        self.count=self.paints=self.ticks=0
        self.delay=0.
        self.last_goal=''
        self.was_static=False
        self.select(self.settings['skin'],False)
        if not self.path.exists() and 'slam' in self.pack.clips:
            self.settings['enter_mode']='趣味'
        self.menu=QMenu(self)
        self.menu.aboutToShow.connect(self.populate)
        self.menu.aboutToHide.connect(self.menu_end)
        self.tray=QSystemTrayIcon(self.windowIcon(),self)
        self.tray.setToolTip('薇薇姐   ·   单击显示，右键管理')
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.setContextMenu(self.menu)
        self.tray.show()
        self._topmost_timer=QTimer(self)
        self._topmost_timer.timeout.connect(self._keep_topmost)
        self._topmost_timer.start(1200)
        self.last_tick=time.perf_counter()
        self.last_render=-10.
        self._timer=QTimer(self)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.timeout.connect(self._tick)
        self._timer.start(16)
        QApplication.instance().aboutToQuit.connect(self.shutdown)

    def _apply_window_flags(self,initial=False):
        shown=self.isVisible()
        flags=Qt.WindowType.FramelessWindowHint|Qt.WindowType.Tool
        top=self.settings['always_on_top']
        for card in (self.timer_card,self.todo_win):
            visible=card.isVisible()
            card.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint,top)
            if visible:
                card.show()
        if top:
            flags|=Qt.WindowType.WindowStaysOnTopHint
        if self.settings['passthrough'] and QSystemTrayIcon.isSystemTrayAvailable():
            flags|=Qt.WindowType.WindowTransparentForInput
        else:
            self.settings['passthrough']=False
        self.setWindowFlags(flags)
        if shown:
            self.show()
    def select(self,name,persist=True):
        self.pack=self.packs.get(name) or self.packs.get('silk') or next(iter(self.packs.values()))
        self.settings['skin']=self.pack.folder.name
        self.transport=Transport(self.pack)
        self.token+=1
        self.last_request=None
        self.frame=qimage(Frames(self.pack).get(self.render_size()))
        self.update()
        if persist:
            self.persist()
    def render_size(self):
        factor={'标准':1.05,'节能':.84,'高画质':1.45}[self.settings['quality']]
        return min(1200,round(self.width()*self.devicePixelRatioF()*factor))
    def _tick(self):
        now=time.perf_counter()
        elapsed=now-self.last_tick
        self.last_tick=now
        if self.paused or self._menu_open or not self.isVisible() or self.closing:
            return
        e=self.testing() if callable(self.testing) else Activity() if self.testing else self.input_detector.read(self)
        self.advance(now,elapsed,e)
    def advance(self,now,elapsed,e):
        self.ticks+=1
        cfg=self.settings
        if not cfg['muted'] and (e.key or e.enter):
            self.key_sound.play_key('enter' if e.enter else 'normal')
        goal=self.behavior.tick(elapsed,e,video_clips=None if cfg['motion'] else self.pack.clips)
        dt=min(.12,elapsed)
        self.transport.prefer_video=not cfg['motion']
        pose=self.animator.advance(dt,goal,e,cfg) if cfg['motion'] else None
        # Keep behavior timers on wall time. After a stalled window message,
        # resume the film with one exposure instead of racing through the gap.
        film=self.transport.flow and not cfg['motion']
        self.worker.parallel=bool(film and not self.pack.flow_errors)
        if film:
            if self.transport.phase=='rest' and self.transport.waking:
                dt=min(dt,.025/cfg['speed'])
            elif cfg['quality']!='节能' or self._timer.interval()!=32:
                dt=min(dt,.031/max(1.,cfg['speed']))
            if self.worker.requests.full():
                # Both decoders busy. Keep accepting input, but stop just
                # before the next exposure rather than discard a queued hand.
                dt=min(dt,max(0.,self.transport.until_exposure(cfg['speed'])-.001))
        name,index=self.transport.update(goal,dt*cfg['speed'],e.click,e.move,dt,key=e.key or e.held)
        if not self.pack.rig or name or not cfg['motion']:
            pose=None
        else:
            pose=replace(pose)
            weight=self.transport.weight
            if weight<1:
                for k,v in vars(pose).items():
                    setattr(pose,k,tuple(i*weight for i in v) if isinstance(v,tuple) else v*weight)
        quality=cfg['quality']
        idle=goal.startswith('idle') or goal=='sleep'
        fps=(15 if idle else 30) if quality=='节能' else (30 if idle and quality=='标准' else 60)
        if pose and pose.reach and quality!='高画质':
            fps=30
        # The input goal can expire while the hand is still moving. Throttle
        # only settled idle or breathing, never the return journey.
        settled=name and (name.startswith('idle_') and not self.transport.pending
                          or self.transport.phase=='rest' and not self.transport.waking)
        eco=quality=='节能' and settled and fps==15
        interval=32 if eco or (not self.pack.clips and pose is None) else 16
        if film and not eco:
            left=self.transport.until_exposure(cfg['speed'])
            interval=max(2,min(16,math.ceil(1000*left-.12)))
        if self._timer.interval()!=interval:
            self._timer.setInterval(interval)
        # In video mode the frame index already follows the source's real timestamps.
        # Throttling again at 30 Hz drops every other frame on some Windows timer rates.
        throttle=not name or eco
        if throttle and goal==self.last_goal and not (e.key or e.enter or e.click) and now-self.last_render<.89/fps:
            return
        self.last_goal=goal
        self.last_render=now
        n=self.render_size()
        key=(name,index,n,self.token)
        if pose is not None or key!=self.last_request:
            self.worker.put(self.token,self.pack,n,name,index,pose,now)
            self.last_request=key
    def _stage(self,token,frame,stamp):
        if token!=self.token or self.closing or self.paused:
            return
        if self._staged:
            self._present.stop()
            self._show_ready()
        # Cache hits must not race the previous slow WebP decode. Hold at
        # most one early frame, with no extra delay for a late one.
        if self.transport.flow and not self.settings['motion'] and self.count:
            due=max(stamp+.027,getattr(self,'_last_show',0.)+.011)
            wait=round(1000*(due-time.perf_counter()))
            if wait>0:
                self._staged=token,frame,stamp
                self._present.start(wait)
                return
        self.receive(token,frame,stamp)

    def _show_ready(self):
        job,self._staged=self._staged,None
        if job:self.receive(*job)

    def receive(self,token,frame,stamp):
        if token!=self.token or self.closing or self.paused:
            return
        self.frame=frame
        self._last_show=time.perf_counter()
        self.delay=(time.perf_counter()-stamp)*1000
        self.count+=1
        self.update()
    def fault(self,token,name,error):
        if token==self.token:
            self.pack.failures[name]=error
            if name:
                self.pack.clips.pop(name,None)
            else:
                self.pack.rig=False
            self.transport=Transport(self.pack)
            self.last_request=None
            self.tray.setToolTip('薇薇姐 · 动作已安全回退，请检查素材')
    def paintEvent(self,event):
        if not self.frame:
            return
        painter=QPainter(self)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.drawImage(self.rect(),self.frame)
        painter.end()
        self.paints+=1
    def leaveEvent(self,event):
        QWidget.leaveEvent(self,event)
    def mousePressEvent(self,event):
        if event.button()==Qt.MouseButton.RightButton:
            self.menu.popup(event.globalPosition().toPoint())
            event.accept()
        elif event.button()==Qt.MouseButton.LeftButton:
            self._press_pos=event.globalPosition().toPoint()
            self._drag_pos=self._press_pos-self.frameGeometry().topLeft()
            self._drag_moved=self._dbl_clicked=False
            event.accept()
    def mouseReleaseEvent(self,event):
        if event.button()!=Qt.MouseButton.LeftButton:
            return
        lx,ly=event.position().x()*1536/self.width(),event.position().y()*1536/self.height()
        if self._drag_moved:
            self.restore([self.x(),self.y()])
            self.persist()
        elif not self._dbl_clicked:
            if self.pack.hit('cheeks',lx,ly):
                self.behavior.tick(0,Activity(cheek=True))
            else:
                self._click_timer.start()
        self._drag_pos=self._press_pos=None
        self._drag_moved=self._dbl_clicked=False
        event.accept()
    def wheelEvent(self,event):
        self.set_pet_size(self.width()+round(event.angleDelta().y()/10))
        event.accept()
    def restore(self,pos=None):
        pos=pos if pos is not None else self.settings.get('pos')
        screen=QApplication.primaryScreen()
        if pos:
            rect=QRect(*pos,self.width(),self.height())
            options=[s.availableGeometry().intersected(rect) for s in QApplication.screens()]
            if any(g.width()>=min(self.width()//2,130) and g.height()>=min(self.height()//2,130) for g in options):
                self.move(*pos)
                return
        g=screen.availableGeometry()
        self.move(g.right()-self.width()-18,max(g.top(),g.bottom()-self.height()-6))
    def _position_timer_card(self):
        self.timer_card.adjustSize()
        self.place(self.timer_card)
    def place(self,card):
        g=self.screen().availableGeometry()
        x=self.x()+(self.width()-card.width())//2
        y=self.y()-card.height()+6
        if y<g.top():
            x=self.x()-card.width()-12
            y=self.y()+self.height()-card.height()
            if x<g.left():
                x=self.x()+self.width()+12
        card.move(max(g.left(),min(x,g.right()-card.width())),max(g.top(),min(y,g.bottom()-card.height())))
    def toggle_todo_list(self):
        super().toggle_todo_list()
        if self.todo_win.isVisible():
            self.place(self.todo_win)
    def set_pet_size(self,n):
        n=max(160,min(n,1000))
        diff=self.width()-n
        self.setFixedSize(n,n)
        self.settings['size']=n
        self.restore([self.x()+diff//2,self.y()+diff])
        if self.timer_card.isVisible():
            self.place(self.timer_card)
        self.token+=1
        self.persist()
    def apply(self,values,reset=False):
        cfg=self.settings
        cfg.update(values)
        if reset:
            self.select('silk',False)
            self.restore([])
        self.set_pet_size(cfg['size'])
        self._apply_window_flags()
        if reset:
            self.restore([])
        self.timer_card.time_edit.setTime(QTime.fromString(cfg['off_work_time'],'HH:mm'))
        self.key_sound.set_theme('off' if cfg['muted'] else 'mahjong')
        self.persist()
    def persist(self):
        self.settings['pos']=[self.x(),self.y()]
        try:
            save(self.path,self.settings)
        except OSError as exc:
            if not self.closing and not self.testing:
                self.tray.showMessage('薇薇姐 · 设置未保存',str(exc))
    def configure(self):
        if self.panel and self.panel.isVisible():
            self.panel.activateWindow()
            return
        self.panel=Settings(self)
        self.panel.show()
        self.panel.raise_()
        self.panel.activateWindow()
    def menu_end(self):
        self._menu_open=False
        self.last_tick=time.perf_counter()
    def toggle_pause(self):
        self.paused=not self.paused
        self.last_request=None
    def show_heart(self):
        self._gesture('heart')

    def show_cheek(self):
        self._gesture('cheek')

    def show_wave(self):
        self._gesture('wave')

    def show_sleep(self):
        self._gesture('sleep')

    def _gesture(self,name):
        # A single selection survives the hand's normal return to the keyboard.
        if self.paused or name not in self.pack.clips or name in (self.transport.name,self.transport.pending):
            return
        if not self.isVisible():
            self.show()
        self.transport.pending=name
        self.last_tick=time.perf_counter()

    def populate(self):
        self._menu_open=True
        menu=self.menu
        menu.clear()
        menu.setStyleSheet(theme(self.settings['theme']))
        def add(title,fn,check=None,parent=menu):
            a=parent.addAction(title)
            if check is not None:
                a.setCheckable(True)
                a.setChecked(check)
            a.triggered.connect(lambda _:fn())
        playing=self.transport.name
        title=SHOTS[playing].title if playing else ('旧版 · '+SHOTS[self.behavior.goal].title if self.settings['motion'] else '基准图 · 待接入视频')
        menu.addAction('薇薇姐   /   '+title).setEnabled(False)
        for name,slot in (('wave',self.show_wave),('sleep',self.show_sleep),('cheek',self.show_cheek),('heart',self.show_heart)):
            if name in self.pack.clips:
                gesture=menu.addAction('趴桌休息' if name=='sleep' else SHOTS[name].title)
                gesture.setEnabled(not self.paused and name not in (playing,self.transport.pending))
                gesture.triggered.connect(slot)
        add('偏好设置…',self.configure)
        add('工作计时与倒计时',self.toggle_work_timer)
        add('今日待办',self.toggle_todo_list)
        menu.addSeparator()
        sub=menu.addMenu('人物与动作')
        for k,v in self.packs.items():
            add(v.name,lambda k=k:self.select(k),k==self.settings['skin'],sub)
        sub.addSeparator()
        add('刷新素材',self.reload,None,sub)
        add('动画工作台…',show_preview,None,sub)
        sub=menu.addMenu('尺寸与位置')
        for n in (200,300,382,480,600,800):
            add(str(n)+' px',lambda n=n:self.set_pet_size(n),self.width()==n,sub)
        add('回到主屏右下角',self.home,None,sub)
        for key,title in [('always_on_top','窗口置顶'),('passthrough','鼠标穿透'),('muted','静音')]:
            add(title,lambda k=key:self.apply({k:not self.settings[k]}),self.settings[key])
        menu.addSeparator()
        add('继续播放' if self.paused else '暂停动画',self.toggle_pause)
        add('隐藏人物' if self.isVisible() else '显示人物',self.hide if self.isVisible() else self.show)
        add('退出薇薇姐',self.quit_app)
    def home(self):
        self.restore([])
        self.show()
        self.persist()
    def reload(self):
        packs=discover()
        if packs:
            self.packs=packs
            self.select(self.settings['skin'])
    def shutdown(self):
        if self.closing:
            return
        self.closing=True
        self._staged=None
        for timer in (self._timer,self._topmost_timer,self._click_timer,self._present):
            timer.stop()
        self.worker.stop()
        self.tray.hide()
        self.input_detector.stop()
        self.key_sound.close()
        self.timer_card.close()
        self.todo_win.close()
        self.persist()
    def closeEvent(self,event):
        self.quit_app()
        event.accept()
    def quit_app(self):
        self.shutdown()
        QApplication.quit()
