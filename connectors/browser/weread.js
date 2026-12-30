// Only metadata from the visible toolbar and chapter heading may leave this script.
// A page turn needs both a user gesture and a change in the rendered reader.
(() => {
  if (window !== top || location.origin !== 'https://weread.qq.com' ||
      chrome.extension?.inIncognitoContext || globalThis.personOSWeRead) return;
  globalThis.personOSWeRead = true;
  const subscriptions = new AbortController();
  const options = { signal: subscriptions.signal };
  const saved = new Set();
  let mode, day, timer, gesture, candidate, state, sending = false;
  let previousBook, previousTitle, lastCheck;

  function visibleLabel(selector) {
    for (const node of document.querySelectorAll(selector)) {
      const rect = node.getBoundingClientRect();
      if (!rect.width || !rect.height || rect.bottom <= 0 || rect.right <= 0 ||
          rect.top >= innerHeight || rect.left >= innerWidth ||
          !node.checkVisibility({checkOpacity:true, checkVisibilityCSS:true})) continue;
      const value = node.innerText.trim().replace(/\s+/g, ' ');
      if (value && value.length <= 160 && !/https?:\/\/|^(?:微信读书|加载中|登录)/i.test(value)) return value;
    }
  }

  function view() {
    const book = /^\/web\/reader\/([0-9a-g]{23,24})(?:k[0-9a-zA-Z]{6,70})?$/.exec(location.pathname)?.[1];
    if (!book) return;
    const title = visibleLabel('.readerTopBar_title_link');
    // During an in-page book switch the old toolbar may linger on the new route.
    if (!title || (previousBook && book !== previousBook && title === previousTitle)) return;
    previousBook = book;
    previousTitle = title;
    const chapter = visibleLabel('.renderTargetContainer .renderTargetPageInfo_header_chapterTitle');
    if (!chapter) return;
    // The reader keeps hidden sheets mounted. Only compare the visible slots,
    // never inspect their descendants, canvas pixels, page text or annotations.
    const slots = [...document.querySelectorAll('.renderTargetContainer .renderTargetContent > .contentWrapper')]
      .flatMap((node, index) => node.getBoundingClientRect().width > 0 ? [index] : []).join(',');
    if (!slots) return;
    return {book, title, chapter, slots};
  }

  function report(next) {
    if (next === state) return;
    state = next;
    chrome.runtime.sendMessage({op:'wereadState', state}).catch(() => {
      if (!chrome.runtime?.id) stop();
    });
  }

  function pause() {
    clearTimeout(timer);
    gesture = candidate = lastCheck = undefined;
  }

  function onSettingChanged(changes, area) {
    if (area === 'local' && changes['personos-weread']) start(changes['personos-weread'].newValue);
  }

  function start(setting) {
    if (!setting) return stop();
    pause();
    state = undefined;
    mode = setting;
    check();
  }

  function stop() {
    chrome.storage?.onChanged.removeListener(onSettingChanged);
    subscriptions.abort();
    pause();
    globalThis.personOSWeRead = false;
  }

  async function publish(entry) {
    sending = true;
    const {title, book, chapter} = entry;
    try {
      const result = await chrome.runtime.sendMessage({op:'weread', turn:true, title, book,
        ...(mode === 'chapters' ? {chapter} : {})});
      if (result?.value?.inactive) return stop();
      if (result?.ok === true && result.value?.saved === true) {
        if (day === entry.day) saved.add(entry.key);
        if (candidate === entry) report('saved');
        return;
      }
    } catch {
      if (!chrome.runtime?.id) return stop();
    } finally {
      sending = false;
    }
    // Retry transient bridge errors twice while the same view stays in focus.
    if (candidate === entry) report('error');
    entry.next = Date.now() + ([30_000, 60_000][entry.failures++] ?? Infinity);
  }

  function foreground() {
    return mode && document.visibilityState === 'visible' && document.hasFocus();
  }

  function begin(event) {
    if (!event.isTrusted || !foreground() || event.altKey || event.metaKey || event.ctrlKey) return;
    if (event.type === 'keydown') {
      if (event.repeat || !['ArrowLeft','ArrowRight','PageUp','PageDown'].includes(event.key) ||
          event.target.closest?.('input,textarea,select,[contenteditable],[role="textbox"]')) return;
    } else if (event.button !== 0 || !event.target.closest?.('.renderTarget_pager_content')) return;
    const before = view();
    if (before) gesture = {...before, until: Date.now() + 5000};
  }

  function check() {
    clearTimeout(timer);
    if (!foreground()) return pause();
    if (!chrome.runtime?.id) return stop();
    const now = Date.now();
    const today = new Date(now).toDateString();
    if (day !== today) {
      day = today;
      saved.clear();
      pause();
    }
    if (now - lastCheck > 2500 || now < lastCheck) pause();
    lastCheck = now;
    timer = setTimeout(check, gesture ? 300 : 1000);
    if (gesture?.until < now) gesture = undefined;
    if (!location.pathname.startsWith('/web/reader/')) {
      gesture = candidate = undefined;
      return;
    }
    const current = view();
    if (!current) {
      candidate = undefined;
      return report('missing');
    }
    const {book, title, chapter, slots} = current;
    const key = mode === 'chapters' ? book + '\n' + chapter : book;
    if (saved.has(key)) {
      candidate = undefined;
      return report('saved');
    }
    if (candidate?.book !== book || candidate?.chapter !== chapter || candidate?.title !== title)
      candidate = undefined;
    if (gesture && gesture.book === book && gesture.title === title &&
        (gesture.chapter !== chapter || gesture.slots !== slots)) {
      gesture = undefined;
      if (!/^(版权信息|封面|目录|扉页)$/.test(chapter))
        candidate ??= {book, title, chapter, key, day, failures:0, next:now + 15_000};
    }
    if (!candidate) return report('ready');
    if (!candidate.failures) report('pending');
    if (!sending && now >= candidate.next) void publish(candidate);
  }

  chrome.storage.onChanged.addListener(onSettingChanged);
  for (const event of ['blur', 'pagehide']) window.addEventListener(event, pause, options);
  for (const event of ['focus', 'pageshow']) window.addEventListener(event, check, options);
  for (const event of ['keydown','pointerdown']) window.addEventListener(event, begin, {...options, capture:true});
  document.addEventListener('visibilitychange', check, options);
  chrome.storage.local.get('personos-weread').then(values => start(values['personos-weread']));
})();
