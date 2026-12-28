"""Optional accelerated frame reads and reviewed forward-only connections.

The original animations remain the only dependency of a basic skin. Ignore the
extra data if a user replaces a clip or if a file is absent or damaged.
"""
from dataclasses import dataclass
import json
import zlib
import numpy as np

from .idle_seek import IdleIndex,digest_file
from .webp_seek import IndependentWebP

BASE=2048
MOUSE='mouse'
TYPE='typing_normal'
ACTIONS=('idle_normal',TYPE,MOUSE,'slam','pet','heart','cheek','sleep','wave')
BAD_DATA=(OSError,KeyError,TypeError,AttributeError,ValueError,IndexError,OverflowError,zlib.error)


class ArmTiles:
    """Exact RGBA crops. Avoid decoding an entire second 1080p exposure per sweep."""
    def __init__(self,path,info):
        if path.stat().st_size>32*1024**2 or digest_file(path)!=info['sha256']:
            raise ValueError('鼠标辅助图像与记录不符')
        self.blocks={}
        with path.open('rb') as f:
            for i,n in info['spans']:
                if (type(i)!=int or type(n)!=int or i in self.blocks or
                        not 0<=i<512 or not 1<=n<=640000 or len(self.blocks)>=64):
                    raise ValueError('手部画面范围错误')
                blob=f.read(n)
                if len(blob)!=n:raise ValueError('手部画面缺失')
                self.blocks[i]=blob
            if f.read(1):raise ValueError('手部画面索引错误')

    def get(self,i):
        blob=self.blocks.get(i)
        if blob is None:return None
        d=zlib.decompressobj()
        total=412*352*4
        try:
            data=d.decompress(blob,total+1)
        except zlib.error:
            return None
        if len(data)!=total or not d.eof or d.unused_data:return None
        return np.frombuffer(data,np.uint8).reshape(412,352,4)


def attach(pack):
    path=pack.folder/'flow.json'
    pack.flow=None
    pack.flow_errors=[]
    if not path.is_file():return
    try:
        if path.stat().st_size>256*1024:raise ValueError('过渡表长度错误')
        info=json.loads(path.read_text('utf8'))
        if info['version']!=1 or set(info['clips'])!=set(ACTIONS):
            raise ValueError('未知的过渡版本')
        for n in ACTIONS:
            clip=pack.clips[n]
            if clip.sha256!=info['clips'][n] or clip.count>=BASE:
                raise ValueError('动作与过渡版本不匹配')
            if n in ('idle_normal',TYPE,MOUSE):
                if n!=ACTIONS[0] and clip.cuts is None:raise ValueError('缺少键鼠衔接')
                continue
            # All other clips are also verified below when opening the seek tables.
            if digest_file(clip.path)!=clip.sha256:raise ValueError('动作文件不匹配')
        mouse=pack.clips[MOUSE].cuts
        if not getattr(mouse,'tap',None) or info['arm']['links']!=digest_file(mouse.links.path):
            raise ValueError('鼠标握姿与衔接片段不符')
    except BAD_DATA as exc:
        pack.flow_errors.append(str(exc))
        return
    for n in ACTIONS[3:]:
        clip=pack.clips[n]
        try:
            clip.reader=IdleIndex(clip.path,1080,clip.count,clip.sha256,info['index'][n])
        except BAD_DATA as exc:
            pack.flow_errors.append(str(exc))
    try:
        mouse.tap.tiles=ArmTiles(pack.folder/'mouse.arm',info['arm'])
    except BAD_DATA as exc:
        pack.flow_errors.append(str(exc))

    if info.get('links'):
        try:
            pack.flow=Routes(pack,info['links'])
        except BAD_DATA as exc:
            pack.flow_errors.append(str(exc))


@dataclass(frozen=True)
class Join:
    destination:str
    target:int
    start:int
    count:int


class Routes:
    """A route always leaves a named exposure and rejoins a named exposure."""
    def __init__(self,pack,meta):
        count=meta['frames']
        if type(count)!=int or not 0<count<=1024:raise ValueError('过渡片段大小无效')
        self.reader=IndependentWebP(pack.folder/'flow.webp',1080,count,meta['sha256'])
        self.joins={}
        self.owners=[]
        for origin,i,dest,j,start,length in meta['cuts']:
            key=(origin,i,dest)
            if (origin not in (TYPE,MOUSE) or dest not in (TYPE,MOUSE,'slam')
                    or any(type(v)!=int for v in (i,j,start,length)) or key in self.joins
                    or not 0<=i<pack.clips[origin].count or not 0<=j<pack.clips[dest].count
                    or start!=len(self.owners) or not 1<=length<=9 or start+length>count):
                raise ValueError('过渡起点、终点或帧号无效')
            self.owners.extend([origin]*length)
            self.joins[key]=Join(dest,j,start,length)
        if len(self.owners)!=count:raise ValueError('部分过渡片段缺失')

    def read(self,origin,index):
        k=index-BASE
        if not 0<=k<len(self.owners) or self.owners[k]!=origin:
            raise IndexError('过渡帧越界')
        return self.reader.read_rgba(k)
