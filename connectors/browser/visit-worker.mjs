// Shared grants belong to all active features. Revoking a temporary image
// permission must not turn off a site the user also enabled for visits or chat.
import { sites } from './core.mjs';
import { currentVisit, visitHosts, visitPermission, visitRecord, visitTracker } from './visits.mjs';

const key = 'visitAccess';
const scriptId = site => 'personos-' + site.toLowerCase();
const warning = '访问记录已关闭。浏览器仍保留部分权限，可在扩展管理中检查。';

export async function unusedOrigins(origins) {
  const stored = await chrome.storage.local.get([key, ...Object.keys(sites).map(scriptId)]);
  const used = new Set(visitPermission(stored[key]?.hosts || []).origins);
  for (const site of Object.keys(sites)) {
    if (stored[scriptId(site)]) for (const origin of sites[site]) used.add(origin);
  }
  return origins.filter(origin => !used.has(origin));
}

export function visitWorker(save) {
  const filter = {urls:['https://*/*'], types:['main_frame']};
  const tracker = visitTracker(capture);
  const bindings = [
    ['onBeforeRequest', tracker.start], ['onCompleted', tracker.finish],
    ['onErrorOccurred', tracker.cancel]
  ];
  function listen(enabled) {
    if (!enabled) tracker.clear();
    for (const [name, callback] of bindings) {
      const event = chrome.webRequest?.[name];
      if (!event) continue;
      if (enabled && !event.hasListener(callback)) event.addListener(callback, filter);
      if (!enabled && event.hasListener(callback)) event.removeListener(callback);
    }
  }
  async function access() {
    const state = (await chrome.storage.local.get(key))[key];
    if (!state?.hosts?.length || !Number.isFinite(state.since)) return;
    const hosts = visitHosts(state.hosts.join('\n'));
    if (chrome.webRequest && await chrome.permissions.contains(visitPermission(hosts)))
      return {hosts, since:state.since};
  }
  async function stop() {
    listen(false);
    const state = (await chrome.storage.local.get(key))[key];
    await chrome.storage.local.remove(key);
    if (!state) return;
    try {
      const grants = visitPermission(state.hosts);
      grants.origins = await unusedOrigins(grants.origins);
      if (!await chrome.permissions.remove(grants)) return {warning};
    } catch { return {warning}; }
  }
  function configure(enabled, input) {
    return navigator.locks.request(key, async () => {
      if (!enabled) return stop();
      const hosts = visitHosts(input);
      if (await access()) throw new Error('请先关闭访问记录再修改站点');
      if (!chrome.webRequest || !await chrome.permissions.contains(visitPermission(hosts)))
        throw new Error('浏览器不支持或尚未授予访问权限');
      listen(true);
      await chrome.storage.local.set({[key]:{hosts, since:Date.now()}});
    });
  }
  async function capture(entry, event) {
    try {
      const state = await access();
      if (!state?.hosts.includes(entry.host) || entry.start <= state.since) return;
      const fields = await visitRecord(entry.host, entry.start);
      await navigator.locks.request('visitSave', async () => {
        const {recentVisits = []} = await chrome.storage.session.get('recentVisits');
        if (recentVisits.includes(fields.id)) return;
        // The browser may report completion just before it commits the tab URL.
        let tab = await chrome.tabs.get(entry.tab);
        if (!currentVisit(tab, event)) {
          await new Promise(resolve => setTimeout(resolve, 100));
          tab = await chrome.tabs.get(entry.tab);
        }
        if (!currentVisit(tab, event)) return;
        const window = await chrome.windows.get(tab.windowId);
        if (!window.focused || window.incognito || window.type !== 'normal') return;
        const latest = await access();
        if (state.since !== latest?.since || !latest.hosts.includes(entry.host)) return;
        await save(fields);
        await chrome.storage.session.set({recentVisits:[fields.id, ...recentVisits.slice(0, 39)]});
      });
    } catch { /* A closed tab, revoked grant or paused bridge must not queue a URL. */ }
  }
  async function restore() {
    return navigator.locks.request(key, async () => {
      if (await access()) listen(true);
      else await stop();
    });
  }

  // Service worker event bindings must exist synchronously when Chrome wakes it.
  if (chrome.webRequest) listen(true);
  chrome.permissions.onRemoved.addListener(change => {
    if (change.permissions?.includes('webRequest') || change.origins?.length)
      restore().catch(() => listen(false));
  });
  chrome.runtime.onStartup.addListener(restore);
  chrome.runtime.onInstalled.addListener(restore);
  return {
    configure,
    settings: async () => (await access())?.hosts || []
  };
}
