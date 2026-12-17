/* DMA Studio - interactive layer on top of the animation engine (script.js)
 * Tabs: Learn (guided slow-motion lessons) | Concepts | Explore (runner + handshake lab) | Quiz
 * Free: uses only the browser's built-in speech engine and Web Audio.
 */
(function () {
  'use strict';
  const $ = (id) => document.getElementById(id);
  const D = window.SCENES;
  const API = window.__dma.api;
  const S = API.state;
  const cues = API.cues;
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const scene = (id) => D.scenes.find((s) => s.id === id);
  const cueIdx = (id, k) => scene(id).cues[k].index;

  // ============================================================ sound FX (Web Audio, no files)
  let actx = null;
  function tone(freq, dur, type, vol, when) {
    if (!$('chkSfx').checked) return;
    try {
      actx = actx || new (window.AudioContext || window.webkitAudioContext)();
      const t0 = actx.currentTime + (when || 0);
      const o = actx.createOscillator(), g = actx.createGain();
      o.type = type || 'sine'; o.frequency.value = freq;
      g.gain.setValueAtTime(vol || 0.05, t0);
      g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
      o.connect(g); g.connect(actx.destination);
      o.start(t0); o.stop(t0 + dur + 0.02);
    } catch (e) { /* audio not available */ }
  }
  const sfx = {
    click() { tone(620, 0.05, 'triangle', 0.035); },
    ok() { tone(660, 0.12, 'sine', 0.06); tone(880, 0.18, 'sine', 0.06, 0.1); },
    bad() { tone(160, 0.25, 'sawtooth', 0.05); },
    pop() { tone(420, 0.08, 'sine', 0.035); }
  };
  document.addEventListener('click', (e) => { if (e.target.closest('button')) sfx.click(); });

  // ============================================================ tabs
  let current = 'learn';
  const tabs = ['learn', 'concepts', 'explore', 'quiz'];
  function showTab(name) {
    if (current === 'explore' && name !== 'explore') leaveExplore();
    current = name;
    tabs.forEach((t) => {
      $('tab-' + t).classList.toggle('hide', t !== name);
      document.querySelector('[data-tab="' + t + '"]').classList.toggle('active', t === name);
    });
    if (name === 'explore') enterExplore();
    if (name === 'quiz' || name === 'concepts') { if (S.playing) API.setPlaying(false); }
  }
  document.querySelectorAll('[data-tab]').forEach((b) => { b.onclick = () => showTab(b.dataset.tab); });

  // ============================================================ LEARN
  const LESSONS = [
    { title: 'DMA basics & components', ids: ['what', 'components'] },
    { title: 'Registers & step-by-step working', ids: ['registers', 'working'] },
    { title: 'Cycle stealing, burst & advantages', ids: ['steal', 'burst', 'advantages', 'summary'] }
  ].map((l) => {
    const first = scene(l.ids[0]).cues[0].index;
    const ls = scene(l.ids[l.ids.length - 1]);
    return Object.assign(l, { range: [first, ls.cues[ls.cues.length - 1].index] });
  });
  let curLesson = 0, stoppedAtEnd = false;

  const lessonChips = $('lessonChips');
  LESSONS.forEach((l, i) => {
    const b = document.createElement('button');
    b.className = 'chip'; b.textContent = (i + 1) + '. ' + l.title;
    b.onclick = () => { showTab('learn'); selectLesson(i, true); };
    lessonChips.appendChild(b);
  });

  function renderLesson(n) {
    curLesson = n;
    [...lessonChips.children].forEach((b, i) => b.classList.toggle('active', i === n));
    $('lessonCount').textContent = (n + 1) + ' / ' + LESSONS.length;
    const list = $('stepList');
    list.innerHTML = '';
    for (let k = LESSONS[n].range[0]; k <= LESSONS[n].range[1]; k++) {
      const li = document.createElement('li');
      li.dataset.i = k; li.textContent = cues[k].text;
      li.onclick = () => stepTo(k);
      list.appendChild(li);
    }
  }
  function markStep(i) {
    document.querySelectorAll('#stepList li').forEach((li) => {
      const on = Number(li.dataset.i) === i;
      li.classList.toggle('active', on);
      if (on) li.scrollIntoView({ block: 'nearest' });
    });
    $('stepCard').textContent = cues[i].text;
  }
  const stopFor = (n) => ($('lsAuto').checked ? null : LESSONS[n].range[1]);

  function selectLesson(n, play) {
    renderLesson(n);
    API.ensureStarted(); API.free(false);
    API.setStopAt(stopFor(n));
    stoppedAtEnd = false;
    API.goTo(LESSONS[n].range[0], !!play);
    $('lsPlay').focus({ preventScroll: true });
  }
  function stepTo(i) {
    if (current !== 'learn') showTab('learn');
    const [a, b] = LESSONS[curLesson].range;
    i = clamp(i, a, b);
    const was = S.playing;
    API.ensureStarted(); API.free(false);
    API.setStopAt(stopFor(curLesson));
    stoppedAtEnd = false;
    API.goTo(i, was);
  }

  $('startBtn').onclick = () => { API.ensureStarted(); selectLesson(0, true); };
  $('lsPrev').onclick = () => stepTo(S.i < 0 ? LESSONS[curLesson].range[0] : S.i - 1);
  $('lsNext').onclick = () => stepTo(S.i < 0 ? LESSONS[curLesson].range[0] : S.i + 1);
  $('lsReset').onclick = () => { showTab('learn'); selectLesson(curLesson, false); };
  $('lsPlay').onclick = () => {
    if (current !== 'learn') showTab('learn');
    API.ensureStarted(); API.free(false);
    if (S.playing) { API.setPlaying(false); return; }
    const [a, b] = LESSONS[curLesson].range;
    if (S.i < a || S.i > b) { selectLesson(curLesson, true); return; }
    if (stoppedAtEnd) {
      stoppedAtEnd = false;
      if (S.i >= b && !$('lsAuto').checked) { selectLesson(curLesson, true); return; }   // replay lesson
      API.setStopAt(stopFor(curLesson));
      API.goTo(Math.min(cues.length - 1, S.i + 1), true);
      return;
    }
    API.setStopAt(stopFor(curLesson));
    API.setPlaying(true);
  };
  $('lsReplay').onclick = () => {
    if (S.i < 0) return;
    API.ensureStarted(); API.free(false);
    API.setStopAt(S.i);                       // play just this one step again
    stoppedAtEnd = false;
    API.goTo(S.i, true);
  };
  $('lsAuto').onchange = () => { API.setStopAt(stopFor(curLesson)); };

  document.addEventListener('dma:cue', (e) => {
    const i = e.detail.index;
    stoppedAtEnd = false;
    const n = LESSONS.findIndex((l) => i >= l.range[0] && i <= l.range[1]);
    if (n >= 0 && n !== curLesson) renderLesson(n);
    markStep(i);
    if (cues[i].actions.some((a) => a[0] === 'packet')) sfx.pop();
  });
  document.addEventListener('dma:stop', () => { stoppedAtEnd = true; });
  document.addEventListener('dma:ui', () => {
    $('lsPlay').innerHTML = S.playing ? '&#10074;&#10074; Pause' : '&#9654; Play';
  });

  // ============================================================ CONCEPTS
  const CONCEPTS = [
    { t: 'What is DMA?', from: ['what', 4], to: ['what', 5],
      x: 'Direct Memory Access, or DMA, is a technique where a special hardware unit moves data directly between an I/O device and main memory. The CPU only starts the transfer. It does not copy every word itself, so it stays free for other work.' },
    { t: 'DMA Controller', from: ['components', 4], to: ['components', 6],
      x: 'The DMA controller is a special purpose processor. It can take over the system bus and move data by itself. It holds three registers, and it has dedicated lines to the CPU: Bus Request, Bus Grant and Interrupt.' },
    { t: 'Address Register (AR)', from: ['registers', 1], to: ['registers', 1],
      x: 'The Address Register holds the starting memory address of the block. After every word is transferred, it is incremented so that it points to the next memory location.' },
    { t: 'Word Count Register (WC)', from: ['registers', 2], to: ['registers', 2],
      x: 'The Word Count Register holds the number of words still to be transferred. After every word it is decremented by one. When it reaches zero, the whole block has been transferred.' },
    { t: 'Status & Control Register', from: ['registers', 3], to: ['registers', 6],
      x: 'The Status and Control Register controls the operation and reports its state. The R/W bit gives the direction: one is a read from memory to the device, zero is a write from the device to memory. The Done flag becomes one when the block is finished. The IE bit enables an interrupt at the end, and the IRQ bit shows that an interrupt was requested.' },
    { t: 'Bus Request & Bus Grant', from: ['working', 4], to: ['working', 5],
      x: 'Before moving data, the controller sends a Bus Request to the CPU. The CPU finishes its current bus cycle, releases the bus, and replies with a Bus Grant. Now the DMA controller is the bus master and can transfer data.' },
    { t: 'Cycle Stealing Mode', from: ['steal', 0], to: ['steal', 3],
      x: 'In cycle stealing mode the controller transfers only one word at a time. It steals one memory cycle from the CPU and then gives the bus back. The CPU and the controller take turns, so the CPU slows down only slightly. This suits slow devices.' },
    { t: 'Block (Burst) Mode', from: ['burst', 0], to: ['burst', 3],
      x: 'In block mode, also called burst mode, the controller keeps the bus for the whole block and transfers all words in one continuous burst. This gives the highest speed, but the CPU must wait during the burst. It suits fast devices and large blocks.' },
    { t: 'Advantages of DMA', from: ['advantages', 0], to: ['advantages', 6],
      x: 'DMA gives high speed data transfer, frees the CPU for other programs, reduces CPU overhead, is efficient for large blocks, needs only one interrupt per block, and lets computation and I/O run in parallel.' }
  ];
  let curConcept = 0;
  const conceptChips = $('conceptChips');
  CONCEPTS.forEach((c, i) => {
    const b = document.createElement('button');
    b.className = 'chip'; b.textContent = (i + 1) + '. ' + c.t;
    b.onclick = () => showConcept(i);
    conceptChips.appendChild(b);
  });
  function showConcept(i) {
    curConcept = i;
    [...conceptChips.children].forEach((b, k) => b.classList.toggle('active', k === i));
    $('conceptCount').textContent = (i + 1) + ' / ' + CONCEPTS.length;
    $('conceptDetail').innerHTML = '<h3></h3><p></p>';
    $('conceptDetail').querySelector('h3').textContent = CONCEPTS[i].t;
    $('conceptDetail').querySelector('p').textContent = CONCEPTS[i].x;
  }
  $('cDemo').onclick = () => {
    const c = CONCEPTS[curConcept];
    API.ensureStarted(); API.free(false);
    API.setStopAt(cueIdx(c.to[0], c.to[1]));
    stoppedAtEnd = false;
    API.goTo(cueIdx(c.from[0], c.from[1]), true);
  };
  $('cListen').onclick = () => { if (S.playing) API.setPlaying(false); API.speakText(CONCEPTS[curConcept].x); };
  $('cPrev').onclick = () => showConcept((curConcept + CONCEPTS.length - 1) % CONCEPTS.length);
  $('cNext').onclick = () => showConcept((curConcept + 1) % CONCEPTS.length);

  // ============================================================ EXPLORE
  const COL = { cyan: '#22d3ee', amber: '#fbbf24', green: '#4ade80', red: '#f87171', purple: '#c084fc' };
  const PARTS = [['reset'], ['show', 'dmacG', 'iodmacG', 'w_br', 'w_bg', 'w_int'], ['hide', 'iobusG'], ['clearhl']];
  const pk = (path, label, color, dur, delay) => API.run(['packet', path, label, color, dur, delay || 0]);
  const at = (ms, a) => API.run(['after', ms, a]);
  const hl = (ms, ...ids) => { at(ms, ['clearhl']); at(ms, ['hl', ...ids]); };
  const ban = (ms, txt) => at(ms, ['banner', txt]);
  const logAt = (ms, txt) => at(ms, ['event', 'log:' + txt]);
  const logEl = $('log');
  function addLog(t) { const li = document.createElement('li'); li.textContent = t; logEl.appendChild(li); logEl.scrollTop = logEl.scrollHeight; }
  const clearLog = () => { logEl.innerHTML = ''; };

  let runBusy = false, labBusy = false;
  function freshStage(label, base) {
    API.runAll(PARTS);
    for (let i = 0; i < 4; i++) API.run(['memlabel', i, (base + i) + ' : --']);
    API.run(['banner', label]);
    API.setSub('');
  }
  function enterExplore() {
    if (S.playing) API.setPlaying(false);
    API.ensureStarted(); API.stopSpeech(); API.free(true);
    API.showScene('main');
    freshStage('Explore: run your own DMA transfer', 2000);
    runBusy = false; $('exRun').disabled = false; labReset(true); clearLog();
  }
  function leaveExplore() {
    API.free(false); runBusy = false; labBusy = false;
    if (S.i >= 0) { API.setStopAt(stopFor(curLesson)); API.goTo(S.i, false); }
    else { API.resetAll(); API.showScene('title'); }
  }

  // ---- transfer runner
  $('exRun').onclick = () => {
    if (runBusy || labBusy) return;
    const A = clamp(parseInt($('exAddr').value, 10) || 2000, 0, 9990);
    const N = clamp(parseInt($('exWords').value, 10) || 4, 1, 4);
    const mode = $('exMode').value;
    $('exAddr').value = A; $('exWords').value = N;
    runBusy = true; $('exRun').disabled = true; clearLog(); labReset(true);
    freshStage(mode === 'burst' ? 'Block (Burst) mode transfer' : 'Cycle Stealing mode transfer', A);

    // step 1: CPU programs the controller
    ban(0, 'Step 1: CPU programs AR, WC and Status/Control'); hl(0, 'cpu', 'dmac');
    at(0, ['text', 'cpu_st', 'Programming the DMAC']);
    pk('p_cpu_dmac', 'Init', COL.amber, 1500);
    logAt(0, 'CPU writes AR = ' + A + ', WC = ' + N + ', R/W = 0 (device to memory), IE = 1');
    at(1500, ['text', 'ar_v', String(A)]); at(1500, ['text', 'wc_v', String(N)]);
    at(1500, ['text', 'scr_v', 'R/W=0 Done=0 IE=1']);
    at(1500, ['text', 'cpu_st', 'Running other tasks']);
    let t = 2200;

    const handshake = (s, label) => {
      at(s, ['text', 'io_st', 'Data ready!']); ban(s, label + ': DMA request (DREQ)'); hl(s, 'io');
      pk('p_dreq', 'DREQ', COL.cyan, 900, s); logAt(s, 'Device sends DREQ');
      ban(s + 1000, 'Bus Request (BR) to the CPU'); hl(s + 1000, 'dmac', 'w_br');
      at(s + 1000, ['wire', 'w_br', 'on']); pk('p_br', 'BR', COL.amber, 900, s + 1000); logAt(s + 1000, 'DMAC sends Bus Request');
      ban(s + 2000, 'Bus Grant (BG) from the CPU'); hl(s + 2000, 'cpu', 'w_bg');
      at(s + 2000, ['wire', 'w_bg', 'on']); at(s + 2000, ['text', 'cpu_st', 'Bus released']);
      pk('p_bg', 'BG', COL.green, 900, s + 2000); logAt(s + 2000, 'CPU releases the bus and sends Bus Grant');
    };
    const word = (s, w) => {
      ban(s, 'Word ' + (w + 1) + ' of ' + N + ': device -> DMAC -> memory'); hl(s, 'io', 'dmac', 'mem');
      pk('p_io_dmac', 'Data', COL.purple, 800, s); pk('p_dmac_mem', 'Data', COL.purple, 900, s + 800);
      at(s + 1800, ['mem', w, (A + w) + ' : W' + (w + 1)]);
      at(s + 1800, ['text', 'ar_v', String(A + w + 1)]); at(s + 1800, ['text', 'wc_v', String(N - w - 1)]);
      logAt(s + 1800, 'Word ' + (w + 1) + ' stored at ' + (A + w) + '  ->  AR = ' + (A + w + 1) + ', WC = ' + (N - w - 1));
    };

    if (mode === 'burst') {
      handshake(t, 'Burst');
      t += 3000;
      for (let w = 0; w < N; w++) { word(t, w); t += 2300; }
    } else {
      for (let w = 0; w < N; w++) {
        handshake(t, 'Word ' + (w + 1));
        word(t + 3000, w);
        at(t + 4900, ['text', 'cpu_st', 'Running (bus returned)']);
        logAt(t + 4900, 'DMAC returns the bus; CPU continues');
        t += 5600;
      }
    }
    ban(t, 'WC = 0: Done = 1, interrupt raised'); hl(t, 'scr', 'w_int');
    at(t, ['text', 'scr_v', 'Done=1 IE=1 IRQ=1']); at(t, ['text', 'io_st', 'Transfer complete']);
    at(t, ['wire', 'w_int', 'on']); pk('p_int', 'INT', COL.red, 1200, t);
    at(t + 1300, ['text', 'cpu_st', 'Servicing interrupt']);
    logAt(t, 'WC reached 0: Done flag set, interrupt sent to the CPU');
    at(t + 1500, ['event', 'runner-done']);
  };

  // ---- handshake lab
  const LAB = [
    ['init', '1. CPU programs the registers'],
    ['dreq', '2. Device sends DREQ'],
    ['br', '3. DMAC sends Bus Request (BR)'],
    ['bg', '4. CPU sends Bus Grant (BG)'],
    ['xfer', '5. Transfer one word'],
    ['int', '6. Raise interrupt (Done)']
  ];
  const lab = { stage: 0, wc: 3 };
  const labBtns = $('labBtns');
  LAB.forEach(([id, text]) => {
    const b = document.createElement('button');
    b.textContent = text; b.dataset.id = id;
    b.onclick = () => labStep(id);
    labBtns.appendChild(b);
  });
  function labMsg(text, ok) { const m = $('labMsg'); m.textContent = text; m.className = 'labMsg ' + (ok ? 'ok' : 'bad'); }
  function labReset(silent) {
    lab.stage = 0; lab.wc = 3; labBusy = false;
    [...labBtns.children].forEach((b) => b.classList.remove('done'));
    if (silent) labMsg('Do the steps in the correct order. A wrong step shows what is missing.', true);
  }
  $('labReset').onclick = () => {
    if (runBusy) return;
    freshStage('Handshake Lab: do the steps in order', 3000);
    labReset(true);
  };
  function labStep(id) {
    if (runBusy || labBusy) return;
    const order = LAB.map((x) => x[0]);
    const stepNo = order.indexOf(id);
    const expected = lab.stage;                       // index of the step that is expected next
    const okXfer = id === 'xfer' && expected === 4 && lab.wc > 0;
    if (lab.stage === 6) { labMsg('Complete! Press Reset Lab to try again.', true); return; }
    if (!(stepNo === expected || okXfer)) {
      sfx.bad();
      if (id === 'xfer' && expected < 4) labMsg('Bus contention! The DMAC cannot use the bus before the CPU grants it (BG).', false);
      else if (id === 'int' && expected === 4) labMsg('The block is not finished yet: WC must reach 0 before Done and the interrupt.', false);
      else if (stepNo < expected) labMsg('That step is already done. Next: ' + LAB[Math.min(expected, 5)][1] + '.', false);
      else labMsg('Not yet. First: ' + LAB[expected][1] + '.', false);
      return;
    }
    sfx.ok(); labBusy = true;
    setTimeout(() => { labBusy = false; }, 1900);
    if (id === 'init') {
      freshStage('Handshake Lab', 3000);
      ban(0, 'CPU programs AR, WC, Status/Control'); hl(0, 'cpu', 'dmac');
      pk('p_cpu_dmac', 'Init', COL.amber, 1500);
      at(1500, ['text', 'ar_v', '3000']); at(1500, ['text', 'wc_v', '3']); at(1500, ['text', 'scr_v', 'R/W=0 Done=0 IE=1']);
      at(1500, ['text', 'cpu_st', 'Running other tasks']);
      lab.stage = 1; lab.wc = 3; labMsg('Registers programmed: AR = 3000, WC = 3. Now the device must request DMA.', true);
    } else if (id === 'dreq') {
      API.run(['text', 'io_st', 'Data ready!']); API.run(['clearhl']); API.run(['hl', 'io']);
      pk('p_dreq', 'DREQ', COL.cyan, 1400); lab.stage = 2; labMsg('DREQ sent. The DMAC needs the bus: send a Bus Request.', true);
    } else if (id === 'br') {
      API.run(['clearhl']); API.run(['hl', 'dmac', 'w_br']); API.run(['wire', 'w_br', 'on']);
      pk('p_br', 'BR', COL.amber, 1500); lab.stage = 3; labMsg('Bus Request sent. The CPU must answer with a Bus Grant.', true);
    } else if (id === 'bg') {
      API.run(['clearhl']); API.run(['hl', 'cpu', 'w_bg']); API.run(['wire', 'w_bg', 'on']);
      API.run(['text', 'cpu_st', 'Bus released']); pk('p_bg', 'BG', COL.green, 1500);
      lab.stage = 4; labMsg('Bus granted. The DMAC is bus master: transfer the words (3 needed).', true);
    } else if (id === 'xfer') {
      const w = 3 - lab.wc;
      API.run(['clearhl']); API.run(['hl', 'io', 'dmac', 'mem']);
      pk('p_io_dmac', 'Data', COL.purple, 800); pk('p_dmac_mem', 'Data', COL.purple, 900, 800);
      at(1800, ['mem', w, (3000 + w) + ' : W' + (w + 1)]);
      at(1800, ['text', 'ar_v', String(3000 + w + 1)]); at(1800, ['text', 'wc_v', String(2 - w)]);
      lab.wc -= 1;
      labMsg('Word ' + (w + 1) + ' moved. AR = ' + (3000 + w + 1) + ', WC = ' + lab.wc + (lab.wc ? '. Transfer the next word.' : '. WC = 0: raise the interrupt.'), true);
      if (lab.wc === 0) lab.stage = 5;
    } else if (id === 'int') {
      API.run(['clearhl']); API.run(['hl', 'scr', 'w_int']);
      API.run(['text', 'scr_v', 'Done=1 IE=1 IRQ=1']); API.run(['wire', 'w_int', 'on']);
      pk('p_int', 'INT', COL.red, 1500); at(1600, ['text', 'cpu_st', 'Servicing interrupt']);
      lab.stage = 6; labMsg('Complete! Done = 1 and the CPU handles the interrupt. Press Reset Lab to try again.', true);
    }
    const b = [...labBtns.children].find((x) => x.dataset.id === id);
    if (b && (id !== 'xfer' || lab.wc === 0)) b.classList.add('done');
    addLog(LAB[stepNo][1]);
  };

  document.addEventListener('dma:event', (e) => {
    const d = String(e.detail);
    if (d.startsWith('log:')) addLog(d.slice(4));
    else if (d === 'runner-done') { runBusy = false; $('exRun').disabled = false; sfx.ok(); }
  });

  // ============================================================ QUIZ
  const QUIZ = [
    { q: 'In a DMA transfer, which unit moves the data between the I/O device and memory?',
      o: ['The CPU', 'The DMA controller', 'The ALU', 'The cache'], a: 1,
      h: 'The CPU only starts the transfer.', e: 'The DMA controller moves the data directly. The CPU only programs it and then does other work.' },
    { q: 'Which register holds the number of words still to be transferred?',
      o: ['Address Register', 'Word Count Register', 'Status and Control Register', 'Instruction Register'], a: 1,
      h: 'It counts down to zero.', e: 'The Word Count Register is decremented after every word. At zero, the block is complete.' },
    { q: 'After each word is transferred, what happens to AR and WC?',
      o: ['Both are incremented', 'Both are decremented', 'AR is incremented, WC is decremented', 'AR is decremented, WC is incremented'], a: 2,
      h: 'The address moves forward, the remaining count goes down.', e: 'AR points to the next memory location (incremented). WC counts the words left (decremented).' },
    { q: 'What does R/W = 1 mean in the Status and Control Register?',
      o: ['Write: device to memory', 'Read: memory to the I/O device', 'Interrupt enabled', 'Transfer finished'], a: 1,
      h: 'One means read, from memory.', e: 'R/W = 1 is a read operation: data goes from memory to the I/O device. R/W = 0 is a write: device to memory.' },
    { q: 'How does the CPU answer a Bus Request from the DMA controller?',
      o: ['Interrupt', 'DMA acknowledge', 'Bus Grant', 'DMA request'], a: 2,
      h: 'It hands the bus over.', e: 'After finishing its current bus cycle, the CPU releases the bus and sends a Bus Grant. The DMAC becomes bus master.' },
    { q: 'In cycle stealing mode, how much data does the controller move each time it gets the bus?',
      o: ['One word', 'The whole block', 'One byte of the status register', 'Nothing, the CPU copies it'], a: 0,
      h: 'It steals just one memory cycle.', e: 'Cycle stealing moves one word per stolen memory cycle, then returns the bus to the CPU.' },
    { q: 'Which mode gives the highest transfer speed but makes the CPU wait?',
      o: ['Cycle stealing mode', 'Programmed I/O', 'Block (burst) mode', 'Interrupt-driven I/O'], a: 2,
      h: 'The controller keeps the bus for the whole block.', e: 'In block (burst) mode, the DMAC holds the bus for the entire block, so the transfer is fastest and the CPU waits.' },
    { q: 'How many interrupts are needed for a whole DMA block transfer?',
      o: ['One per word', 'One per byte', 'One, at the end of the block', 'None are ever possible'], a: 2,
      h: 'Think about the Done flag and the IE bit.', e: 'DMA raises a single interrupt when the block is finished (Done = 1, IE = 1). This is a key advantage over per-word interrupts.' }
  ];
  const shuffle = (a) => { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
  let qi = 0, score = 0, answered = false;
  const box = $('quizBox');

  function renderQ() {
    answered = false;
    const Q = QUIZ[qi];
    const opts = shuffle(Q.o.map((text, i) => ({ text, ok: i === Q.a })));
    box.innerHTML = '';
    const head = document.createElement('div'); head.className = 'panelHead';
    head.innerHTML = '<h2>Quiz</h2><span>Q' + (qi + 1) + '/' + QUIZ.length + ' &nbsp; Score ' + score + '</span>';
    const q = document.createElement('p'); q.className = 'qText'; q.textContent = Q.q;
    box.append(head, q);
    const fb = document.createElement('div'); fb.className = 'qFb';
    opts.forEach((o) => {
      const b = document.createElement('button'); b.className = 'opt'; b.textContent = o.text;
      b.onclick = () => {
        if (answered) return; answered = true;
        [...box.querySelectorAll('.opt')].forEach((x, k) => { x.disabled = true; if (opts[k].ok) x.classList.add('right'); });
        if (o.ok) { score++; b.classList.add('right'); sfx.ok(); fb.textContent = 'Correct! ' + Q.e; }
        else { b.classList.add('wrong'); sfx.bad(); fb.textContent = 'Not quite. ' + Q.e; }
        next.hidden = false; head.querySelector('span').innerHTML = 'Q' + (qi + 1) + '/' + QUIZ.length + ' &nbsp; Score ' + score;
      };
      box.appendChild(b);
    });
    const row = document.createElement('div'); row.className = 'btnRow';
    const hint = document.createElement('button'); hint.textContent = 'Hint';
    hint.onclick = () => { fb.textContent = 'Hint: ' + Q.h; };
    const listen = document.createElement('button'); listen.innerHTML = '&#128266; Listen';
    listen.onclick = () => API.speakText(Q.q + ' ' + opts.map((o, k) => 'Option ' + (k + 1) + '. ' + o.text + '.').join(' '));
    const next = document.createElement('button'); next.textContent = qi + 1 < QUIZ.length ? 'Next question' : 'See result'; next.hidden = true;
    next.onclick = () => { qi++; if (qi < QUIZ.length) renderQ(); else renderResult(); };
    row.append(hint, listen, next);
    box.append(fb, row);
  }
  function renderResult() {
    const title = score === QUIZ.length ? 'Chief DMA Architect' : score >= 6 ? 'Senior Bus Engineer' : score >= 4 ? 'Junior Controller Designer' : 'Keep learning: replay the lessons';
    box.innerHTML = '<div class="panelHead"><h2>Quiz complete</h2></div><p class="qText">You scored <b>' + score + ' / ' + QUIZ.length + '</b></p><h3 class="rank"></h3>';
    box.querySelector('.rank').textContent = title;
    const again = document.createElement('button'); again.textContent = 'Play again';
    again.onclick = () => { qi = 0; score = 0; renderQ(); };
    box.appendChild(again);
    sfx.ok();
  }

  // ============================================================ voice test
  $('btnTest').onclick = () => {
    if (S.playing) API.setPlaying(false);
    if (!API.hasSpeech) { $('voiceMsg').textContent = 'This browser has no speech engine. Try Chrome or Edge.'; return; }
    $('voiceMsg').textContent = 'Playing voice test...';
    API.speakText('Voice ready. Welcome to the D M A studio. I will explain Direct Memory Access step by step.');
    setTimeout(() => { $('voiceMsg').textContent = 'Voice ready.'; }, 5000);
  };

  // ============================================================ init
  renderLesson(0);
  showConcept(0);
  renderQ();
  $('stepCard').textContent = 'Press Start (or Play) to begin the first lesson.';
  $('lsPlay').innerHTML = '&#9654; Play';
})();
