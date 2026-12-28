"""Photo-textured controls exclusive to the calibrated 1536 px portrait.

Coordinates are in the source camera's image plane. Positive Y is down.
Movements represent projected joints, never rotations of a whole frame.
"""
import math
from dataclasses import dataclass
import numpy as np
import cv2

cv2.setNumThreads(1)

def ease(t):
    t = min(1.,max(0.,t))
    return t*t*(3-2*t)

def ramp(t,a,b):
    return ease((t-a)/(b-a))

@dataclass
class Pose:
    reach: float=0.
    mouse_x: float=0.
    mouse_y: float=0.
    click: float=0.
    breath: float=0.
    lift: float=0.
    yaw: float=0.
    nod: float=0.
    roll: float=0.
    glance: float=0.
    focus: float=0.
    blink: float=0.
    smile: float=0.
    cheek: float=0.
    trail: float=0.
    charm: float=0.
    wrist: tuple=(0.,0.)
    fingers: tuple=(0.,)*8

class Eye:
    """The upper lid passes over the fixed cornea. Lashes travel with its rim."""
    def __init__(self, side, scale):
        left, top, right, bottom=(640,364,760,465) if not side else (805,364,925,465)
        x0,y0,x1,y1=[round(c*scale) for c in (left,top,right,bottom)]
        self.rect=np.s_[y0:y1,x0:x1]
        y,x=np.mgrid[y0:y1,x0:x1].astype('f')
        x=(x+.5)/scale-.5
        y=(y+.5)/scale-.5
        # Per-eye curves, from tear duct to outer canthus.
        if not side:
            xx=[654,664,674,685,695,705,716,725,731,737,741]
            upper=[410,410,409,403,400.8,400.8,403,408,414,423,425]
            lower=[410,410,415,421,425,426,425,424,423,423,425]
            iris=705
        else:
            xx=[823,827,834,840,851,861,872,883,896,906,916]
            upper=[425,423,413,407,402,400.5,401,404,409,410,410]
            lower=[425,423,423,424,425,426,425,422,417,410,410]
            iris=860
        # A small amount of curvature between measured control points.
        def curve(values):
            return cv2.GaussianBlur(np.interp(x,xx,values).astype('f'),(0,0),max(.4,1.75*scale))
        self.up=curve(upper)
        self.down=curve(lower)
        self.dx=x-iris
        self.x=x
        self.y=y
        self.s=scale
        self.width=np.maximum(0,self.down-self.up)
        self.seal=np.clip(self.width/5,0,1)
        self.lateral=np.clip((np.minimum(x-xx[0],xx[-1]-x))/13,0,1)
    def paint(self,img,out,p):
        if not (p.blink or p.focus or p.glance or p.smile):
            return
        shut=min(1.,p.blink)
        # Closure comprises descent, a much smaller lower lid rise and a soft cheek lift.
        lift=self.lateral*(p.smile*3.2+shut*1.65)
        lo=self.down-lift
        hi=self.up+(lo-self.up)*shut+self.seal*(1-shut)*(3.9*p.focus+1.7*p.smile)
        hi=np.minimum(hi,lo)
        # Preserve lash thickness and slide real eyelid skin down from the fold.
        fall=hi-self.up
        fold=np.clip((self.y-369)/(hi-6-369),0,1)
        v_upper=self.y-fall*fold
        v_upper-=shut*np.clip((hi-self.y)/8,0,1)*fold*5
        v_lower=self.y+lift*np.clip((457-self.y)/(457-lo),0,1)
        inside=(self.y>hi)&(self.y<lo)
        lim=np.clip(np.minimum(self.y-hi,lo-self.y)/3,0,1)
        g=lim*np.clip((35-np.abs(self.dx))/13,0,1)
        u=self.x-p.glance*6.2*g
        v_eye=np.maximum(self.up+.3,self.y-g*4.1*p.focus)
        v=np.where(inside,v_eye,np.where(self.y<=hi,v_upper,v_lower))
        # Pixel coverage at lash boundary. No opacity animation of the eye.
        def sample(vv):
            return cv2.remap(img, (u+.5)*self.s-.5,(vv+.5)*self.s-.5,cv2.INTER_LINEAR)
        patch=sample(v)
        edge=(self.y-hi)*self.s
        band=np.abs(edge)<.55
        if band.any():
            factor=np.clip(edge[band,None]+.5,0,1)
            patch[band]=(sample(np.minimum(v_upper,self.up))[band]*(1-factor)
                         +sample(np.where(inside,v_eye,v_lower))[band]*factor+.5).astype('uint8')
        out[self.rect]=patch

# Projected MCP, PIP, DIP, tip targets in a fixed camera. Order little -> index, index -> little.
DIGITS=(
 ((395,1341),(438,1351),(467,1381),(493,1399)),
 ((433,1318),(486,1330),(521,1367),(553,1397)),
 ((472,1302),(529,1323),(566,1367),(594,1396)),
 ((509,1292),(577,1322),(604,1360),(623,1390)),
 ((1013,1290),(982,1316),(961,1352),(947,1388)),
 ((1059,1306),(1030,1325),(1015,1364),(997,1398)),
 ((1100,1320),(1080,1340),(1066,1370),(1047,1399)),
 ((1141,1338),(1127,1355),(1116,1377),(1103,1397)))
# Interdigital web spaces, nail arcs and occluding fingertips.
CONTOURS=(
 [(359,1280),(640,1264),(645,1365),(634,1376),(637,1391),(633,1399),(618,1401),(612,1396),
 (607,1406),(597,1410),(585,1409),(569,1395),(569,1403),(562,1409),(550,1410),(542,1408),
 (509,1376),(488,1358),(465,1345),(455,1343),(477,1367),(501,1388),(505,1395),
 (504,1404),(497,1410),(486,1410),(477,1407),(450,1388),(431,1377),(412,1382),(369,1380)],
 [(904,1260),(1180,1254),(1172,1381),(1148,1381),(1123,1401),(1110,1408),(1099,1408),
 (1091,1403),(1089,1396),(1099,1378),(1116,1355),(1120,1343),(1104,1358),(1080,1388),
 (1060,1406),(1052,1410),(1035,1408),(1032,1400),(1036,1387),(1059,1358),(1069,1337),
 (1055,1349),(1036,1373),(1014,1406),(1003,1410),(988,1409),(984,1402),(985,1394),
 (1009,1340),(989,1350),(961,1394),(953,1401),(941,1402),(934,1397),(934,1384),
 (916,1382),(911,1375)])
class Hand:
    def __init__(self,img,side,scale):
        self.side=side
        a,b=(350,663) if side==0 else (896,1191)
        l,t,r,d=[round(c*scale) for c in (a,1250,b,1422)]
        self.rect=np.s_[t:d,l:r]
        y,x=np.mgrid[t:d,l:r].astype('f')
        self.x=x
        self.y=y
        self.s=scale
        xx=x/scale
        yy=y/scale
        self.flex=[]
        # Each bone drives a local envelope. Normalised influences avoid fused fingertips.
        for joints in DIGITS[side*4:side*4+4]:
            weights=[]
            for j,(pt,pt2) in enumerate(zip(joints,joints[1:])):
                dx=pt2[0]-pt[0]
                dy=pt2[1]-pt[1]
                q=np.clip(((xx-pt[0])*dx+(yy-pt[1])*dy)/(dx*dx+dy*dy),0,1)
                dist=(xx-pt[0]-q*dx)**2+(yy-pt[1]-q*dy)**2
                weights.append(np.exp(-dist/(2*(17-j*2.)**2))*((.025,.26,.77)[j]+(.235,.51,.23)[j]*q))
            self.flex.append(np.maximum.reduce(weights))
        total=np.maximum(.80,sum(self.flex))
        self.flex=[w/total for w in self.flex]
        self.wrist=np.clip((yy-1250)/60,0,1)*np.clip((1400-yy)/55,0,1)*np.clip(np.minimum(xx-a,b-xx)/55,0,1)
        # Physical key plate visible in the small strip uncovered by a raised finger.
        matte=np.zeros_like(xx,np.uint8)
        cv2.fillPoly(matte,[np.rint(np.array(CONTOURS[side])*scale-(l,t)).astype(np.int32)],255,cv2.LINE_AA)
        self.alpha=cv2.GaussianBlur(matte.astype('f')/255,(0,0),max(.48,scale))[:,:,None]
        self.alpha[yy<1340]=1
        self.alpha=np.maximum(self.alpha,np.clip((1360-yy)/20,0,1)[:,:,None])
        # Extend the key immediately below each nail; shadows are strongest at the web.
        pattern=672+(xx-414)%146
        keys=cv2.remap(img,pattern*scale,y,cv2.INTER_LINEAR)
        self.under=np.clip((yy-1370)*.023+.11,.10,.71)[:,:,None]
        row=cv2.remap(img,x,y+11*scale,cv2.INTER_LINEAR)
        keys=np.where((yy>1400)[:,:,None],row,keys)
        self.keys=keys.copy()
        self.keys[:,:,:3]=(self.keys[:,:,:3]*self.under).astype('uint8')
        self.matte=matte

    def paint(self,img,out,p):
        side=self.side
        amounts=p.fingers[side*4:side*4+4]
        if not any(amounts) and not p.wrist[side]:
            return
        lift=sum(f*w for f,w in zip(amounts,self.flex))
        wrist=self.wrist*p.wrist[side]
        u=self.x+(lift*.21+wrist*.16)*self.s*(1 if side==0 else -1)
        v=self.y+(lift+wrist)*self.s
        digit=cv2.remap(img,u,v,cv2.INTER_LINEAR)
        mask=cv2.remap(self.alpha,u-self.x[0,0],v-self.y[0,0],cv2.INTER_LINEAR,
                       borderMode=cv2.BORDER_REPLICATE)[:,:,None]
        backdrop=img[self.rect]
        hole=np.clip((self.alpha-mask)*2,0,1)
        base=backdrop*(1-hole)+self.keys*hole
        out[self.rect]=(digit*mask+base*(1-mask)+.5).astype('uint8')

class Portrait:
    def __init__(self,pixels,n):
        self.s=n/1536
        self.n=n
        self.img=cv2.resize(pixels,(n,n),interpolation=cv2.INTER_AREA)
        self.eyes=[Eye(i,self.s) for i in (0,1)]
        self.hands=[Hand(self.img,i,self.s) for i in (0,1)]
        self.arm=None
        self.yy,self.xx=np.mgrid[:n,:n].astype('f')
        # A reduced control lattice for deformable tissue and cloth; the eye
        # and finger layers above are evaluated separately at output resolution.
        k=160
        y,x=(np.mgrid[:k,:k].astype('f')+.5)*(1536/k)-.5
        def bell(cx,cy,rx,ry):
            return np.exp(-((x-cx)/rx)**2-((y-cy)/ry)**2)
        def soft(t):
            t=np.clip(t,0,1)
            return t*t*(3.-2.*t)
        head=soft((835-y)/290)
        depth=np.sqrt(np.maximum(0,1-((x-781)/219)**2-((y-423)/282)**2))
        depth+=.19*bell(783,497,58,58)
        torso=soft((1330-y)/420)*soft((y-540)/300)
        shoulders=bell(380,843,211,191)+bell(1185,843,211,191)
        hair=bell(544,791,98,431)+bell(1046,777,101,435)
        bows=bell(510,320,73,133)+bell(1041,318,73,133)
        silk=bell(804,1017,210,227)
        chain=bell(787,824,37,61)
        side=np.sign(x-780)
        mouth=bell(730,573,31,25)+bell(832,573,31,25)
        cheeks=bell(676,510,63,61)+bell(887,510,63,61)
        jaw=bell(780,646,126,80)
        brows=bell(697,371,52,21)+bell(857,371,52,21)
        self.controls={
            "breath":(torso*(x-782)*.004, -torso*(2+.88*silk)-1.6*shoulders-.46*head),
            "lift":(side*.78*shoulders,-shoulders*2.15-.7*torso),
            "yaw":(head*(1.5+6.1*depth),-.8*jaw),
            "nod":(-.48*side*depth,head*(3.1+6.2*depth)+jaw),
            "roll":((675-y)*.028*head,(x-780)*.028*head),
            "smile":(side*(5.8*mouth+2.1*cheeks),-10.2*mouth-4.5*cheeks-.9*jaw-1.3*brows),
            "cheek":(side*(6.1*cheeks-3.1*mouth),-3.5*brows+1.3*mouth),
            "trail":(1.7*hair+2.9*bows,side*.77*bows),
            "charm":(2.4*chain,-.12*chain)}
    def frame(self,p):
        tex=self.img.copy()
        for part in self.eyes+self.hands:
            part.paint(self.img,tex,p)
        if p.reach>.0001:
            if self.arm is None:
                from .reach import Reach
                self.arm=Reach(self.img)
            tex[self.arm.rect]=self.arm.frame(p.reach,p.mouse_x,p.mouse_y,p.click)
        dx,dy=np.zeros((2,160,160),np.float32)
        for name,(a,b) in self.controls.items():
            w=getattr(p,name)*self.s
            if abs(w)>.0001:
                dx+=a*w
                dy+=b*w
        u=self.xx-cv2.resize(dx,(self.n,self.n))
        v=self.yy-cv2.resize(dy,(self.n,self.n))
        return cv2.remap(tex,u,v,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
