"""Single source for the preview timeline, local controller and shot book."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Shot:
    title: str
    seconds: float
    start: float
    end: float
    zh: str
    en: str
    local: str = ""

S = Shot
SHOTS = {
 'idle_normal':S('自然待机',10,1,9,'安坐，肩膀随两次浅呼吸轻起轻落。第 3 秒眨眼，第 7 秒短暂低视，发尾滞后。','Sit quietly through two shallow breaths. Blink at 3s, look down briefly at 7s. Hair settles behind the shoulders.','呼吸、眨眼、视线'),
 'idle_smile':S('轻轻微笑',9,1.7,7,'眼神先变柔，嘴角缓慢上扬，面颊微微抬起，第 5 秒自然眨眼。','Soften the eyes before slowly lifting the lip corners and cheeks. Blink once at 5s.','微笑'),
 'idle_look':S('转移视线',9,1.2,7,'先看画面左下方，头随后小幅偏转，6 秒时看回镜头。','Look down toward frame left, let the head follow by a few degrees. Look back to camera at 6s.','目光与轻转头'),
 'idle_think':S('安静思考',11,1.5,9,'目光轻轻抬向右上方并停留。微微收颌，呼吸保持平稳。','Glance up to frame right and pause with chin slightly tucked. Breathe steadily.','抬眼思考'),
 'idle_blink':S('自然眨眼',8,1,7,'在 1.8 秒与 5.4 秒自然眨眼，闭合快于睁眼，第二次稍慢。','Blink at 1.8 and 5.4 seconds. Close faster than opening. Make the second blink a little slower.','眼睑闭合'),
 'typing_slow':S('慢速打字',7,.55,6.45,'先看键盘，双手指尖稀疏交替按键，每秒约两次。腕部放松，指腹始终靠近键面。','Look at the keys first. Alternate fingertips at about two strokes per second, keeping wrists soft and finger pads near the caps.','分指敲击'),
 'typing_normal':S('日常打字',6,.45,5.55,'视线向下，双手四指自然错峰敲击，每秒约五次。中间抬眼一次，键盘固定。','Look down. Stagger four visible fingers per hand at about five taps per second. Glance up midway. Lock the keyboard in place.','分指敲击'),
 'typing_fast':S('快速打字',5,.35,4.65,'上身略前倾，双手指节错落连击，每秒约八次，小臂随动。视线专注。','Incline forward very slightly. Play staggered bursts of eight taps a second, with a subtle forearm follow-through and focused eyes.','分指敲击'),
 'mouse':S('操作鼠标',7,1,6,'右肘微收，右手离键沿弧线落在画面左侧黑鼠标。小幅移动，3.2 秒食指单击，5 秒回到鼠标原位。左手留在键盘。','Tuck the right elbow. Arc the right hand from the keys onto the black mouse at frame left. Move slightly, click at 3.2s and recenter at 5s. The left hand stays on the keys.','试验版 · 右臂伸收、移动、单击'),
 'enter':S('轻按回车',1.4,.25,.85,'人物右手轻按回车，手腕短促下压后回弹，下巴轻点，嘴角略弯。','Tap Return once with the right hand, rebound through the wrist, nod lightly and give a trace of a smile.','单指轻按、点头'),
 'slam':S('趣味回车',1.8,.46,1.18,'先微鼓脸，双手稍稍蓄力抬起，第 0.65 秒轻拍键盘，肩膀回弹，再露出笑意。','Puff cheeks gently, prepare both hands and tap the keyboard lightly at 0.65s. Recoil through the shoulders and smile.','指尖合击、回弹'),
 'pet':S('摸摸头',4,.95,2.8,'先抬眼，头略向一侧靠拢，眼睛弯起后轻闭，嘴角上扬，发梢滞后。没有其他人的手。','Look up first, lean subtly to one side, soften and close the eyes with a tender smile. Let the hair trail. Show no outside hands.','闭眼、偏头、微笑'),
 'heart':S('手指比心',4.8,1.55,3.18,'人物右手抬到同侧脸颊旁，拇指与食指交叉做小小的指心，略偏头微笑，另一手保持原位。','Raise the right hand by the same cheek. Cross thumb and index into a tiny finger heart. Tilt slightly and smile. Leave the other hand still.'),
 'cheek':S('双手托腮',8,2,6,'双肘支在桌上，身体略向前，两手离键轻托脸颊，注视镜头并微笑。手指沿面颊自然舒展。','Rest both elbows on the desk, lean forward, cradle the cheeks in both palms and smile at camera. Relax the fingers along the cheeks.'),
 'glance':S('偷偷看你',3.9,.8,2.75,'先低视工作区，眼睛先瞥向镜头，头随后轻转，短暂微笑。','Look down at work, steal a glance at the camera with the eyes first, then turn the head slightly and smile briefly.','视线、转头、微笑'),
 'sleepy':S('困意',6,1.5,4.8,'眼睑逐渐沉重，慢眨，点头一次，随后短暂清醒并坐直。','Let the lids grow heavy. Blink slowly, nod off once, then wake gently and straighten up.','慢眨、点头'),
 'yawn':S('打哈欠',5,1.1,3.7,'右手离键遮住嘴，肩膀轻提，闭眼打一个短哈欠。嘴巴保持被手遮挡。','Lift the right hand to cover the mouth. Raise shoulders and close the eyes for a short yawn, keeping the mouth covered.'),
 'stretch':S('伸懒腰',5.5,1.4,4,'双手离键，在肩旁收臂向后舒展，双肩上抬，轻闭眼睛。肘部、指尖始终在画面内。','Lift the hands beside the shoulders, draw bent elbows back and gently stretch with closed eyes. Keep elbows and fingertips in frame.'),
 'wave':S('挥手问好',5,1.1,3.8,'左手抬至脸侧，掌心向镜头，放松地左右挥腕两次，温柔微笑。','Raise the left hand beside the face, palm to camera. Wave twice from a relaxed wrist and smile warmly.'),
 'shy':S('害羞',4,.9,2.9,'微微低头，避开视线，嘴角慢慢扬起，再抬眼看向镜头。','Lower the chin, glance aside, smile gradually and look back at the camera.','低头、移开视线'),
 'pout':S('鼓脸',3,.7,2.1,'轻鼓双颊，眉毛轻挑，唇形变化很小，神情略带俏皮。','Puff both cheeks subtly. Lift the brows a touch with minimal lip movement and a playful expression.','脸颊与眉毛'),
 'sleep':S('伏案小睡',10,2.8,7.2,'双手在键盘后方轻叠，俯身将头靠在小臂上，闭眼浅呼吸，最后睁眼起身。','Fold the hands behind the keyboard, rest the head on the forearms and breathe gently with eyes closed. Open eyes and sit back up at the end.'),
 'offwork':S('下班庆祝',7,1,5.7,'停止敲击，微笑，双肩向后舒展；第 3 秒起抬右手向镜头轻挥两次，双手回键盘。','Stop typing and smile. Stretch the shoulders back. At 3s lift the right hand to wave twice to camera. Return both hands to the keys.')
}
IDLE=[k for k in SHOTS if k.startswith('idle_')]
TYPING=[k for k in SHOTS if k.startswith('typing_')]
SUSTAIN=set(TYPING+['mouse','pet','sleep'])
DEFAULTS=dict(skin='silk', size=382, always_on_top=True, passthrough=False, muted=True, pos=None,
              speed=1., style='自然', enter_mode='日常', frequency=1., chance=35, enable_petting=True,
              off_work_time='18:00', sleepy_time='21:30', sleep_time='22:00',
              off_enabled=True, sleepy_enabled=True, sleep_enabled=True, quality='标准',theme='跟随系统',
              glance_after=30,cheek_after=180,nap_after=600,stretch_after=2700, greet=True,
              motion=False,reach=True)
FALLBACK={'mouse':'idle_look','heart':'idle_smile','cheek':'idle_think','wave':'idle_smile',
          'sleep':'sleepy','offwork':'idle_smile','yawn':'sleepy','stretch':'idle_normal'}
