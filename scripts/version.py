import re
from pathlib import Path
v=Path('VERSION').read_text().strip()
assert re.fullmatch(r'\d+\.\d+\.\d+',v)
parts=tuple(map(int,v.split('.')))+(0,)
texts={'FileDescription':'薇薇姐桌面宠物','FileVersion':v,'ProductName':'WeiWei Desktop Pet','ProductVersion':v,
        'OriginalFilename':'WeiWei-Pet.exe','InternalName':'WeiWei-Pet'}
data=','.join(f'StringStruct({k!r},{val!r})' for k,val in texts.items())
target=Path('build')
target.mkdir(exist_ok=True)
(target/'version.txt').write_text(f"VSVersionInfo(ffi=FixedFileInfo(filevers={parts},prodvers={parts},mask=63,flags=0,OS=262148,fileType=1,subtype=0,date=(0,0)),kids=[StringFileInfo([StringTable('080404B0',[{data}])]),VarFileInfo([VarStruct('Translation',[2052,1200])])])",encoding='utf8')
