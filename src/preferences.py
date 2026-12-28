# Modified for WeiWei Desktop Pet v1.0.0 (2026-12-28). See NOTICE.md.
import json
import sys
import winreg
from pathlib import Path
from PyQt6.QtCore import Qt,QTime
from PyQt6.QtWidgets import (QApplication,QCheckBox,QComboBox,QDialog,QFormLayout,QHBoxLayout,
    QLabel,QPushButton,QSpinBox,QTabWidget,QTimeEdit,QVBoxLayout,QWidget,QMessageBox)
from .actions import DEFAULTS

RUN=r'Software\Microsoft\Windows\CurrentVersion\Run'
ENTRY='WeiWeiDesktopPet'
def startup_command():
    if getattr(sys,'frozen',False):
        return '"'+sys.executable+'"'
    return '"'+str(Path(sys.executable).with_name('pythonw.exe'))+'" "'+str(Path(__file__).resolve().parents[1]/'silk.py')+'"'

def autostart():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,RUN) as key:
            return winreg.QueryValueEx(key,ENTRY)[0]==startup_command()
    except OSError:
        return False

def set_startup(on):
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER,RUN,0,winreg.KEY_SET_VALUE|winreg.KEY_QUERY_VALUE) as key:
        if on:
            winreg.SetValueEx(key,ENTRY,0,winreg.REG_SZ,startup_command())
        elif autostart():
            winreg.DeleteValue(key,ENTRY)

# The workbench still has its own layered preview. Its controls and the
# unfilmed timers are not desktop preferences, even in an old settings file.
RETIRED=frozenset(('style','motion','reach','off_enabled','sleepy_enabled',
                   'sleepy_time','glance_after','stretch_after'))

def load(path):
    cfg=DEFAULTS.copy()
    cfg.update(motion=False,off_enabled=False,sleepy_enabled=False,
               glance_after=0,stretch_after=0)
    try:
        data=json.loads(path.read_text('utf-8-sig'))
        if isinstance(data,dict):
            for k,v in data.items():
                if k in RETIRED:
                    continue
                if k=='frequency' and type(v) in (int,float) and v in (0,.5,1,1.65):
                    # Only on/off affects filmed idle cues. Preserve disabled
                    # timers as well as the intervals for the next re-enable.
                    cfg[k]=float(bool(v))
                elif (k in cfg and type(cfg[k])==type(v)) or k in ('work_accum_sec','work_start_ts','work_start_date','work_paused','timer_mode'):
                    cfg[k]=v
            pos=data.get('pos')
            if isinstance(pos,list) and len(pos)==2 and all(type(a)==int and abs(a)<100000 for a in pos):
                cfg['pos']=pos
    except (ValueError,OSError):
        pass
    for k in ('off_work_time','sleep_time'):
        if not QTime.fromString(cfg[k],'HH:mm').isValid():
            cfg[k]=DEFAULTS[k]
    cfg['size']=max(160,min(1000,cfg['size']))
    for k,allowed in OPTIONS.items():
        if cfg[k] not in allowed.values():
            cfg[k]=DEFAULTS[k]
    return cfg

def save(path,cfg):
    path.parent.mkdir(exist_ok=True,parents=True)
    cfg={k:v for k,v in cfg.items() if k not in RETIRED}
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(cfg,indent=2,ensure_ascii=False),'utf8')
    temp.replace(path)

OPTIONS={
    'quality':{i:i for i in ['节能','标准','高画质']},
    'theme':{i:i for i in ['跟随系统','浅色','深色']},
    'enter_mode':{'普通打字':'日常','趣味合击':'趣味'},
    'speed':{str(s)+' ×':s for s in [.5,.75,1.,1.25,1.5,2.]},
}

def theme(mode):
    dark=mode=='深色' or (mode=='跟随系统' and QApplication.styleHints().colorScheme()==Qt.ColorScheme.Dark)
    if dark:
        bg,card,ink,muted,line,hover,accent='#1b1c23','#24262f','#f3f1f6','#b3afc1','#3a3c47','#393649','#795b94'
    else:
        bg,card,ink,muted,line,hover,accent='#f6f6f9','#ffffff','#262335','#686477','#e3e1e9','#f0ebf6','#674a80'
    return f"""
    QDialog, QMainWindow, QWidget#body {{background:{bg};}}
    QWidget {{color:{ink}; font-family:"Microsoft YaHei UI"; font-size:13px;}}
    QMenu {{background:{card}; border:1px solid {line};padding:6px;}}
    QMenu::item {{padding:7px 28px 7px 16px; border-radius:5px;}}
    QMenu::item:selected,QPushButton:hover,QListWidget::item:hover {{background:{hover};}}
    QMenu::separator {{height:1px;background:{line};margin:5px 8px;}}
    QMenu::item:disabled {{color:{muted};}}
    QTabWidget::pane,QFrame#card,QListWidget {{background:{card};border:1px solid {line};border-radius:12px;}}
    QTabBar::tab {{padding:9px 19px;color:{muted};border-radius:6px; margin:1px 3px 7px 0;}}
    QTabBar::tab:selected,QListWidget::item:selected {{background:{hover};color:{ink};font-weight:600;}}
    QLineEdit,QTimeEdit,QSpinBox,QComboBox,QPushButton {{background:{card};border:1px solid {line};border-radius:7px; padding:6px 11px;min-height:19px;}}
    QComboBox QAbstractItemView {{background:{card};color:{ink};selection-background-color:{hover};selection-color:{ink};}}
    QComboBox::drop-down {{border:none;width:26px;}}
    QTabWidget::tab-bar {{left:2px;}}
    QPushButton#primary {{color:white;background:{accent};border:1px solid {accent};font-weight:600;}}
    QPushButton#primary:hover {{background:#85669c;}}
    QLabel#title {{font-size:21px;font-weight:600;}}
    QLabel#small {{font-size:12px;color:{muted};}}
    QLabel#eyebrow {{font-size:11px;letter-spacing:2px;font-weight:600;color:{muted};}}
    QCheckBox {{spacing:9px;}} QCheckBox::indicator {{width:17px;height:17px;}}
    QListWidget {{padding:5px;outline:none;}} QListWidget::item {{padding:7px;border-radius:6px;}}
    QSlider::groove:horizontal {{height:4px;background:{line};border-radius:2px;}}
    QSlider::sub-page:horizontal {{background:{accent};border-radius:2px;}}
    QSlider::handle:horizontal {{width:14px;margin:-5px 0;background:{accent};border-radius:7px;}}
    QToolTip {{background:{card};color:{ink};border:1px solid {line};}}
    """

def label(text,name='small'):
    w=QLabel(text)
    w.setObjectName(name)
    return w

class Settings(QDialog):
    def __init__(self,host):
        super().__init__()
        self.host=host
        self.widgets={}
        self.setWindowTitle('薇薇姐  ·  偏好设置')
        self.setWindowIcon(host.windowIcon())
        self.setStyleSheet(theme(host.settings['theme']))
        self.setMinimumWidth(478)
        box=QVBoxLayout(self)
        box.setSpacing(12)
        box.setContentsMargins(22,20,22,20)
        box.addWidget(label('薇薇姐   /   偏好设置','title'))
        box.addWidget(label('仅在本机生效    ·    可从托盘恢复窗口与鼠标交互'))
        self.tabs=QTabWidget()
        box.addWidget(self.tabs)
        self.sheet('外观')
        self.number('size','人物尺寸',160,1000,' px')
        self.choice('quality','绘制质量')
        self.choice('theme','配色')
        self.check('always_on_top','窗口置顶')
        self.check('passthrough','鼠标穿透')
        self.check('muted','静音')
        self.check('auto','登录 Windows 时启动')
        self.sheet('动作')
        self.choice('speed','播放速度')
        self.choice('enter_mode','按下回车')
        self.number('chance','连续互动后比心概率',0,100,' %')
        self.check('greet','启动时挥手问好')
        self.check('enable_petting','允许轻抚头顶')
        self.widgets['enable_petting'].setToolTip('开启鼠标穿透时暂停轻抚互动。')
        self.form.addRow(label('鼠标点击跟随实际操作，不受播放速度影响。'))
        self.sheet('作息')
        self.time_field('off_work_time','下班时间')
        self.widgets['off_work_time'].setToolTip('用于工作计时卡片的下班倒计时。')
        self.time_field('sleep_time','夜间休息','sleep_enabled')
        self.check('frequency','空闲时随机托腮或小睡')
        for k,t in [('cheek_after','空闲后尝试托腮'),('nap_after','空闲后尝试小睡')]:
            self.number(k,t,0,86400,' 秒')
            self.widgets[k].setSpecialValueText('关闭')
        self.form.addRow(label('设为 0 秒可单独关闭。夜间休息独立生效。'))
        for key in ('frequency','sleep_enabled','passthrough'):
            self.widgets[key].toggled.connect(self.sync_controls)
        foot=QHBoxLayout()
        for title,fn in [('恢复默认',self.reset),('取消',self.reject),('保存',self.commit)]:
            b=QPushButton(title)
            b.clicked.connect(fn)
            if title=='保存':
                b.setObjectName('primary')
                b.setDefault(True)
            foot.addWidget(b)
            if title=='恢复默认':
                foot.addStretch()
        box.addLayout(foot)
        self.resetting=False
        self.fill(host.settings,autostart())
        self.widgets['theme'].currentIndexChanged.connect(lambda:self.setStyleSheet(theme(self.widgets['theme'].currentData())))
    def sync_controls(self):
        w=self.widgets
        w['enable_petting'].setEnabled(not w['passthrough'].isChecked())
        w['sleep_time'].setEnabled(w['sleep_enabled'].isChecked())
        for key in ('cheek_after','nap_after'):
            w[key].setEnabled(w['frequency'].isChecked())
    def time_field(self,key,title,enabled=None):
        row=QHBoxLayout()
        row.setSpacing(10)
        w=self.widgets[key]=QTimeEdit()
        w.setButtonSymbols(QTimeEdit.ButtonSymbols.NoButtons)
        w.setDisplayFormat('HH:mm')
        row.addWidget(w,1)
        if enabled:
            c=self.widgets[enabled]=QCheckBox('启用')
            row.addWidget(c)
        self.form.addRow(title,row)
    def sheet(self,title):
        page=QWidget()
        self.tabs.addTab(page,title)
        self.form=QFormLayout(page)
        self.form.setContentsMargins(22,19,22,18)
        self.form.setHorizontalSpacing(34)
        self.form.setVerticalSpacing(12)
        self.form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
    def choice(self,key,title):
        w=self.widgets[key]=QComboBox()
        for text,value in OPTIONS[key].items():
            w.addItem(text,value)
        self.form.addRow(title,w)
    def number(self,key,title,lo,hi,unit):
        w=self.widgets[key]=QSpinBox()
        w.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        w.setRange(lo,hi)
        w.setSuffix(unit)
        self.form.addRow(title,w)
    def check(self,key,title):
        w=self.widgets[key]=QCheckBox(title)
        self.form.addRow(w)
    def fill(self,cfg,startup):
        for k,w in self.widgets.items():
            v=cfg[k] if k!='auto' else startup
            if isinstance(w,QCheckBox):
                w.setChecked(bool(v))
            elif isinstance(w,QTimeEdit):
                w.setTime(QTime.fromString(v,'HH:mm'))
            elif isinstance(w,QSpinBox):
                w.setValue(v)
            else:
                w.setCurrentIndex(list(OPTIONS[k].values()).index(v))
        self.sync_controls()
    def reset(self):
        self.fill(DEFAULTS,False)
        self.resetting=True
    def commit(self):
        cfg={}
        for k,w in self.widgets.items():
            if isinstance(w,QCheckBox):
                cfg[k]=w.isChecked()
            elif isinstance(w,QTimeEdit):
                cfg[k]=w.time().toString('HH:mm')
            elif isinstance(w,QSpinBox):
                cfg[k]=w.value()
            else:
                cfg[k]=w.currentData()
        cfg['frequency']=float(cfg['frequency'])
        on=cfg.pop('auto')
        try:
            if on!=autostart():
                set_startup(on)
            self.host.apply(cfg,self.resetting)
        except OSError as exc:
            QMessageBox.warning(self,'无法保存',str(exc))
            return
        self.accept()
