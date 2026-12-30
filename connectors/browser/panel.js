import { labels, sites, splitTags, filterHistory, displayKind } from './core.mjs';
import { imageOrigins, previewLoader } from './images.mjs';
import { t, localize, language, displayError, displayText } from './i18n.mjs';

localize();
let previews;
const $ = id => document.getElementById(id);
const glyphs = {
  back: 'M15 5l-7 7 7 7',
  history: 'M3 5v5h5 M3 10a9 9 0 1 1 1 7 M12 7v5l3 2',
  refresh: 'M20 3v6h-6 M4 21v-6h6 M4 9a8.5 8.5 0 0 1 16 0 M4 15a8.5 8.5 0 0 0 16 0',
  settings: 'M3 6h4m4 0h10 M3 12h10m4 0h4 M3 18h4m4 0h10 M7 6a2 2 0 1 0 4 0 2 2 0 1 0-4 0 M13 12a2 2 0 1 0 4 0 2 2 0 1 0-4 0 M7 18a2 2 0 1 0 4 0 2 2 0 1 0-4 0',
  pen: 'M14 5H6a3 3 0 0 0-3 3v10a3 3 0 0 0 3 3h10a3 3 0 0 0 3-3v-7 M9 12.5l9.3-9.3a1.9 1.9 0 0 1 2.7 2.7l-9.3 9.3-3.7 1z',
  tag: 'M3 5a2 2 0 0 1 2-2h6.2a3 3 0 0 1 2.1.88l7.1 7.1a2.65 2.65 0 0 1 0 3.75l-5.65 5.65a2.65 2.65 0 0 1-3.75 0l-7.1-7.1A3 3 0 0 1 3 11.2z M9.2 8A1.2 1.2 0 1 1 6.8 8a1.2 1.2 0 0 1 2.4 0',
  photo: 'M5 4h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z M3 17l5-5 4 4 3-3 6 6 M16 9a1 1 0 1 0-2 0 1 1 0 1 0 2 0',
  web: 'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0M3 12h18M12 3c5 4 5 14 0 18-5-4-5-14 0-18',
  screen: 'M8 4H4v4m0 8v4h4m8 0h4v-4m0-8V4h-4 M8 8h8v8H8z',
  more: 'M5 12h.5 M12 12h.5 M19 12h.5',
  save: 'M5 5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v15.5L12 16l-7 4.5z',
  check: 'M4 12l5 5L20 6',
  page: 'M5 3h9l5 5v13H5z M14 3v5h5 M9 12h6m-6 4h4',
  conversation: 'M3 5h18v12H9l-6 4z M7 9h10m-10 4h6',
  search: 'M19 10a8 8 0 1 1-16 0 8 8 0 1 1 16 0 M16 16l5 5',
  arrow: 'M6 18L18 6 M7 6h11v11',
  pulse: 'M2 13h5l4-10 4 18 3-8h4'
};

function icon(name) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  const path = document.createElementNS(svg.namespaceURI, 'path');
  path.setAttribute('d', glyphs[name] || glyphs.page);
  for (const [k, v] of Object.entries({viewBox:'0 0 24 24', fill:'none', stroke:'currentColor',
    'stroke-width':'1.7', 'stroke-linejoin':'round', 'stroke-linecap':'round', 'aria-hidden':'true'}))
    svg.setAttribute(k, v);
  svg.append(path);
  return svg;
}

for (const node of document.querySelectorAll('[data-icon]')) {
  node.prepend(icon(node.dataset.icon));
  if (node.title) node.setAttribute('aria-label', node.title);
}
function node(type, value, cls = '') {
  const el = document.createElement(type);
  el.textContent = value;
  el.className = cls;
  return el;
}
function notice(message = '') {
  $('notice').textContent = message;
  $('notice').hidden = !message;
}
async function call(op, args = {}) {
  const result = await chrome.runtime.sendMessage({ op, ...args });
  if (!result?.ok) throw new Error(result?.error ? displayError(result.error) : t('panelConnectionLost'));
  return result.value;
}

const params = new URLSearchParams(location.search);
const target = { tabId: Number(params.get('tab')), windowId: Number(params.get('window')) ||
  (await chrome.windows.getCurrent()).id };
let current, savedId, screenshot, history = [], mode = 'full', busy = false;
let capturing = false, connecting = true, reading = false;
const main = document.querySelector('main');
const positions = {};
const editors = {annotate:'note', tag:'tags'};

function editField(active) {
  for (const [button, field] of Object.entries(editors)) {
    $(field).hidden = field !== active;
    $(button).setAttribute('aria-expanded', String(field === active));
  }
  if (active) $(active).focus();
}

function syncActions() {
  $('actions').hidden = view !== 'home' || !current;
  $('detail-tools').hidden = view !== 'detail';
  $('recent').hidden = !!current || !history.length;
}
let view = 'home', previous = 'home', generation = 0, connected = false;
let listRequest = 0, detailRequest = 0;

function navigate(page) {
  detailRequest++;
  notice();
  if (page === 'detail') previous = view;
  positions[view] = main.scrollTop;
  view = page;
  for (const s of document.querySelectorAll('main > section')) s.hidden = s.id !== page;
  main.scrollTop = page === 'detail' ? 0 : positions[page] || 0;
  syncActions();
  $('name').textContent = ({
    home: 'PersonOS', archive: t('panelHistory'), preferences: t('panelSettingsTitle'),
    activity: t('panelLog'), detail: t('panelDetails')
  })[page];
  $('brand').hidden = page !== 'home';
  $('name').hidden = page === 'home';
  $('back').hidden = page === 'home';
  $('refresh').hidden = page !== 'home';
  $('history').hidden = page === 'archive';
  $('screen').hidden = page !== 'home';
  $('settings').hidden = page === 'preferences';
  $('log').hidden = page === 'activity';
}

function state(label, style = '') {
  $('status').textContent = label;
  $('status').className = 'dim ' + style;
}

async function connect() {
  connecting = true;
  updateButton();
  try {
    const info = await call('ping');
    connected = info.enabled !== false;
    state(connected ? t('panelConnected') : t('panelPaused'), connected ? 'good' : 'bad');
    if (!connected) notice(t('panelPausedHelp'));
  } catch (error) {
    connected = false;
    state(t('panelDisconnected'), 'bad');
    notice(error.message);
  }
  connecting = false;
  updateButton();
}

function updateButton() {
  const button = $('save');
  button.disabled = !current || busy || reading || capturing || connecting;
  for (const key of ['note','tags','offline','quote','screen','full','refresh']) $(key).disabled = busy || (reading && ['quote', 'screen', 'full'].includes(key));
  for (const [key, field] of Object.entries(editors)) {
    $(key).classList.toggle('filled', !!$(field).value.trim());
  }
  button.classList.toggle('done', !!savedId);
  const action = busy ? t('panelSaving') : savedId ? t('panelSaved') : connecting ? t('panelWaiting')
    : connected ? t('panelSave') : t('panelReconnect');
  button.title = savedId ? t('panelViewInApp') : t('panelShortcut', action);
  button.setAttribute('aria-label', savedId ? t('panelSavedView') : action);
  button.replaceChildren(icon(savedId ? 'check' : 'save'), action);
  if (connected && !busy && !savedId) button.append(node('kbd', '⌘↵'));
}

function byline(article) {
  if (!article) return '';
  return [article.author, article.published?.match(/^\d{4}-\d\d-\d\d/)?.[0]].filter(Boolean).join('  ·  ');
}

function hint(text) {
  $('hint').textContent = text;
  $('hint').hidden = !text;
}

function previewCount(thread, article, text, images) {
  if (mode === 'screen') return t('panelVisibleArea');
  if (thread) {
    const n = current.messages.length;
    return n === 1 ? t('panelOneMessage') : t('panelMessages', String(n));
  }
  const n = article ? current.characters : text.length;
  const count = n?.toLocaleString(language);
  const chars = article
    ? n && (n === 1 ? t('panelOneArticleChar') : t('panelArticleChars', count))
    : n === 1 ? t('panelOneChar') : t('panelChars', count);
  const photos = images === 1 ? t('panelOneImage') : images && t('panelImages', String(images));
  return [chars, photos].filter(Boolean).join(' · ');
}

// Translate only the generated heading. Captions and the stored text stay intact.
function momentForDisplay(value) {
  return value.replace(/^视频此刻(?= · \d{2,}:\d\d:\d\d(?:\n|$))/, t('panelVideo'));
}

function updatePreview() {
  const thread = current.messages.length && mode === 'full';
  const article = mode === 'full' && current.article;
  const pictures = article?.images || [];
  const preview = $('preview');
  const text = mode === 'quote' ? current.quote.text : current.text;
  const body = mode === 'full' && current.moment ? text.slice(current.moment.length).trimStart() : text;
  $('title').textContent = current.title;
  $('count').textContent = previewCount(thread, article, text, pictures.length);
  $('byline').textContent = byline(article);
  $('byline').hidden = !$('byline').textContent;
  $('moment').hidden = !current.moment || mode !== 'full';
  $('moment').textContent = momentForDisplay(current.moment || '');
  $('screen-preview').hidden = mode !== 'screen';
  $('selection').hidden = !current.quote || mode === 'screen';
  $('quote').checked = mode === 'quote';
  $('full').hidden = mode !== 'screen';
  preview.hidden = mode === 'screen';
  preview.classList.remove('clip-body');
  previews?.stop();
  preview.replaceChildren();
  if (thread) {
    for (const message of current.messages) {
      const turn = node('div', '', 'turn');
      const role = message.role === '我' ? displayText(message.role) : message.role;
      turn.append(node('strong', role), message.text);
      preview.append(turn);
    }
  } else if (article) {
    previews = previewLoader();
    clipReader.render(preview, body, pictures, previews.load);
  } else if (mode !== 'screen') {
    preview.textContent = body || (current.moment ? '' : t('panelNoText'));
  }
  positions.home = 0;
  if (view === 'home') main.scrollTop = 0;
  syncActions();
  if (!savedId) hint(mode === 'screen' ? t('panelVisibleOnly') : current.degraded && mode === 'full'
    ? t('panelPlainOnly') : '');
  updateButton();
}

function chooseMode(next) {
  generation++;
  reading = false;
  $('loading').hidden = true;
  capturing = false;
  mode = next;
  savedId = null;
  updatePreview();
}

async function read() {
  if (busy) return;
  const seq = ++generation;
  capturing = false;
  const old = current;
  reading = true;
  updateButton();
  notice();
  try {
    const page = await call('read', { target });
    if (seq !== generation) return;
    if (!old || old.url !== page.url || old.tabId !== page.tabId) {
      editField();
      $('note').value = '';
      $('tags').value = '';
    }
    current = page;
    screenshot = null;
    $('screen-preview').removeAttribute('src');
    $('site').textContent = page.article?.site || page.source || new URL(page.url).hostname;
    $('site').title = page.url;
    $('blocked').hidden = true;
    $('compose').hidden = false;
    chooseMode('full');
  } catch (error) {
    if (seq !== generation) return;
    current = null;
    $('note').value = $('tags').value = '';
    $('compose').hidden = true;
    $('blocked').hidden = false;
    $('reason').textContent = error.message;
    syncActions();
  } finally {
    if (seq === generation) {
      reading = false;
      $('loading').hidden = true;
      updateButton();
    }
  }
}

async function capture() {
  if (!current || busy) return;
  const page = current;
  const seq = ++generation;
  capturing = true;
  updateButton();
  try {
    notice();
    const result = await call('screen', { target: { ...target, tabId: page.tabId, url: page.url } });
    if (page !== current || seq !== generation) return;
    screenshot = result;
    $('screen-preview').src = screenshot;
    chooseMode('screen');
  } catch (error) {
    if (seq === generation) notice(error.message);
  } finally {
    if (seq === generation) { capturing = false; updateButton(); }
  }
}

async function save() {
  if (busy || reading || capturing || !current) return;
  if (savedId) return openMac(savedId);
  notice();
  if (!connected) {
    await connect();
    if (connected) await loadHistory();
    return;
  }
  const page = current;
  const kind = mode === 'quote' ? 'highlight' : mode === 'screen' ? 'screenshot'
    : page.messages.length ? 'conversation' : 'page';
  const fields = {
    id: (kind === 'page' && page.moment ? 'video-' : '') + crypto.randomUUID(), kind,
    source: page.source || new URL(page.url).hostname, title: page.title,
    url: page.url, note: $('note').value.trim(), tags: splitTags($('tags').value),
    text: mode === 'quote' ? page.quote.text : mode === 'screen' ? '' : page.text
  };
  if (fields.tags.length > 20 || fields.tags.some(x => x.length > 60))
    return notice(t('panelTagLimit'));
  if (kind === 'conversation') fields.messages = page.messages;
  if (kind === 'page' && page.article) fields.article = page.article;
  if (mode === 'screen') fields.image = screenshot;
  if (mode === 'quote') fields.anchor = page.quote.anchor;
  editField();
  busy = true;
  updateButton();
  const count = fields.article?.images.length || 0;
  let offline = count > 0 && $('offline').checked;
  let temporary = [];
  try {
    if (offline) {
      const granted = await chrome.permissions.getAll();
      const origins = imageOrigins(fields.article, page.url).filter(origin =>
        !granted.origins.includes(origin) && !granted.origins.includes('<all_urls>'));
      if (origins.length) {
        hint(t('panelImagePermission'));
        if (await chrome.permissions.request({origins}).catch(() => false)) temporary = origins;
        else offline = false;
      }
    }
    if (count) hint(offline
      ? count === 1 ? t('panelSavingOneImage') : t('panelSavingImages', String(count))
      : t('panelSavingLinks'));
    const result = await call('save', { fields, offline, temporary, tabId: page.tabId });
    savedId = result.id;
    if (count) {
      const saved = result.offline;
      hint(saved === count ? savedImages(count)
        : t('panelPartialImages', [String(saved), String(count - saved)]));
    }
    if (view === 'archive') await loadHistory();
  } catch (error) {
    hint('');
    await connect();
    notice(error.message);
  } finally {
    busy = false;
    updateButton();
  }
}
function savedImages(count) {
  return count === 1 ? t('panelSavedOneImage') : t('panelSavedImages', String(count));
}
const date = ms => ms ? new Date(ms).toLocaleString(language, {
  month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit'
}) : '';
function sourceLabel(item) {
  const fixed = (item.kind === 'bookmark' && item.source === '浏览器书签') ||
    (item.kind === 'page' && item.source === '浏览器访问');
  const source = fixed ? displayText(item.source) : item.source;
  return [source, labels[displayKind(item)]].filter(Boolean).join(' · ');
}
function row(item) {
  const entry = node('button', '', 'row');
  const thumb = node('span', '', 'thumb');
  thumb.append(icon(({ highlight: 'pen', screenshot: 'screen', bookmark: 'save' })[item.kind] || displayKind(item)));
  const meta = node('span', '', 'meta');
  meta.append(node('span', item.title || item.url), node('span', sourceLabel(item) + '  ' + date(item.updatedAt), 'dim'));
  entry.append(thumb, meta);
  entry.onclick = () => showItem(item);
  return entry;
}
function renderHistory() {
  const items = filterHistory(history, $('query').value, $('filter').value);
  syncActions();
  $('results').textContent = items.length === history.length
    ? t('panelRecentCount', String(items.length)) : t('panelFoundCount', String(items.length));
  $('items').replaceChildren(...items.map(row));
  $('recent-list').replaceChildren(...history.slice(0, 4).map(row));
  if (!items.length) $('items').append(node('p', history.length ? t('panelNoMatches') : t('panelNoClips')));
}
async function loadHistory() {
  const seq = ++listRequest;
  // Do not leave an old search result clickable while the native list is in flight.
  history = [];
  $('items').replaceChildren();
  $('recent').hidden = true;
  $('results').textContent = t('panelLoading');
  try {
    const result = connected ? await call('list') : null;
    if (seq !== listRequest) return;
    history = result?.items || [];
  } catch (error) {
    if (seq !== listRequest) return;
    notice(error.message);
  }
  renderHistory();
}
async function showItem(item) {
  const seq = ++detailRequest;
  try {
    const data = (await call('get', { id: item.id })).item;
    if (seq !== detailRequest) return;
    navigate('detail');
    $('date').textContent = date(data.updatedAt);
    $('detail-title').textContent = data.title;
    $('detail-site').textContent = data.article?.site || sourceLabel(data);
    $('detail-note').textContent = data.note;
    $('detail-note').hidden = !data.note;
    $('detail-tags').textContent = (data.tags || []).map(t => '#' + t).join('  ');
    $('body').classList.remove('clip-body');
    const info = data.article;
    const photos = info?.count ? (info.offline === info.count ? savedImages(info.count)
      : t('panelOfflineCount', [String(info.offline), String(info.count)])) : '';
    $('detail-byline').textContent = [byline(info), photos].filter(Boolean).join(' · ');
    const text = displayKind(data) === 'video' ? momentForDisplay(data.text || '') : data.text;
    if (data.article) clipReader.render($('body'), text);
    else $('body').textContent = data.kind === 'screenshot' ? t('panelScreenshotSaved') : text || data.url;
    if (data.attachmentError) notice(t('panelAttachmentError'));
    $('open-item').onclick = () => openMac(data.id);
  } catch (error) { if (seq === detailRequest) notice(error.message); }
}
async function openMac(id) {
  try { await call('open', { id }); }
  catch (error) { notice(error.message); }
}

async function preferences() {
  navigate('preferences');
  try {
    const settings = await call('settings');
    $('providers').replaceChildren();
    $('bookmark-setting').replaceChildren();
    for (const site of [...Object.keys(sites), 'bookmarks']) {
      const bookmark = site === 'bookmarks';
      const label = node('label', bookmark ? t('panelAutoBookmarks') : site, 'option');
      const toggle = document.createElement('input');
      toggle.type = 'checkbox';
      toggle.setAttribute('role', 'switch');
      toggle.checked = !!settings[site];
      toggle.onchange = async () => {
        const enabled = toggle.checked;
        toggle.disabled = true;
        notice();
        try {
          const permission = bookmark ? { permissions: ['bookmarks'] } : { origins: sites[site] };
          if (enabled && !await chrome.permissions.request(permission))
            throw new Error(t('panelPermissionDenied'));
          const result = await call('configure', { site, enabled });
          if (result?.warning) notice(displayError(result.warning));
        } catch (error) {
          toggle.checked = !enabled;
          notice(error.message);
        } finally { toggle.disabled = false; }
      };
      label.append(toggle);
      $(bookmark ? 'bookmark-setting' : 'providers').append(label);
    }
  } catch (error) { notice(error.message); }
}

async function activity() {
  navigate('activity');
  const { log = [] } = await chrome.storage.local.get('log');
  $('logs').replaceChildren(...log.map(event => {
    const line = node('div', '', 'line record');
    const text = node('div', sourceLabel(event));
    text.append(node('div', date(event.at), 'dim'));
    const status = event.protectedHistory ? t('panelKeptOriginal')
      : event.ok ? t('panelLogSaved') : t('panelLogFailed');
    line.append(text, node('span', status, event.ok ? 'good' : 'bad'));
    return line;
  }));
  if (!log.length) $('logs').append(node('p', t('panelNoLog')));
}

$('brand').onclick = $('open').onclick = () => openMac();
$('settings').onclick = preferences;
$('log').onclick = activity;
$('history').onclick = $('all').onclick = async () => {
  $('query').value = $('filter').value = '';
  positions.archive = 0;
  navigate('archive');
  $('query').focus();
  await loadHistory();
};
$('back').onclick = () => navigate(view === 'detail' ? previous : 'home');
$('refresh').onclick = async () => {
  await read();
  if (!connected) await connect();
  if (!current) await loadHistory();
};
for (const [button, field] of Object.entries(editors)) {
  $(button).onclick = () => editField($(field).hidden ? field : null);
}
document.addEventListener('keydown', event => {
  if (view !== 'home' || $('options').matches(':popover-open') || document.querySelector('dialog[open]')) return;
  if (event.key === 'Enter' && (event.metaKey || event.ctrlKey) && !event.repeat && !event.isComposing) {
    event.preventDefault();
    $('save').click();
  }
  if (event.key === 'Escape') {
    const active = Object.keys(editors).find(key => !$(editors[key]).hidden);
    if (active) {
      event.preventDefault();
      editField();
      $(active).focus();
    }
  }
});
$('query').oninput = $('filter').onchange = renderHistory;
$('offline').onchange = $('note').oninput = $('tags').oninput = () => { if (savedId) hint(''); savedId = null; updateButton(); };
$('quote').onchange = () => chooseMode($('quote').checked ? 'quote' : 'full');
$('full').onclick = () => chooseMode('full');
$('screen').onclick = capture;
$('options').addEventListener('click', event => {
  if (event.target.closest('button')) $('options').hidePopover();
});
$('options').addEventListener('beforetoggle', () => {
  $('screen').hidden = !current || view !== 'home' || !chrome.tabs.captureVisibleTab;
  $('image-option').hidden = view !== 'home' || mode !== 'full' ||
    !current?.article?.images.some(pic => pic.url?.startsWith('https://'));
});
$('save').onclick = save;
async function refreshPage() {
  if (view !== 'home') return;
  await read();
  if (!current && !history.length) await loadHistory();
}
chrome.runtime.onMessage.addListener(msg => {
  if (msg.op === 'refresh' && msg.windowId === target.windowId) {
    navigate('home');
    read();
  }
});
chrome.tabs.onActivated.addListener(tab => {
  if (tab.windowId === target.windowId) refreshPage();
});
chrome.tabs.onUpdated.addListener((id, changes, tab) => {
  if (tab.active && tab.windowId === target.windowId && changes.status === 'complete') refreshPage();
});
chrome.storage.onChanged.addListener((changes, area) => {
  if (area !== 'local' || !changes.log) return;
  if (view === 'activity') activity();
  if (changes.log.newValue?.[0]?.ok && !busy) {
    if (!current || view === 'archive') loadHistory();
    if (view === 'home' && current?.source && mode === 'full' &&
        !$('note').value && !$('tags').value && !savedId) read();
  }
});
navigate('home');
await Promise.all([read(), connect()]);
if (!current) await loadHistory();
