// The page receives action signals only. No text buffers, analytics, storage or input requests.
(() => {
  'use strict';
  const $ = sel => document.querySelector(sel);
  const menu = $('#menu'), toggle = $('#toggle-menu');
  const closeMenu = () => {
    menu.classList.remove('open');
    toggle.setAttribute('aria-expanded','false');
  };
  toggle.onclick = () => toggle.setAttribute('aria-expanded',String(menu.classList.toggle('open')));
  menu.onclick = closeMenu;

  // Locally opened review copies can also exercise the two finished packages.
  if (location.protocol === 'file:') {
    document.querySelectorAll('a[href*="/releases/latest/download/"]').forEach(a => {
      a.href = '../dist/' + a.href.split('/').pop();
    });
  }
  const clips = window.WEIWEI;
  const stage = $('#stage'), canvas = $('canvas'), still = $('#first'), ctx = canvas.getContext('2d');
  const pause = $('#pause'), bubble = $('#speech'), status = $('#label');
  const buttons = [...document.querySelectorAll('button[data-act]')];
  const words = {idle:'嗨，你好呀 ♡',typing:'一起写吧',mouse:'点一下',slam:'收到啦！',pet:'好舒服呀',heart:'送你一颗心',cheek:'听你说',sleep:'眯一会儿',wave:'你好呀！'};
  const N = canvas.width, interval = 1000 / 24;
  const {strokes,minFrame,minGap} = clips.mouse;
  // Fixed loading order independent of the guest's input. Never request third-party content.
  const images = {}, queue = [['mouse','grip']];
  for (const tag of Object.keys(clips)) images[tag] = [];
  const order = ['idle','typing','mouse','wave','heart','pet','cheek','sleep','slam'];
  for (const tags of [order.slice(0,3),order.slice(3)]) {
    for (let sheet=0;sheet<16;sheet++) for (const tag of tags) {
      if (sheet * 12 < clips[tag].total) queue.push([tag,sheet]);
    }
  }
  let errors = false;
  function load() {
    if (!queue.length) return;
    const [tag,k] = queue.shift();
    const img = new Image();
    img.decoding = 'async';
    img.onload = () => { images[tag][k] = img; load(); };
    img.onerror = () => {
      errors = true;
      status.textContent = bubble.textContent = '素材加载失败，请刷新';
      load();
    };
    img.src = 'media/' + tag + '-' + k + '.webp';
  }
  for(let i=0;i<3;i++) load();
  function available(tag,frame) { return !!images[tag][Math.floor(frame/12)]; }
  function layer(tag,frame,x=0,y=0,w=N,h=N) {
    const pic = images[tag][Math.floor(frame/12)];
    ctx.clearRect(x,y,w,h);
    ctx.drawImage(pic,frame%4*N+x,Math.floor(frame%12/4)*N+y,w,h,x,y,w,h);
  }
  let stopped = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let visible = true, tag = 'idle', index = 0, bridge = null, pending = '';
  let typedUntil = 0, moveUntil = 0, tap = 0, sweep = 0, next = 0, loading = false;
  const clicks = [];
  let holding = false, lastClick = -Infinity, variant = 0, cursor = 0;
  let due = 0, nextClick = 0, spacing = interval;
  function reflectPause() {
    pause.classList.toggle('stopped',stopped);
    pause.title = stopped ? '播放动画' : '暂停动画';
    pause.setAttribute('aria-label',pause.title);
    if(stopped) bubble.textContent = '已暂停';
    else bubble.textContent = words[tag];
  }
  reflectPause();
  function resetQueue() {
    clicks.length = typedUntil = moveUntil = 0;
    pending = '';
  }
  pause.onclick = () => { stopped = !stopped; resetQueue(); reflectPause(); };
  function activate(action) {
    tag = action; index = tap = sweep = 0; bridge = null;
    holding = false; lastClick = -Infinity; due = nextClick = 0;
    stage.dataset.action = action;
    buttons.forEach(b => b.classList.toggle('active',action===b.dataset.act));
    status.textContent = bubble.textContent = words[tag];
  }
  function ask(action, explicit=false) {
    if (!visible || document.hidden || errors) return;
    if (stopped) {
      if(!explicit) return;
      stopped = false; reflectPause();
    }
    if (action === 'mouse') {
      clicks.push(performance.now());
      if(tag==='mouse' && index<26) sweep=0;
      moveUntil = 0;
      if (pending === 'move') pending = '';
    } else if (action === 'move') {
      if (clicks.length || tap || pending || (tag !== 'mouse' && tag !== 'idle')) return;
      moveUntil = performance.now()+260;
      if(tag==='idle') pending='move';
    } else if (action === 'typing') {
      typedUntil = performance.now() + (explicit ? 1200 : 330);
      if(tag !== 'typing' || index > 92 || bridge) pending = action;
    } else pending = action;
    if (pending && tag !== 'idle' && action !== 'move' && pending !== tag) {
      status.textContent = '即将播放 · ' + words[pending];
    }
  }
  function enter() {
    if(clicks.length) activate('mouse');
    else if(pending) {
      const action = pending; pending = '';
      activate(action==='move' ? 'mouse' : action);
      if(action==='move') sweep = clips.mouse.sweep;
    } else if(tag !== 'idle') activate('idle');
    else index = 0;
  }
  function gripPose(pose) {
    ctx.clearRect(0,390,148,130);
    ctx.drawImage(images.mouse.grip,0,pose*130,148,130,0,390,148,130);
  }
  // Match GripPlayer's three strokes, including a neutral exposure between presses.
  // Advance at most one pose per repaint even on a slow or recently hidden tab.
  function press(now) {
    if (tap && clicks.length && now >= nextClick && spacing > minFrame) {
      spacing = minFrame;
      due = Math.min(due,now+spacing);
    }
    if (now < due) return;
    if (tap) {
      if (++cursor === strokes[variant].length) {
        tap = 0; gripPose(0); due = now+minFrame;
        return;
      }
    } else {
      if (!clicks.length || now < nextClick) return;
      const event = clicks.shift(), gap = event-lastClick;
      variant = gap >= 800 ? 0 : (variant+1)%strokes.length;
      lastClick = event;
      const buffered = clicks.length ? clicks[0]-event : 0;
      nextClick = now+Math.max(minGap,buffered);
      const span = clicks.length ? buffered : gap;
      spacing = Math.min(interval,Math.max(minFrame,(span-minFrame)/strokes[variant].length));
      cursor = 0; due = now;
    }
    tap = strokes[variant][cursor];
    gripPose(tap);
    due += spacing;
  }
  function draw(now) {
    if (tag === 'idle' && (pending || clicks.length)) enter();
    // The last grip exposure can receive a click between two body frames.
    if (holding && index===100 && (tap || clicks.length)) index=26;
    const grip = tag==='mouse' && index>=26 && index<100;
    if (grip && !tap && !sweep && !clicks.length && moveUntil > now) sweep=clips.mouse.sweep;
    if (!available(tag,index) || (grip && (!images.mouse.grip || (sweep && !available('mouse',sweep))))) {
      if (!errors) { bubble.textContent = '加载动作中…'; loading = true; }
      return;
    }
    if(loading) { bubble.textContent = words[tag]; loading = false; }
    if (grip && !sweep) {
      // Keep the lossless grip on its own clock while the body advances at 24 fps.
      ctx.save();
      ctx.beginPath(); ctx.rect(0,0,N,390); ctx.rect(148,390,N-148,130); ctx.clip();
      layer(tag,index);
      ctx.restore();
      if (!holding) gripPose(0);
      holding = true;
    } else {
      holding = false;
      layer(tag,index);
      if (grip && sweep) layer('mouse',sweep,0,336,168,184);
    }
    still.hidden = true;
    if (grip) {
      if(sweep && ++sweep >= clips.mouse.total) sweep=0;
      if(index===99 && (tap || clicks.length || sweep || moveUntil>now)) {index=26;return;}
    }
    if (tag==='typing') {
      if(bridge) {
        if(++index===bridge[0]+bridge[1]) { index=bridge[2]; bridge=null; }
        return;
      }
      const keep = typedUntil>now && !pending && !clicks.length;
      const cut = keep ? (index===92 && clips.typing.repeat) : clips.typing.release[index];
      if(cut) { bridge=cut; index=cut[0]; return; }
    }
    if (++index === clips[tag].n) enter();
  }
  function frame(now) {
    if (visible && !document.hidden && !stopped && !errors) {
      if (now>=next) {
        draw(now);
        next = Math.max(next+interval,now+interval*.3);
      }
      if (holding) press(now);
    }
    requestAnimationFrame(frame);
  }
  if ('IntersectionObserver' in window) new IntersectionObserver(([e])=>{
    visible = e.isIntersecting;
    if(!visible) resetQueue();
  },{rootMargin:'80px'}).observe(stage);
  document.addEventListener('visibilitychange',()=>{if(document.hidden) resetQueue();});
  buttons.forEach(b=>b.onclick=()=>ask(b.dataset.act,true));
  const skip = 'a,button,summary,input,textarea,select,[contenteditable]';
  document.addEventListener('keydown',e=>{
    if(e.key==='Escape') { closeMenu(); return; }
    if(e.altKey || e.ctrlKey || e.metaKey || e.target.closest('input,textarea,select,[contenteditable]')) return;
    if((e.key==='Enter' || e.key===' ') && e.target.closest(skip)) return;
    if(e.key==='Enter' && !e.repeat) ask('slam');
    else if(e.key.length===1 || e.isComposing || e.key==='Backspace') ask('typing');
  });
  document.addEventListener('click',e=>{
    if(!e.target.closest(skip) && e.button===0) ask('mouse');
  });
  stage.addEventListener('pointermove',e=>{
    if(e.pointerType==='mouse' && !e.buttons && !e.target.closest('button') &&
      Math.abs(e.movementX)+Math.abs(e.movementY)>1) ask('move');
  });
  activate('idle'); reflectPause(); requestAnimationFrame(frame);
})();
