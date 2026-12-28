"""Random access to *unmodified* transparent idle WebP, including cropped frames.

For NO_BLEND frames the WebP payload supplies all pixels inside its rectangle.
The compiler saves only the four missing margins from a reference decode. This
handles disposal and the static keyboard without decoding a long prefix.
"""
from hashlib import sha256
from pathlib import Path
import zlib
import numpy as np
import cv2
from .webp_seek import chunk, number, le, image_header

MAGIC = b'SILKEDGE\x01'


def digest_file(path):
    h=sha256()
    with path.open('rb') as source:
        for buf in iter(lambda:source.read(1024**2),b''):
            h.update(buf)
    return h.hexdigest()


def rectangles(path: Path, n: int, count: int):
    if not 128<=n<=2048 or not 1<=count<=3600:
        raise ValueError('待机尺寸或帧数无效')
    size=path.stat().st_size
    if not 44<=size<=512*1024**2:
        raise ValueError('待机文件长度无效')
    with path.open('rb') as f:
        intro=b'RIFF'+le(size-8)+b'WEBP'+image_header(n,True)+chunk(b'ANIM',bytes(6))
        if f.read(len(intro))!=intro:
            raise ValueError('不支持的待机动画头')
        for _ in range(count):
            data=f.read(24)
            if len(data)!=24 or data[:4]!=b'ANMF' or data[-1] not in (2,3):
                raise ValueError('只为独立覆盖的帧建立快速索引')
            x,y,w,h=[number(data[i:i+3]) for i in range(8,20,3)]
            x,y,w,h=x*2,y*2,w+1,h+1
            length=number(data[4:8])-16
            if (x+w>n or y+h>n or length%2 or not 16<=length<=n*n*6
                    or f.tell()+length>size):
                raise ValueError('待机帧边界无效')
            yield x,y,w,h,f.tell(),length
            f.seek(length,1)
        if f.tell()!=size:
            raise ValueError('待机帧数不符')


def margins(img, x, y, w, h):
    return img[:y],img[y+h:],img[y:y+h,:x],img[y:y+h,x+w:]


class IdleIndex:
    def __init__(self,path,n,count,source_hash,edge_hash):
        self.path=path
        self.n=n
        self.edges=path.with_suffix('.seek')
        if (self.edges.stat().st_size>96*1024**2 or digest_file(self.edges)!=edge_hash
                or digest_file(path)!=source_hash):
            raise ValueError('待机索引与原片未配对')
        self.offsets=[]
        with self.edges.open('rb') as f:
            intro=MAGIC+bytes.fromhex(source_hash)+le(n)+le(count)
            if f.read(len(intro))!=intro:
                raise ValueError('待机边缘索引头无效')
            for rect in rectangles(path,n,count):
                block=f.read(4)
                length=number(block)
                if len(block)!=4 or not 8<=length<=n*n*5:
                    raise ValueError('待机边缘长度异常')
                self.offsets.append((*rect,f.tell(),length))
                f.seek(length,1)
            if f.tell()!=self.edges.stat().st_size:
                raise ValueError('缺失边缘数据')

    def read_rgba(self,i):
        if not 0<=i<len(self.offsets):
            raise IndexError('待机帧号越界')
        x,y,w,h,offset,length,pos,size=self.offsets[i]
        with self.path.open('rb') as f:
            f.seek(offset)
            payload=f.read(length)
        header=b'WEBP'+chunk(b'VP8X',le(16)+le(w-1,3)+le(h-1,3))
        data=b'RIFF'+le(len(header)+length)+header+payload
        tile=cv2.imdecode(np.frombuffer(data,np.uint8),cv2.IMREAD_UNCHANGED)
        if tile is None or tile.shape!=(h,w,4):
            raise ValueError('解码待机局部帧失败')
        canvas=np.empty((self.n,self.n,4),np.uint8)
        cv2.cvtColor(tile,cv2.COLOR_BGRA2RGBA,dst=canvas[y:y+h,x:x+w])
        with self.edges.open('rb') as f:
            f.seek(pos)
            dec=zlib.decompressobj()
            expected=(self.n*self.n-w*h)*4
            raw=dec.decompress(f.read(size),expected+1)
            if len(raw)!=expected or not dec.eof or dec.unused_data:
                raise ValueError('边缘数据与原片尺寸不符')
        start=0
        for piece in margins(canvas,x,y,w,h):
            if piece.size:
                piece[:]=np.frombuffer(raw,np.uint8,piece.size,start).reshape(piece.shape)
                start+=piece.size
        return canvas
