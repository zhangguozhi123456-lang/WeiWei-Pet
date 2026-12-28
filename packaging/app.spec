# -*- coding: utf-8 -*-
from pathlib import Path
root=Path(SPECPATH).parent
version=(root/'VERSION').read_text().strip()
assert 'APP_VERSION = "'+version+'"' in (root/'main.py').read_text('utf8')
a=Analysis([str(root/'silk.py')],pathex=[str(root)],binaries=[],datas=[(str(root/'silk.ico'),'.')],
    hiddenimports=['PIL.WebPImagePlugin','PIL.PngImagePlugin','src.reach'],
    excludes=['tkinter','unittest','pytest','scipy','matplotlib','torch','pandas',
       'imageio_ffmpeg','PyQt6.QtWebEngineCore','PyQt6.QtQml','PyQt6.QtQuick',
       'PyQt6.QtMultimedia','PyQt6.QtDesigner','PyQt6.QtTest','IPython','setuptools'],
    hookspath=[],runtime_hooks=[],noarchive=False)
a.binaries=[x for x in a.binaries if 'opencv_videoio_ffmpeg' not in x[0].lower()]
pyz=PYZ(a.pure)
exe=EXE(pyz,a.scripts,[],exclude_binaries=True,name='WeiWei-Pet',console=False,debug=False,
         icon=str(root/'silk.ico'),upx=False,strip=False,version=str(root/'build/version.txt'))
folder=COLLECT(exe,a.binaries,a.datas,strip=False,upx=False,name='WeiWei-Pet')
