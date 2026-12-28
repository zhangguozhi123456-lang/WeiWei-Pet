"""Exercise the real Windows settings panels against a temporary local profile."""
import sys
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PyQt6.QtWidgets import QApplication,QLabel,QCheckBox
from PyQt6.QtCore import QTime,Qt
from PyQt6.QtTest import QTest
from src import preferences as prefs
from src.silk_pet import SilkPet

def check():
    app=QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    out=Path('qa/settings-cleanup-C')
    out.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=out) as d, patch.object(prefs,'autostart',return_value=False), patch.object(prefs,'set_startup') as startup:
        path=Path(d)/'silk.local.json'
        path.write_text(json.dumps(dict(style='活泼',motion=True,reach=True,frequency=1.65,
            size=382,theme='浅色',quality='高画质',off_work_time='18:45',enter_mode='趣味',
            chance=35,greet=False,sleep_enabled=False)),encoding='utf8')
        pet=SilkPet(Path(d),True)
        pet.tray.hide()
        pet.setWindowFlag(Qt.WindowType.WindowTransparentForInput,True)
        try:
            pet.show()
            pet.configure()
            QTest.qWait(320)
            panel=pet.panel
            w=panel.widgets
            assert not set(w).intersection(prefs.RETIRED),set(w)
            assert set(w)=={'size','quality','theme','always_on_top','passthrough','muted','auto',
                            'speed','enter_mode','chance','greet','enable_petting','off_work_time',
                            'sleep_time','sleep_enabled','frequency','cheek_after','nap_after'}
            assert w['frequency'].isChecked() and not w['sleep_time'].isEnabled()
            assert w['cheek_after'].isEnabled() and w['nap_after'].isEnabled()
            assert w['off_work_time'].time()==QTime(18,45)
            w['sleep_enabled'].setChecked(True)
            assert w['sleep_time'].isEnabled()
            pics=[]
            for i,name in enumerate(['appearance','actions','schedule']):
                panel.tabs.setCurrentIndex(i)
                QTest.qWait(110)
                assert panel.isVisible() and panel.tabs.currentWidget().isVisible()
                for text in panel.tabs.currentWidget().findChildren(QLabel):
                    if text.isVisible():
                        assert text.sizeHint().width()<=text.width()+2,(text.text(),text.sizeHint().width(),text.width())
                pathpic=out/(name+'.png')
                assert panel.grab().save(str(pathpic))
                pics.append(pathpic.name)
            w['frequency'].setChecked(False)
            assert not w['nap_after'].isEnabled() and not w['cheek_after'].isEnabled()
            assert w['sleep_time'].isEnabled()
            w['passthrough'].setChecked(True)
            assert not w['enable_petting'].isEnabled()
            w['passthrough'].setChecked(False)
            assert w['enable_petting'].isEnabled()
            w['off_work_time'].setTime(QTime(17,20))
            w['chance'].setValue(77)
            w['speed'].setCurrentIndex(1)
            panel.commit()
            QTest.qWait(100)
            assert pet.timer_card.time_edit.time()==QTime(17,20)
            assert pet.settings['speed']==.75
            assert not pet.settings['frequency']
            pet.configure()
            QTest.qWait(120)
            assert not pet.panel.widgets['nap_after'].isEnabled()
            pet.panel.reset()
            assert pet.panel.widgets['nap_after'].isEnabled()
            pet.panel.reject()
            assert not pet.settings['frequency']
            pet.configure()
            QTest.qWait(120)
            pet.panel.widgets['theme'].setCurrentIndex(2)
            pet.panel.tabs.setCurrentIndex(2)
            QTest.qWait(130)
            assert pet.panel.grab().save(str(out/'schedule-disabled.png'))
            pet.panel.reject()
            assert pet.settings['theme']=='浅色'
            assert pet.count and not pet.pack.failures and len(pet.pack.clips)==9
            assert pet.pack.clips['mouse'].cuts.tap.rest is not None
        finally:
            pet.panel.close()
            pet.shutdown()
            pet.hide()
        raw=json.loads(path.read_text('utf8'))
        assert not prefs.RETIRED.intersection(raw)
        cfg=prefs.load(path)
        assert cfg['chance']==77 and cfg['frequency']==0 and cfg['nap_after']==600
        assert cfg['off_work_time']=='17:20' and cfg['sleep_enabled'] and cfg['quality']=='高画质'
        assert cfg['speed']==.75 and cfg['enter_mode']=='趣味'
        startup.assert_not_called()
        result=dict(controls=sorted(w),tabs=pics,platform=app.platformName(),frames=pet.count,
                    migration=True,save=True,cancel=True,reset=True,work_timer_sync=True,passed=True)
        (out/'checked.json').write_text(json.dumps(result,indent=2),'utf8')
        print('settings OK',app.platformName(),len(w),pet.count)

if __name__=='__main__':
    check()
