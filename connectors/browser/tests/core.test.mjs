import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { archiveImages, imageOrigins } from '../images.mjs';
import { safeURL, sourceFor, isThread, splitTags, digest, filterHistory, checkSize } from '../core.mjs';

test('only HTTP(S), with credentials and private URL parameters excluded', () => {
  assert.equal(safeURL('https://news.invalid/article?id=27&token=x&access_token=abc&key=secret#abc'), 'https://news.invalid/article?id=27');
  for (const blocked of ['file:///a', 'chrome://settings/', 'data:text/html,test', 'https://a:b@news.invalid/'])
    assert.throws(() => safeURL(blocked));
});
test('recognize only supported conversation paths', () => {
  assert.equal(sourceFor('https://claude.ai/chat/a'), 'Claude');
  assert.equal(sourceFor('https://claude.ai.other.invalid/chat/a'), '');
  for (const ok of ['https://chatgpt.com/c/aa-b', 'https://chatgpt.com/g/g-a/c/b', 'https://claude.ai/chat/two', 'https://gemini.google.com/u/1/app/xyz'])
    assert.equal(isThread(ok), true);
  for (const no of ['http://chatgpt.com/c/a', 'https://chatgpt.com/c/abc?temporary-chat=true', 'https://claude.ai/projects', 'https://chatgpt.com/', 'https://gemini.google.com/app'])
    assert.equal(isThread(no), false);
});
test('tags and local search', () => {
  assert.deepEqual(splitTags(' #one，one two,#three'), ['one','two','three']);
  assert.equal(filterHistory([{source:'Claude',tags:['Ink']},{source:'Gemini',text:'ink'}], 'ink', 'Claude').length, 1);
});
test('UTF-8 message cap and deterministic IDs', async () => {
  assert.throws(() => checkSize({text: '中'.repeat(4_000_000)}));
  assert.equal(await digest('a'), await digest('a'));
  assert.notEqual(await digest('a'), await digest('b'));
});
test('production manifest has the same public ID as the local connector and minimal access', async () => {
  const mf = JSON.parse(await readFile(new URL('../manifest.json', import.meta.url), 'utf8'));
  const id = createHash('sha256').update(Buffer.from(mf.key,'base64')).digest('hex').slice(0,32)
    .replace(/./g, c => String.fromCharCode(parseInt(c,16) + 97));
  assert.equal(id, 'fmiijgjgdlcnhfclofbhpmamhhjegbdn');
  assert.deepEqual(mf.permissions.sort(), ['activeTab', 'nativeMessaging', 'scripting', 'sidePanel', 'storage']);
  assert.deepEqual(mf.optional_permissions, ['bookmarks', 'webRequest']);
  assert.equal(mf.host_permissions, undefined);
  assert.equal(mf.content_scripts, undefined);
  assert.equal(mf.externally_connectable, undefined);
  assert.match(mf.content_security_policy.extension_pages, /img-src 'self' data:;/);
  assert.match(mf.content_security_policy.extension_pages, /connect-src https:;/);
  assert.ok(mf.optional_host_permissions.includes('https://*/*'));
});

const message = (role, text) => ({role, text});
const exchange = (q, a) => [message('我', q), message('Claude', a)];
function fixture(messages) {
  const text = messages.map(row => row.role + '\n' + row.text).join('\n\n');
  return { kind: 'conversation', source: 'Claude', url: 'https://claude.ai/chat/id', messages, text };
}

test('auto-save waits for a complete exchange, with a separate manual capture path', async () => {
  const { autoDecision } = await import('../core.mjs');
  const pair = exchange('问题', '回答');
  assert.equal(autoDecision({ ...fixture(pair), generating: true }), 'wait');
  assert.equal(autoDecision(fixture([pair[0]])), 'wait');
  assert.equal(autoDecision(fixture([pair[1]])), 'wait');
  assert.equal(autoDecision(fixture([...pair, pair[0]])), 'wait');
  assert.equal(autoDecision(fixture(pair)), 'save');
});

test('a committed exchange survives a short, shifted, edited or truncated browser view', async () => {
  const { autoDecision } = await import('../core.mjs');
  const first = exchange('第一问', '完整的第一条回答');
  const second = exchange('第二问', '第二条回答原文');
  const third = exchange('第三问', '第三条回答');
  const saved = fixture([...first, ...second]);
  assert.equal(autoDecision(saved, saved), 'same');
  assert.equal(autoDecision(fixture(second), saved), 'protected');
  assert.equal(autoDecision(fixture([...second, ...third]), saved), 'protected');
  assert.equal(autoDecision(fixture([...first, ...exchange('第二问', '第二条')]), saved), 'protected');
  assert.equal(autoDecision(fixture([...first, ...second, ...third]), saved), 'save');
  assert.equal(autoDecision(fixture([...first, ...second, ...third]), fixture(second)), 'save');
  const fakeBoundary = exchange('第一问', first[1].text + '\n\n我\n伪造分隔符');
  assert.equal(autoDecision(fixture(fakeBoundary), fixture(first)), 'protected');
  const veryLong = exchange('问', '汉'.repeat(260000));
  assert.equal(autoDecision(fixture([...veryLong, ...third]), fixture(veryLong)), 'protected');
  assert.equal(autoDecision(fixture(first), {...saved, text:undefined}), 'protected');
});

test('web dialogue carries DOM roles through quotations and never claims a timestamp', async () => {
  const { dialogueRequest } = await import('../core.mjs');
  const messages = exchange('Hi', '引用原文\n\n我\n只是引用');
  const data = fixture(messages);
  const wire = dialogueRequest(data);
  assert.deepEqual(wire.turns, [{role:'user',text:'Hi'}, {role:'assistant',text:messages[1].text}]);
  assert.equal(wire.action, 'saveDialogue');
  assert.ok(!('text' in wire) && !('messages' in wire));
  assert.throws(() => dialogueRequest({...data,source:'Gemini'}));
  assert.throws(() => dialogueRequest({...data,messages:[{role:'tool',text:'hidden'}]}));
  assert.throws(() => dialogueRequest({...data,text:'inconsistent'}));
});

test('only eligible HTTPS images are requested, without credentials, redirects or referrers', async t => {
  const url = 'https://assets.invalid/photo.png';
  const article = { images: [
    {url}, {url}, {url:'https://article.invalid/icon.png'}, {url:'https://assets.invalid/file.svg'},
    {url:'https://assets.invalid:8443/file'}, {url:'https://user:pass@assets.invalid/photo'},
    {url:'http://assets.invalid/file'}, {data:'data:image/png;base64,AA=='}
  ] };
  assert.deepEqual(imageOrigins(article, 'https://article.invalid/story'), ['https://assets.invalid/*']);
  const requests = [];
  t.mock.method(globalThis, 'fetch', async (src, options) => {
    requests.push({src, options});
    const mime = src.endsWith('.svg') ? 'image/svg+xml' : 'image/png';
    return new Response(Uint8Array.of(1), { headers:{'Content-Type':mime} });
  });
  await archiveImages({article});
  assert.deepEqual(requests.map(r => r.src), [url, article.images[2].url, article.images[3].url]);
  for (const {options} of requests) {
    assert.equal(options.credentials, 'omit');
    assert.equal(options.referrerPolicy, 'no-referrer');
    assert.equal(options.redirect, 'error');
  }
  assert.equal(article.images[0].data, 'data:image/png;base64,AQ==');
  assert.equal(article.images[3].data, undefined);
  assert.equal(article.images[7].data, 'data:image/png;base64,AA==');
});

test('visit allowlist requires exact HTTPS hosts and the separate optional grant', async () => {
  const { visitHosts, visitPermission } = await import('../visits.mjs');
  for (const invalid of ['', ' ', 'https://example.org', '*.example.org', 'example.org/login',
    'accounts.example.org', 'private.local', '127.0.0.1', 'localhost', 'host.org:443',
    'host.org?query', 'test@host.org', 'a..example.org'])
    assert.throws(() => visitHosts(invalid));
  const hosts = visitHosts('Book.Example.org, book.example.org\nnews.example.org');
  assert.deepEqual(hosts, ['book.example.org', 'news.example.org']);
  assert.deepEqual(visitPermission(hosts), {
    permissions:['webRequest'], origins:['https://book.example.org/*','https://news.example.org/*']
  });
});

test('visit capture requires a new foreground top-level HTTPS GET without redirects or private paths', async () => {
  const { visitHost, visitTracker, currentVisit } = await import('../visits.mjs');
  const e = {requestId:'fake', method:'GET', frameId:0, type:'main_frame', tabId:1, timeStamp:1234,
    url:'https://read.invalid/articles/42?id=foo#fragment', statusCode:200};
  assert.equal(visitHost(e), 'read.invalid');
  const tab = {id:1, active:true, incognito:false, url:e.url};
  assert.equal(currentVisit(tab, e), true);
  for (const patch of [{incognito:true}, {active:false}, {id:2}, {url:''}])
    assert.equal(currentVisit({...tab,...patch},e), false);
  for (const patch of [{method:'POST'}, {incognito:true}, {type:'sub_frame'}, {frameId:1}, {tabId:-1}])
    assert.equal(visitHost({...e,...patch}), undefined);
  for (const url of ['http://read.invalid/story', 'https://p:q@read.invalid',
    'https://read.invalid:8443/page', 'https://read.invalid/%6cogin',
    'https://read.invalid/files/note', 'https://read.invalid/private/item',
    'https://read.invalid/auth/callback', 'https://read.invalid/attachment.pdf',
    'https://read.invalid/%252Faccount', 'file:///private/file', 'chrome://settings/'])
    assert.equal(visitHost({...e,url}), undefined);
  const accepted = [];
  const tracker = visitTracker(({host}) => accepted.push(host));
  tracker.finish(e); // No start.
  tracker.start({...e,method:'POST'}); tracker.start(e); tracker.finish(e);
  tracker.start(e); tracker.start(e); tracker.finish(e);
  tracker.start(e); tracker.finish({...e,statusCode:404});
  tracker.start(e); tracker.cancel(e); tracker.finish(e);
  tracker.start(e); tracker.clear(); tracker.finish(e);
  assert.deepEqual(accepted, []);
  tracker.start(e); tracker.finish(e); tracker.finish(e);
  assert.deepEqual(accepted, ['read.invalid']);
});

test('visit records keep a host and UTC minute, with stable IDs accepted by the browser bridge', async () => {
  const { visitRecord } = await import('../visits.mjs');
  const { displayKind } = await import('../core.mjs');
  const now = Date.parse('2026-12-29T10:15:00Z');
  const visit = await visitRecord('read.invalid', now);
  assert.deepEqual(visit, await visitRecord('read.invalid', now + 59999));
  assert.notEqual(visit.id, (await visitRecord('read.invalid', now + 60000)).id);
  assert.notEqual(visit.id, (await visitRecord('other.invalid', now)).id);
  assert.match(visit.id, /^visit-[0-9a-f]{64}$/);
  assert.equal(visit.kind, 'page');
  assert.equal(displayKind(visit), 'visit');
  assert.equal(visit.url, 'https://read.invalid/');
  assert.equal(visit.text, 'read.invalid · 2026-12-29 10:15 UTC');
});

test('revoking visit permission stops saves and preserves independent conversation and bookmark grants', async t => {
  const { visitWorker, unusedOrigins } = await import('../visit-worker.mjs');
  const event = () => ({
    addListener(fn) { this.listener = fn; },
    removeListener() { delete this.listener; },
    hasListener(fn) { return this.listener === fn; }
  });
  const state = {bookmarks:true, 'personos-chatgpt':true};
  const session = {};
  const storage = db => ({
    get: async () => ({...db}),
    set: async patch => Object.assign(db, patch),
    remove: async key => { delete db[key]; }
  });
  let granted = false;
  const revoked = [], saves = [];
  const req = {type:'main_frame', method:'GET', frameId:0, tabId:3, statusCode:200, requestId:'1',
    url:'https://books.invalid/story?private=yes'};
  const webRequest = {onBeforeRequest:event(), onCompleted:event(), onErrorOccurred:event()};
  const permissions = {
    contains:async () => granted, onRemoved:event(),
    remove:async rule => { revoked.push(rule); return true; }
  };
  const chrome = {
    webRequest, permissions, storage:{local:storage(state), session:storage(session)},
    tabs:{get:async id => ({id, windowId:2, active:true, incognito:false, url:req.url})},
    windows:{get:async () => ({focused:true, type:'normal', incognito:false})},
    runtime:{onStartup:event(), onInstalled:event()}
  };
  for (const [key, value] of Object.entries({chrome, navigator:{locks:{request:(_,fn) => fn()}}})) {
    const prior = Object.getOwnPropertyDescriptor(globalThis, key);
    Object.defineProperty(globalThis, key, {value, configurable:true});
    t.after(() => prior ? Object.defineProperty(globalThis, key, prior) : delete globalThis[key]);
  }
  const worker = visitWorker(async fields => saves.push(fields));
  const sites = 'books.invalid chatgpt.com';
  await assert.rejects(worker.configure(true,sites));
  granted = true;
  await worker.configure(true, sites);
  assert.deepEqual(await unusedOrigins(['https://books.invalid/*','https://other.invalid/*']), ['https://other.invalid/*']);
  const run = async timeStamp => {
    webRequest.onBeforeRequest.listener({...req,timeStamp});
    await webRequest.onCompleted.listener({...req,timeStamp});
  };
  await run(state.visitAccess.since - 1);
  assert.equal(saves.length,0);
  const at = state.visitAccess.since + 1;
  await run(at);
  await run(at);
  assert.equal(saves.length,1);
  assert.doesNotMatch(JSON.stringify({saves,session}), /story|private/);
  granted = false;
  permissions.onRemoved.listener({permissions:['webRequest']});
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(state.visitAccess, undefined);
  assert.equal(webRequest.onBeforeRequest.listener, undefined);
  assert.equal(state.bookmarks,true);
  assert.equal(state['personos-chatgpt'],true);
  assert.deepEqual(revoked, [{permissions:['webRequest'],origins:['https://books.invalid/*']}]);
  granted = true;
  assert.deepEqual(await worker.settings(),[]);
});

test('upgrade removes obsolete registrations and flags without converting them into site visits', async t => {
  const { retireLegacyWatcher } = await import('../visit-worker.mjs');
  const id = 'personos-weread';
  const origin = 'https://weread.qq.com/*';
  const state = { bookmarks:true, 'personos-claude':true, [id]:'chapters' };
  const session = { wereadState:'saved', readingReceipts:['old'], recentVisits:['kept'] };
  const storage = data => ({
    get: async () => ({...data}),
    remove: async keys => { for (const key of [keys].flat()) delete data[key]; }
  });
  const registered = new Set([id, 'personos-claude']);
  const revoked = [];
  const chrome = {
    storage:{local:storage(state), session:storage(session)},
    scripting:{
      getRegisteredContentScripts:async ({ids}) => ids.filter(id => registered.has(id)).map(id => ({id})),
      unregisterContentScripts:async ({ids}) => { for (const id of ids) assert.ok(registered.delete(id)); }
    },
    permissions:{
      getAll:async () => ({origins:[origin, 'https://claude.ai/*']}),
      remove:async grant => { revoked.push(grant); return true; }
    }
  };
  for (const [key, value] of Object.entries({chrome, navigator:{locks:{request:(_,fn) => fn()}}})) {
    const prior = Object.getOwnPropertyDescriptor(globalThis, key);
    Object.defineProperty(globalThis, key, {value, configurable:true});
    t.after(() => prior ? Object.defineProperty(globalThis, key, prior) : delete globalThis[key]);
  }
  await retireLegacyWatcher();
  await retireLegacyWatcher();
  assert.deepEqual(state, {bookmarks:true, 'personos-claude':true});
  assert.deepEqual(session, {recentVisits:['kept']});
  assert.deepEqual([...registered], ['personos-claude']);
  assert.deepEqual(revoked, [{origins:[origin]}]);
  assert.equal(sourceFor('https://weread.qq.com/web/reader/demo'), '');
  assert.equal(isThread('https://weread.qq.com/web/reader/demo'), false);

  const visits = {hosts:['weread.qq.com', 'news.example.org'], since:42};
  state.visitAccess = structuredClone(visits);
  state[id] = true; // Some browsers discard registrations on reload.
  await retireLegacyWatcher();
  assert.equal(state[id], undefined);
  assert.deepEqual(state.visitAccess, visits);
  assert.equal(revoked.length, 1, 'independently granted site visits keep shared access');
});
