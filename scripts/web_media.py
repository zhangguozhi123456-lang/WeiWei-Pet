"""Build transparent sprite strips & readme illustrations using the unmodified renderer."""
from pathlib import Path
from PIL import Image
from src.library import discover,Frames
from src.mouse_playback import GripPlayer,TapTrack
from concurrent.futures import ThreadPoolExecutor
import cv2,numpy as np,json,sys
base=Path(__file__).resolve().parents[1]
out=base/'site'/'media'
out.mkdir(exist_ok=True,parents=True)
doc=base/'docs'/'images'
doc.mkdir(exist_ok=True,parents=True)
pack=discover()['silk']
assert len(pack.clips)==9 and not pack.flow_errors
N=520
T='typing_normal'
M='mouse'
def draw(n,ids):
    f=Frames(pack,limit=20)
    raw=[]
    for i in ids:
        a=f.get(N,n,i)
        raw.append(Image.fromarray(cv2.cvtColor(a,cv2.COLOR_mRGBA2RGBA)))
    f.close()
    return raw
def gif(name,frames,step=1,w=304):
    pics=[]
    for x in frames[::step]:
        a=x.resize((w,w),Image.Resampling.LANCZOS)
        c=Image.new('RGB',a.size,(252,245,242))
        c.paste(a,mask=a.getchannel('A'))
        pics.append(c.quantize(176,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE))
    pics[0].save(doc/(name+'.gif'),save_all=True,append_images=pics[1:],duration=[(round((i+1)*100*step/24)-round(i*100*step/24))*10 for i in range(len(pics))],loop=0,disposal=1,optimize=False)
def grip_media(track,pics):
    # The wrist, wheel and mouse always come from the same lossless exposure.
    frames=draw(M,[TapTrack.encode(26,26,i) for i in range(1+len(track.frames))])
    atlas=Image.new('RGBA',(148,130*len(frames)))
    for i,im in enumerate(frames):
        patch=im.crop((0,390,148,520))
        atlas.paste(patch,(0,130*i))
    atlas.save(out/'mouse-grip.webp',lossless=True,method=4)
    poses={start+j:pose for start,stroke in zip((31,40,46),track.strokes)
           for j,pose in enumerate(stroke)}
    hand=draw(M,[TapTrack.encode(i,26,poses.get(i,0)) for i in range(26,57)])
    gif('click',pics[:26]+hand+pics[100:129],1,284)
def segment(name):
    c=pack.clips[name]
    tag=name.split('_')[0]
    ids=list(range(c.count))
    extra={}
    if name==M:
        ids=list(range(26))+[TapTrack.encode(i,26,0)for i in range(26,100)]+list(range(100,129))
        assert tuple(map(len,c.cuts.tap.strokes))==(5,3,5)
        extra.update(sweep=len(ids),strokes=c.cuts.tap.strokes,
                     minFrame=round(GripPlayer.MIN_FRAME*1000),minGap=round(GripPlayer.MIN_GAP*1000))
        ids.extend(TapTrack.encode(26,arm,0)for arm in GripPlayer.movement)
    if name==T:
        offsets={}
        for k,cut in c.cuts.release.items():
            offsets[k]=[len(ids),cut.count,cut.target]
            ids.extend(c.count+cut.start+i for i in range(cut.count))
        extra['release']=offsets
        cut=c.cuts.repeat[92]
        extra['repeat']=[len(ids),cut.count,cut.target]
        ids.extend(c.count+cut.start+i for i in range(cut.count))
    pics=draw(name,ids)
    for i in range(0,len(ids),12):
        a=Image.new('RGBA',(N*4,N*((min(len(ids)-i,12)+3)//4)))
        for k,im in enumerate(pics[i:i+12]):a.paste(im,(k%4*N,k//4*N))
        a.save(out/f'{tag}-{i//12}.webp',quality=78,method=4)
    if tag=='idle':pics[0].save(out/'first.webp',quality=92)
    if tag=='wave':gif('hello',pics,2,350)
    if tag=='typing':gif('typing',pics,2,284)
    if tag==M:
        grip_media(c.cuts.tap,pics)
    if tag in ('heart','cheek','sleep','wave','pet'):
        pics[{'heart':62,'cheek':66,'sleep':68,'wave':54,'pet':55}[tag]].save(out/(tag+'.webp'),quality=87)
    print(tag,len(ids),flush=True)
    return tag,dict(n=c.count,total=len(ids),**extra)
if __name__=='__main__':
    cv2.setNumThreads(2)
    if sys.argv[1:]==['--mouse-only']:
        manifest=json.loads((out/'clips.js').read_text('utf8').split('=',1)[1].strip().rstrip(';'))
        manifest[M]=segment(M)[1]
    else:
        with ThreadPoolExecutor(3) as pool:
            manifest=dict(pool.map(segment,['idle_normal',T,M,'wave','pet','heart','cheek','sleep','slam']))
    (out/'clips.js').write_text('window.WEIWEI='+json.dumps(manifest,separators=(',',':'))+';','utf8')
