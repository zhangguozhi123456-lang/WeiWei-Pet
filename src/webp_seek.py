"""Random access for the full-canvas WebP clips exported by the typing editor.

Pillow's usual animation reader must replay all delta frames on a seek. Our
editor emits complete, independently decodable frames, even for transitions.
All ordinary, delta-coded skin animations still use the regular PIL reader.
"""
from dataclasses import dataclass
from hashlib import sha256
import cv2
import numpy as np
from io import BytesIO
from pathlib import Path
from PIL import Image


def number(data):
    return int.from_bytes(data, 'little')


def le(n, size=4):
    return n.to_bytes(size, 'little')


def chunk(tag, data):
    return tag + le(len(data)) + data + (b'\0' if len(data) % 2 else b'')


def image_header(size, animated=False):
    flags = 0x12 if animated else 0x10
    return chunk(b'VP8X', le(flags) + 2 * le(size - 1, 3))


class IndependentWebP:
    """Validate layout once. Open only the requested frame on each cache miss."""
    def __init__(self, path: Path, size: int, expected: int, digest: str):
        if not 128 <= size <= 2048 or not 1 <= expected <= 3600:
            raise ValueError('无效的独立帧尺寸或数量')
        self.path = path
        self.prefix = b'WEBP' + image_header(size)
        self.size = size
        self.index = []
        dims = le(size-1, 3) * 2
        with path.open('rb') as f:
            total = path.stat().st_size
            if total > 512*1024**2 or f.read(8) != b'RIFF' + le(total-8):
                raise ValueError('动画长度不正确')
            intro = b'WEBP' + image_header(size, True) + chunk(b'ANIM', bytes(6))
            if f.read(len(intro)) != intro:
                raise ValueError('需要独立帧 WebP')
            for _ in range(expected):
                hdr = f.read(24)
                if (len(hdr) != 24 or hdr[:4] != b'ANMF' or hdr[8:20] != bytes(6)+dims
                        or hdr[23] != 2 or not 0 < number(hdr[20:23]) < 60000):
                    raise ValueError('索引遇到不完整帧')
                length = number(hdr[4:8])-16
                if not 16 <= length <= size*size*6 or length % 2:
                    raise ValueError('帧长度不正确')
                self.index.append((f.tell(), length))
                f.seek(length, 1)
            if f.tell() != total:
                raise ValueError('帧索引与文件长度不符')
            f.seek(0)
            h=sha256()
            for block in iter(lambda:f.read(1024**2),b''):
                h.update(block)
            if h.hexdigest() != digest:
                raise ValueError('动作文件与校验值不符')

    def _blob(self, index):
        if not 0 <= index < len(self.index):
            raise IndexError('帧号越界')
        offset, length = self.index[index]
        with self.path.open('rb') as f:
            f.seek(offset)
            payload = f.read(length)
        blob = b'RIFF' + le(len(self.prefix)+length) + self.prefix + payload
        return blob

    def read_rgba(self,index):
        raw=cv2.imdecode(np.frombuffer(self._blob(index),np.uint8),cv2.IMREAD_UNCHANGED)
        if raw is None or raw.shape!=(self.size,self.size,4):
            return np.asarray(self.read(index))
        return cv2.cvtColor(raw,cv2.COLOR_BGRA2RGBA)

    def read(self,index):
        with Image.open(BytesIO(self._blob(index)), formats=['WEBP']) as img:
            if img.size != (self.size, self.size) or img.mode != 'RGBA':
                raise ValueError('独立帧缺少正确的透明通道')
            return img.convert('RGBA')


@dataclass(frozen=True)
class Cut:
    start: int     # first frame within the short transition track
    count: int
    target: int    # resume ordinary forward playback here


class MotionCuts:
    """Validated local transitions. No arbitrary file locations from skin metadata."""
    def __init__(self, path, info):
        cfg = info['transitions']
        size = info['size']
        count = info['frames']
        self.main = IndependentWebP(path, size, count, info['sha256'])
        self.links = IndependentWebP(path.with_suffix('.links.webp'), size,
                                     cfg['frames'], cfg['sha256'])
        self.presses = frozenset(cfg.get('presses', ()))
        if any(type(i) is not int or not info['loop_start']<=i<info['loop_end'] for i in self.presses):
            raise ValueError('点击帧范围无效')
        self.entry = {}
        self.repeat = {}
        self.release = {}
        self.resume = {}
        self.press = {}
        self.idle_sha256 = cfg['idle_sha256']
        self.idle_count = cfg['idle_count']
        self.idle_index = cfg.get('idle_seek_sha256')
        self.size = size
        if not 1<=info['loop_start']<info['loop_end']<count or not 2<=self.idle_count<=3600:
            raise ValueError('播放范围无效')
        for kind, items in (('entry',self.entry), ('repeat',self.repeat),
                            ('release',self.release), ('resume',self.resume), ('press',self.press)):
            rows=cfg.get(kind,[]) if kind=='press' else cfg[kind]
            for source, start, span, target in rows:
                limit = cfg['idle_count'] if kind == 'entry' else count
                if (any(type(v) is not int for v in (source,start,span,target))
                        or not 0 <= source < limit or source in items or not 1 <= span <= 9
                        or not 0 <= start <= cfg['frames']-span or not 0 <= target < count):
                    raise ValueError('过渡帧范围无效')
                if kind=='press' and not source<target<=max(self.presses,default=-1):
                    raise ValueError('点击衔接不能回退或错过按下动作')
                items[source] = Cut(start, span, target)
        if not self.entry or not self.release or not self.resume:
            raise ValueError('缺少动作衔接帧')
        if info['loop_end']-1 not in self.repeat:
            raise ValueError('缺少主循环连接')
