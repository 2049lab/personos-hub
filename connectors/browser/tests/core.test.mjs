import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { archiveImages, imageOrigins } from '../images.mjs';
const locale = async name => JSON.parse(await readFile(new URL('../_locales/' + name + '/messages.json', import.meta.url)));
const en = await locale('en');
globalThis.chrome = {i18n:{getMessage(key) { return en[key].message; }}};
const { safeURL, sourceFor, isThread, splitTags, digest, filterHistory, checkSize } = await import('../core.mjs');

test('both locales cover the same messages and preserve native wire roles', async () => {
  const zh = await locale('zh_CN');
  assert.deepEqual(Object.keys(zh).sort(), Object.keys(en).sort());
  for (const [key, value] of Object.entries(en)) {
    assert.ok(value.message && zh[key].message, key);
    assert.deepEqual(Object.keys(value.placeholders || {}), Object.keys(zh[key].placeholders || {}), key);
  }
  const {displayText, displayError} = await import('../i18n.mjs');
  assert.equal(displayText('我'), 'You');
  assert.equal(displayError('浏览器连接已暂停'), en.hostPaused.message);
  assert.equal(displayError('找不到未公开的本机项目'), en.hostFailure.message);
});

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
test('preview and development identities, bilingual manifest and minimal access', async () => {
  const mf = JSON.parse(await readFile(new URL('../manifest.json', import.meta.url), 'utf8'));
  const id = createHash('sha256').update(Buffer.from(mf.key,'base64')).digest('hex').slice(0,32)
    .replace(/./g, c => String.fromCharCode(parseInt(c,16) + 97));
  assert.equal(id, 'fmiijgjgdlcnhfclofbhpmamhhjegbdn');
  assert.deepEqual(mf.permissions.sort(), ['activeTab', 'nativeMessaging', 'scripting', 'sidePanel', 'storage']);
  const key = await readFile(new URL('../preview-public-key.txt', import.meta.url), 'utf8');
  const preview = createHash('sha256').update(Buffer.from(key, 'base64')).digest('hex').slice(0, 32)
    .replace(/./g, c => String.fromCharCode(parseInt(c, 16) + 97));
  assert.equal(preview, 'kcfaekcoilogeijnbcdoimegpgaapcip');
  assert.equal(mf.default_locale, 'en');
  assert.equal(mf.version, '0.5.3');
  assert.deepEqual(mf.optional_permissions, ['bookmarks']);
  const worker = await readFile(new URL('../worker.js', import.meta.url), 'utf8');
  assert.doesNotMatch(worker, /webRequest|visit-worker|createVisitTracker/);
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
