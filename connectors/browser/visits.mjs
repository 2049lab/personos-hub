// Only new top-level HTTPS requests. HistoryItem lacks the method and tab
// needed to distinguish POSTs and private windows. Never open the history DB.
import { digest } from './core.mjs';

const hostPattern = /^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$/;
const privateHost = /(?:^|\.)(?:localhost|local|internal|lan|home|onion|auth|login|accounts?|passport|sso|wallet|bank|pay|mail)(?:\.|$)/;
const sensitive = /(?:^|[^a-z])(?:auth(?:entication|orize)?|oauth2?|signin|signup|signout|login|logout|sso|callback|sessions?|tokens?|password|passwd|reset|verify|verification|captcha|otp|accounts?|profile|settings|security|private|messages?|inbox|checkout|billing|payments?|pay|bank|wallet|orders?|admin|downloads?|uploads?|files?|attachments?|api)(?:[^a-z]|$)|登录|注册|密码|验证|支付|订单|账户|账号|隐私|下载|上传/i;

export function visitHosts(input) {
  if (typeof input !== 'string' || input.length > 2048) throw new Error('请填写站点域名');
  const hosts = [...new Set(input.toLowerCase().split(/[\s,，]+/).filter(Boolean))];
  if (!hosts.length || hosts.length > 20) throw new Error('请填写 1 至 20 个站点域名');
  if (hosts.some(host => host.length > 253 || !hostPattern.test(host) || privateHost.test(host)))
    throw new Error('仅填写普通站点的完整域名，不含协议、路径或通配符');
  return hosts;
}

export const visitPermission = hosts => ({
  permissions: ['webRequest'], origins: hosts.map(host => 'https://' + host + '/*')
});

export function visitHost(request) {
  if (request.method !== 'GET' || request.type !== 'main_frame' || request.frameId !== 0 ||
      !Number.isInteger(request.tabId) || request.tabId < 0 || request.incognito ||
      !Number.isFinite(request.timeStamp) || request.timeStamp <= 0) return;
  try {
    const url = new URL(request.url);
    if (url.protocol !== 'https:' || url.username || url.password || url.port) return;
    const path = decodeURIComponent(url.pathname).normalize('NFKC');
    if (sensitive.test(path) || /[%\\;@\x00-\x1f]|\.[a-z0-9]{1,10}(?:\/|$)/i.test(path)) return;
    return url.hostname;
  } catch { /* Malformed or ambiguously encoded URLs are skipped. */ }
}

export function currentVisit(tab, request) {
  return tab?.active === true && tab.incognito === false && tab.id === request.tabId &&
    !!tab.url && tab.url.split('#')[0] === request.url.split('#')[0];
}

export async function visitRecord(host, timestamp) {
  const minute = Math.floor(timestamp / 60000);
  const time = new Date(minute * 60000).toISOString().slice(0, 16).replace('T', ' ') + ' UTC';
  return {
    id: 'visit-' + await digest(host + '\n' + minute), kind: 'page', source: '浏览器访问',
    url: 'https://' + host + '/', title: host, text: host + ' · ' + time
  };
}

// Keep only request IDs and the minimum metadata until the request completes.
// A redirect retains the request ID, so a POST followed by a GET stays excluded.
export function visitTracker(capture) {
  const pending = new Map();
  return {
    start(event) {
      const host = visitHost(event);
      const entry = host && !pending.has(event.requestId)
        ? {host, tab: event.tabId, start: event.timeStamp} : null;
      pending.set(event.requestId, entry);
      if (pending.size > 128) pending.delete(pending.keys().next().value);
    },
    cancel(event) { pending.delete(event.requestId); },
    finish(event) {
      const entry = pending.get(event.requestId);
      pending.delete(event.requestId);
      if (!entry || event.statusCode !== 200 || entry.tab !== event.tabId ||
          entry.host !== visitHost(event) || event.timeStamp < entry.start) return;
      return capture(entry, event);
    },
    clear() { pending.clear(); }
  };
}
