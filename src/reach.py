"""Calibrated right-arm study. Hand and sleeve use independent joint rings."""
import cv2
import numpy as np

def composite(base,fg):
    return np.minimum(255,fg+(base.astype('uint16')*(255-fg[:,:,3:4])+127)//255).astype('uint8')

def matte(texture,mask):
    return ((texture.astype('uint16')*mask[:,:,None]+127)//255).astype('uint8')

# Control rings go from the inside seam (thumb) to the outside (little finger).
ARM=np.array([
[(471,961),(401,952),(323,943),(235,943),(161,943)],
[(466,1098),(389,1064),(300,1050),(199,1045),(129,1030)],
[(389,1210),(314,1164),(232,1131),(144,1124),(80,1110)],
[(343,1244),(269,1210),(177,1208),(113,1213),(46,1217)],
[(359,1259),(301,1258),(204,1255),(113,1280),(46,1307)],
[(433,1261),(325,1279),(273,1305),(203,1357),(92,1437)],
[(495,1281),(388,1286),(333,1345),(307,1405),(267,1460)],
[(557,1343),(454,1348),(406,1384),(379,1428),(351,1460)]],np.float32)
BEND=np.array([
ARM[0],[(466,1098),(389,1064),(300,1050),(199,1045),(129,1030)],
[(387,1185),(318,1150),(222,1128),(144,1116),(69,1098)],
[(342,1200),(262,1177),(179,1178),(111,1182),(36,1186)],
[(328,1214),(259,1209),(190,1212),(108,1227),(31,1259)],
[(352,1244),(277,1244),(204,1244),(129,1255),(36,1321)],
[(346,1292),(260,1273),(186,1282),(113,1312),(52,1361)],
[(341,1343),(266,1348),(201,1358),(137,1370),(100,1404)]],np.float32)
PALM=np.array([
[(484,1236),(409,1237),(351,1262),(301,1313),(290,1385)],
[(491,1254),(416,1277),(360,1296),(323,1343),(311,1394)],
[(535,1255),(462,1280),(403,1307),(371,1346),(355,1407)],
[(586,1278),(514,1293),(466,1321),(424,1352),(401,1411)],
[(629,1310),(564,1329),(514,1351),(457,1372),(434,1426)],
[(656,1359),(604,1376),(555,1392),(494,1398),(467,1439)],
[(674,1402),(628,1404),(579,1427),(521,1440),(484,1474)],
[(697,1440),(643,1450),(607,1468),(567,1475),(504,1518)]],np.float32)
GRIP=np.array([
[(332,1204),(250,1220),(195,1230),(135,1251),(94,1287)],
[(318,1225),(266,1232),(196,1231),(145,1246),(101,1299)],
[(335,1281),(271,1278),(216,1290),(158,1310),(94,1336)],
[(350,1332),(265,1332),(208,1349),(151,1356),(89,1370)],
[(355,1377),(254,1374),(194,1389),(147,1396),(74,1404)],
[(334,1410),(252,1400),(192,1421),(143,1424),(80,1438)],
[(332,1451),(281,1431),(207,1457),(138,1466),(84,1479)],
[(349,1506),(271,1492),(200,1506),(134,1510),(80,1512)]],np.float32)

def field(a,b,scale,shape):
    # Radial skinning weights in projected space. Fit a regularized elastic sheet
    # through the joint rings. Recompute for the current flexion and reach.
    h,w=shape
    a,b=a.reshape(-1,2)/256,b.reshape(-1,2)/256
    def kernel(r2):
        return r2*np.log(r2+1e-6)
    k=kernel(np.sum((b[:,None]-b[None,:])**2,axis=2))
    k+=np.eye(len(b),dtype='float32')*.022
    j=np.column_stack([np.ones(len(b),dtype='float32'),b])
    m=np.block([[k,j],[j.T,np.zeros((3,3),dtype='float32')]])
    sol=np.linalg.solve(m,np.vstack([a,np.zeros((3,2),dtype='float32')]))
    y,x=np.mgrid[:36,:42].astype('float32')
    x=((x+.5)*(w/42)-.5)/(256*scale)
    y=((y+.5)*(h/36)-.5)/(256*scale)
    pts=np.stack([x,y],2).reshape(-1,2)
    dist=(x.reshape(-1,1)-b[:,0])**2+(y.reshape(-1,1)-b[:,1])**2
    uv=kernel(dist)@sol[:-3]+pts@sol[-2:]+sol[-3]
    return cv2.resize(uv.reshape(36,42,2)*(256*scale),(w,h),interpolation=cv2.INTER_CUBIC)

class Reach:
    def __init__(self,img):
        self.s=s=img.shape[0]/1536
        h,w=round(603*s),round(705*s)
        self.rect=np.s_[round(921*s):round(921*s)+h,:w]
        self.raw=raw=img[self.rect].copy()
        self.shape=h,w
        self.off=np.array((0,921),np.float32)
        y,x=np.mgrid[:h,:w].astype('float32')/s
        y+=921
        self.x,self.y=x,y
        def poly(points,k=.85):
            m=np.zeros((h,w),'uint8')
            cv2.fillPoly(m,[np.rint((np.array(points)-self.off)*s).astype('int32')],255,cv2.LINE_AA)
            return cv2.GaussianBlur(m,(0,0),max(.45,s*k))
        mouse=poly([(141,1424),(142,1406),(151,1390),(166,1375),(187,1364),(209,1359),(227,1357),(254,1360),
            (277,1367),(301,1379),(312,1392),(324,1416),(332,1446),(332,1508),(102,1517),(103,1407)])
        self.mouse=matte(raw,mouse)
        hand=poly([(327,1353),(332,1334),(346,1316),(368,1301),(394,1291),(422,1294),(447,1288),
                  (482,1277),(497,1276),(516,1269),(526,1271),(587,1305),(599,1317),(617,1346),
                  (630,1358),(636,1388),(634,1399),(617,1401),(611,1398),(603,1407),(589,1410),
                  (570,1399),(563,1407),(552,1410),(543,1408),(500,1362),(483,1355),(462,1349),
                  (497,1383),(505,1393),(504,1403),(495,1410),(486,1410),(450,1389),(432,1379),
                  (400,1384),(375,1386),(351,1395),(334,1382)])
        self.hand=matte(raw,hand)
        # Sleeve continues behind the mouse, palm and keys.
        sleeve=poly([(0,927),(457,938),(439,1117),(361,1249),(406,1267),(445,1280),(455,1290),
                     (409,1374),(373,1421),(285,1408),(134,1391),(0,1385)])
        arm=raw.copy()
        under=(x<329)&(y>1348)&(x>137)
        arm[under]=cv2.remap(raw,x*s,(1348-921-(y-1348)*.36)*s,cv2.INTER_LINEAR)[under]
        arm[under,:3]=(arm[under,:3].astype('float32')*np.clip(1.-(y[under]-1348)/210,.61,1)[:,None]).astype('uint8')
        inner=(x>334)&(y>1288)&(y<1404)&(x<454)
        # The inside of the cuff is hidden by the palm at rest. Extend the
        # wrist texture under it so that wrist rotation cannot open a slit.
        curve=1287+.0037*(x-417)**2
        skin=cv2.remap(raw,np.maximum(372,x)*s,np.maximum(y-921,1304-921+(414-x)*.09)*s,cv2.INTER_LINEAR)
        mix=np.clip((y-curve+3)/8,0,1)[:,:,None]
        tone=(.78+.20*np.clip((y-curve)/24,0,1))[:,:,None]
        wrist=arm*(1-mix)+skin*mix
        wrist[:,:,:3]*=tone
        wrist[:,:,3]=255
        arm[inner]=wrist[inner].astype('uint8')
        sleeve[(x>330)&(y>1380)]=np.minimum(sleeve[(x>330)&(y>1380)], np.clip((1412-y[(x>330)&(y>1380)])*27,0,255))
        sleeve=cv2.GaussianBlur(sleeve,(0,0),max(.5,s*2.3))
        self.arm=matte(arm,sleeve)
        # Extend the white keys under the original hand. Texture comes from the
        # next group of keys on the same row. Keep the front and case fixed.
        self.clean=raw.copy()
        wrist=(x<641)&(y>1268)&(y<1414)
        self.clean[(x<441)&(y<1424)]=0
        vx=x+np.clip((y-1260)/122,0,1)*6
        vy=np.where(y<1280,1267-(y-1267)*.56,1260-(y-1280)*.86)
        underlay=cv2.remap(raw,vx*s,(vy-921)*s,cv2.INTER_LINEAR)
        for c in range(3):
            underlay[:,:,c]=(underlay[:,:,c].astype('f')*np.clip(1-(y-1260)*.001,.80,1.0)).clip(0,255).astype('uint8')
        region=wrist&(x>=441)&(y<1378)
        self.clean[region]=underlay[region]
        tiles=cv2.remap(img,(656+(x-391)%199)*s,y*s,cv2.INTER_LINEAR)
        zone=(x>389-(y-1376)*.34)&(y>=1375)&(y<1414)&(x<643)
        self.clean[zone]=tiles[zone]
        edge=(x>365)&(x<=394)&(y>1375)&(y<1426)
        self.clean[edge]=0
        self.clean[edge&(x>384-(y-1375)*.29)]=[220,206,198,255]
        self.clean[edge&(x>391-(y-1375)*.27)]=[165,145,135,255]
        self.clean[edge&(x>393-(y-1375)*.27)]=tiles[edge&(x>393-(y-1375)*.27)]
        self.clean[(x>367)&(x<=384)&(y>=1425)&(y<1438)&(x>384-(y-1375)*.29)]=[220,206,198,255]
        hole=(x>=394)&(x<645)&(y>1378)&(y<1415)
        self.clean[hole]=tiles[hole]
        self.clean[(x>395)&(x<445)&(y>1260)&(y<1375)]=0
        self.clean[(x>382)&(x<445)&(y>=1414)&(y<1427)]=tiles[(x>382)&(x<445)&(y>=1414)&(y<1427)]
        # Remove original sleeve and trailing shadow behind the mouse.
        self.clean[(x<366)&(y>1400)]=0
        self.arm0=ARM-self.off
        self.hand0=PALM-self.off

    def frame(self,t,dx=0,dy=0,click=0):
        s=self.s
        if t<=0:
            return self.raw
        arc=4*t*(1-t)
        def warp(tex,start,end,weights,hand=False):
            dst=start*(1-t)+(end-self.off)*t
            dst[:,:,0]+=np.array(weights)[:,None]*dx
            dst[:,:,1]+=np.array(weights)[:,None]*(dy-arc*(69 if hand else 71))
            if hand:
                dst[4:,0:2,1]+=click*np.array([[1,0],[4.6,1],[5.8,2],[6,2]])
                dst[4:,0:2,0]-=click*1.1
            uv=field(start,dst,s,self.shape)
            return cv2.remap(tex,uv,None,cv2.INTER_LINEAR)
        sleeve=warp(self.arm,self.arm0,BEND,[0,0,.06,.27,.5,.9,1,1])
        out=composite(self.clean,sleeve)
        mouse=cv2.warpAffine(self.mouse,np.float32([[1,0,dx*s],[0,1,dy*s]]),(self.shape[1],self.shape[0]))
        out=composite(out,mouse)
        hand=warp(self.hand,self.hand0,GRIP,[1]*8,True)
        cast=cv2.GaussianBlur(hand[:,:,3],(0,0),max(.6,s*(4+8*arc)))
        contact=np.roll(cast,round(s*6),axis=0).astype('float32')/255
        out[:,:,:3]=(out[:,:,:3]*(1-contact[:,:,None]*(.40-.29*arc))).astype('uint8')
        out=composite(out,hand)
        # Lock the upper section of the sleeve to the stationary shoulder.
        restore=np.clip((self.y-1024)/52,0,1)[:,:,None]
        return (out*restore+self.raw*(1-restore)+.5).astype('uint8')
