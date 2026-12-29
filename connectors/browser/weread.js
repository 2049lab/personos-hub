// Injected only after the reader site is enabled. Never inspect chapters, notes or page URLs beyond the book ID.
(() => {
  if (window !== top || location.origin !== 'https://weread.qq.com' ||
      chrome.extension?.inIncognitoContext || globalThis.personOSWeRead) return;
  globalThis.personOSWeRead = true;
  const subscriptions = new AbortController();
  const options = { signal: subscriptions.signal };
  const saved = new Set();
  let day, timer, candidate, lastTitle, sending = false;

  function clean(value) {
    const title = (value || '').replace(/\s+/g, ' ').replace(/\s*[-—|_]\s*微信读书$/, '').trim();
    return !title || title.length > 160 || /^(?:微信读书(?:网页版)?|加载中[….]*|登录)$|^https?:\/\//i.test(title)
      ? '' : title;
  }

  function visibleTitle() {
    for (const selector of ['.readerTopBar_title_link', '.wr_flyleaf_page_bookInfo_bookTitle',
                            '.horizontalReaderCoverPage_content_bookTitle']) {
      const node = document.querySelector(selector);
      if (!node?.getClientRects().length) continue;
      const css = getComputedStyle(node);
      if (css.visibility !== 'visible' || css.opacity === '0') continue;
      const title = clean(node.innerText);
      if (title) return title;
    }
    return '';
  }

  function pause() {
    clearTimeout(timer);
    candidate = undefined;
  }

  function onSettingChanged(changes, area) {
    if (area === 'local' && changes['personos-weread'] && !changes['personos-weread'].newValue) stop();
  }

  function stop() {
    chrome.storage?.onChanged.removeListener(onSettingChanged);
    subscriptions.abort();
    pause();
    globalThis.personOSWeRead = false;
  }

  async function publish(entry) {
    sending = true;
    const { title, book } = entry;
    try {
      const result = await chrome.runtime.sendMessage({ op: 'weread', title, book });
      if (result?.value?.inactive) return stop();
      if (result?.ok === true && result.value?.saved === true) {
        if (day === entry.day) saved.add(book);
        return;
      }
    } catch {
      // An extension update invalidates the original injected script.
      if (!chrome.runtime?.id) return stop();
    } finally {
      sending = false;
    }
    // Retry transient bridge errors twice, only while the same view stays in focus.
    entry.next = Date.now() + ([30_000, 60_000][entry.failures++] ?? Infinity);
  }

  function check() {
    clearTimeout(timer);
    if (document.visibilityState !== 'visible' || !document.hasFocus()) return pause();
    // Poll the path as well as listening for SPA navigation, without observing any page content.
    timer = setTimeout(check, 1000);
    const book = /^\/web\/reader\/([0-9a-g]{23,24}(?:k[0-9a-zA-Z]{6,70})?)$/.exec(location.pathname)?.[1];
    const today = new Date().toDateString();
    if (day !== today) {
      day = today;
      saved.clear();
      candidate = undefined;
    }
    if (!book || saved.has(book)) {
      candidate = undefined;
      return;
    }
    const heading = visibleTitle();
    const meta = clean(document.head?.querySelector('meta[property="og:title"]')?.content);
    const title = heading || meta;
    // A route change may leave stale metadata even after the new toolbar appears.
    const stale = lastTitle && (lastTitle.book !== book ?
      title === lastTitle.title || title === lastTitle.meta :
      !heading && title === lastTitle.meta && title !== lastTitle.title);
    if (!title || stale) {
      candidate = undefined;
      return;
    }
    if (candidate?.book !== book || candidate.title !== title) {
      lastTitle = { book, title, meta };
      candidate = { book, title, day, failures: 0, next: Date.now() + 15_000 };
    }
    if (!sending && Date.now() >= candidate.next) void publish(candidate);
  }

  chrome.storage.onChanged.addListener(onSettingChanged);
  for (const event of ['blur', 'pagehide']) window.addEventListener(event, pause, options);
  for (const event of ['focus', 'pageshow', 'popstate']) window.addEventListener(event, check, options);
  window.navigation?.addEventListener('currententrychange', check, options);
  document.addEventListener('visibilitychange', check, options);
  check();
})();
