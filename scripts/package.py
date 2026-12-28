"""Finish the onedir package, using only verified media and a fresh build."""
import hashlib,json,os,shutil,sys,subprocess,zipfile
from pathlib import Path
from importlib.metadata import distribution
root=Path(__file__).resolve().parents[1]
dist=root/'dist'
app=dist/'WeiWei-Pet'
archive=dist/'WeiWei-Pet-Windows-Portable.zip'
version=(root/'VERSION').read_text().strip()
def cp(src,dest):
    dest.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(src,dest)
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert (app/'WeiWei-Pet.exe').is_file()
for file,row in json.loads((root/'media-manifest.json').read_text('utf8'))['files'].items():
    src=root/'skins/silk'/file
    assert Path(file).name==file and digest(src)==row['sha256'],file
    cp(src,app/'skins/silk'/file)
for name in ['LICENSE','NOTICE.md','docs/SOURCES.md','docs/使用说明.md']:
    cp(root/name,app/Path(name).name)
for src in (root/'LICENSES').iterdir():
    if src.is_file():cp(src,app/'licenses'/src.name)
for dep in ['PyQt6','PyQt6-Qt6','PyQt6-sip','numpy','Pillow','psutil','opencv-python','pyinstaller']:
    md=distribution(dep)
    found=False
    for item in md.files or []:
        if not item.parts[0].endswith('.dist-info'):
            continue
        # Keep the wheel's subdirectories to avoid collisions between component notices.
        path=Path(*item.parts[1:])
        if path.parts[0]=='licenses' or item.name.upper().startswith(('COPYING','LICENSE','LICENCE','NOTICE')):
            if path.parts[0]=='licenses':path=Path(*path.parts[1:])
            if path.is_absolute() or '..' in path.parts:raise ValueError(path)
            cp(Path(md.locate_file(item)),app/'licenses'/dep/path)
            found=True
    assert found,dep
cp(Path(sys.base_prefix)/'LICENSE.txt',app/'licenses/Python/LICENSE.txt')
for path in ['src','tests','scripts','tools','packaging','LICENSES','docs','silk.py','silk.ico','main.py','LICENSE','VERSION','requirements.txt','media-manifest.json','NOTICE.md']:
    obj=root/path
    for src in ([obj] if obj.is_file() else sorted(obj.rglob('*'))):
        if src.is_file() and '__pycache__' not in src.parts and (src.suffix in ('.py','.nsi','.spec','.ps1','.md','.txt','.ico','.json') or src.name in ['VERSION','LICENSE']):
            cp(src,app/'source'/src.relative_to(root))
files=[]
dirs=[]
for p in sorted(app.rglob('*')):
    rel=p.relative_to(app)
    if p.is_symlink() or rel.parts[0] not in {'source','_internal','skins','licenses','WeiWei-Pet.exe','LICENSE','NOTICE.md','SOURCES.md','使用说明.md'}:
        raise ValueError('Unexpected file '+str(rel))
    if p.is_dir():dirs.append(rel)
    else:files.append(rel)
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
    for rel in files:z.write(app/rel,'WeiWei-Pet/'+rel.as_posix())
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
def nsispath(p):
    if any(c in str(p) for c in '"$\r\n*?'):raise ValueError(p)
    return '"$INSTDIR\\'+str(p)+'"'
# No recursive deletes. Preserve config, user-created files, and unknown paths.
commands=['Delete '+nsispath(p) for p in files]
commands+=['RMDir '+nsispath(p) for p in sorted(dirs,key=lambda p:-len(p.parts))]
(root/'build/uninstall.nsh').write_text('\n'.join(commands)+'\n','utf-8-sig')
(root/'build/product.nsh').write_text(f'!define VER "{version}"\n','utf-8-sig')
iscc=os.environ.get('MAKENSIS') or shutil.which('makensis')
if not iscc:raise RuntimeError('Set MAKENSIS to the path of makensis.exe')
subprocess.run([iscc,'/V2','/INPUTCHARSET','UTF8',str(root/'packaging/setup.nsi')],check=True,cwd=root)
setup=dist/'WeiWei-Pet-Windows-Setup.exe'
(dist/'SHA256SUMS.txt').write_text(''.join(f'{digest(f)}  {f.name}\n' for f in [setup,archive]),encoding='ascii')
print('Release files verified:',len(files))
