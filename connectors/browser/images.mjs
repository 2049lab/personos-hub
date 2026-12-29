// Only an explicit manual save can request image origins. Never send cookies,
// referrers or follow redirects. Inline images have priority over remote copies.
function eligibleImage(url) {
  if (!url) return;
  try {
    const target = new URL(url);
    if (target.protocol === 'https:' && !target.port && !target.username && !target.password)
      return target;
  } catch { /* Unusable links stay in the article. */ }
}

export function imageOrigins(article, pageURL) {
  const origin = new URL(pageURL).origin;
  const origins = new Set();
  for (const {url} of article.images) {
    const target = eligibleImage(url);
    if (target && target.origin !== origin) origins.add(target.origin + '/*');
  }
  return [...origins];
}

async function raster(url, signal, limit) {
  const result = await fetch(url, {credentials:'omit', redirect:'error', referrerPolicy:'no-referrer', signal});
  const mime = result.headers.get('content-type')?.split(';')[0].trim().toLowerCase();
  if (!result.ok || !/^image\/(png|jpe?g|webp|gif|avif)$/.test(mime) ||
      Number(result.headers.get('content-length')) > limit) {
    await result.body?.cancel();
    return;
  }
  const reader = result.body.getReader(), parts = [];
  let size = 0;
  while (true) {
    const {value, done} = await reader.read();
    if (done) break;
    size += value.length;
    if (size > limit) { await reader.cancel(); return; }
    parts.push(value);
  }
  let binary = '';
  const bytes = new Uint8Array(await new Blob(parts).arrayBuffer());
  for (let i = 0; i < bytes.length; i += 16384)
    binary += String.fromCharCode(...bytes.subarray(i,i+16384));
  return 'data:' + mime + ';base64,' + btoa(binary);
}

// A host grant can make a direct <img> load carry site cookies even with
// crossorigin="anonymous". Use the same credentialless fetch for previews.
export function previewLoader() {
  let budget = 11_800_000;
  const entries = new WeakMap();
  const observer = new IntersectionObserver(records => {
    for (const {target, isIntersecting} of records) {
      if (!isIntersecting) continue;
      observer.unobserve(target);
      const {url, fallback} = entries.get(target);
      if (!eligibleImage(url) || budget < 200) { fallback(); continue; }
      raster(url, AbortSignal.timeout(7500), Math.floor(budget * .74)).then(data => {
        if (!data || data.length > budget) { fallback(); return; }
        budget -= data.length;
        target.src = data;
      }, fallback);
    }
  }, {rootMargin:'150px'});
  return {
    load(img, url, fallback) {
      entries.set(img, {url, fallback});
      observer.observe(img);
    },
    stop: () => observer.disconnect()
  };
}

export async function archiveImages(fields) {
  const images = fields.article.images;
  let budget = 11_800_000 - new TextEncoder().encode(JSON.stringify(fields)).length;
  const queue = [...new Set(images.map(pic => pic.url).filter(eligibleImage))];
  const deadline = AbortSignal.timeout(16_000);
  const copies = new Map();
  async function next() {
    while (budget > 200 && queue.length && !deadline.aborted) {
      const url = queue.shift();
      try {
        const data = await raster(url, AbortSignal.any([deadline, AbortSignal.timeout(7500)]), Math.floor(budget * .74));
        if (data && data.length + 24 <= budget) {
          budget -= data.length + 24;
          copies.set(url,data);
        }
      } catch { /* The reference stays in the article. Report actual offline count from the Mac. */ }
    }
  }
  await Promise.all(Array.from({length:Math.min(4,queue.length)}, next));
  for (const pic of images) {
    if (!copies.has(pic.url)) continue;
    pic.data = copies.get(pic.url);
    copies.delete(pic.url);
  }
}
