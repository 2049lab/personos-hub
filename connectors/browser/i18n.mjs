// Use the same fallback rules for the UI, dates and manifest as Chrome itself.
export function t(key, substitutions) {
  if (substitutions == null) return chrome.i18n.getMessage(key);
  const values = Array.isArray(substitutions) ? substitutions : [substitutions];
  return chrome.i18n.getMessage(key, values.map(String));
}

export const language = t('uiLanguage');

export function localize(root = document) {
  root.documentElement.lang = language;
  for (const node of root.querySelectorAll('[data-i18n]'))
    node.textContent = t(node.dataset.i18n);
  for (const attr of ['title', 'aria-label', 'placeholder', 'alt']) {
    const name = 'data-i18n-' + attr;
    for (const node of root.querySelectorAll('[' + name + ']'))
      node.setAttribute(attr, t(node.getAttribute(name)));
  }
}

// Only use on known source and role fields. The archive and sync protocol
// keep their existing wire values regardless of the selected locale.
export function displayText(value) {
  if (value === '我') return t('roleSelf');
  if (value === '浏览器书签') return t('bookmarkSource');
  if (value === '浏览器访问') return t('visitSource');
  return value;
}

// The v1 native host sends human-readable errors. Translate only at the UI
// boundary so the worker can identify missing items before mapping the message.
const hostErrors = new Map([
  ['浏览器连接已暂停', 'hostPaused'], ['该来源已暂停', 'hostPaused'],
  ['版本不匹配', 'hostVersion'], ['未知指令', 'hostVersion'],
  ['仅支持保存标准网页', 'hostWeb'], ['剪藏来源异常', 'hostWeb'],
  ['没有找到这条剪藏', 'hostMissing'], ['这条剪藏不存在', 'hostMissing'],
  ['记录已移除', 'hostMissing'], ['该原件已移除。', 'hostMissing'],
  ['本机连接中断', 'hostRestart'], ['原件库未就绪', 'hostRestart'],
  ['找不到 Kristal 本机原件组件，请重新安装 PersonOS。', 'hostVersion'],
  ['原件库进程中断，请重新载入。', 'hostRestart'],
  ['本机资料库正忙，请稍后重试。', 'hostBusy'],
  ['无法打开本地资料，请检查文件权限', 'hostAccess'],
  ['请在 Mac 上查看长文。', 'hostLong'], ['内容过大，请在 PersonOS 中查看', 'hostLong'],
  ['原件已经变化，请另存。', 'hostChanged'], ['请重新预览网页。', 'hostChanged'],
  ['预览后资料有变化，请重新预览。', 'hostChanged'],
  ['原件已经变化，请重新打开这篇剪藏。', 'hostReopen'],
  ['请重新打开这篇剪藏。', 'hostReopen'],
  ['图片读取不完整。', 'hostReopen'], ['原件已变化，请重新打开后编辑。', 'hostReopen'],
  ['网页格式无效或图片太多，请重新预览。', 'hostArticle'],
  ['图片无效或体积过大', 'hostImage'], ['图片地址无效。', 'hostImage'],
  ['图片总大小超出离线保存上限。', 'hostImage'],
  ['选区定位信息无效，请重新选择。', 'hostSelection'],
  ['请在扩展管理页重新加载 PersonOS，再刷新对话页。', 'hostReload'],
  ['无法识别对话来源。', 'hostChat'], ['无法识别说话人或对话正文。', 'hostChat'],
  ['对话含系统包装、疑似凭据或空消息，未保存。可以改用选区保存需要的内容。', 'hostUnsafe'],
  ['记录标识冲突', 'hostConflict'], ['标识无效', 'hostConflict'],
  ['原件保存校验失败', 'hostVerify'], ['无法读回新原件。', 'hostVerify']
]);
export function displayError(message) {
  const text = String(message?.message || message || '');
  if (!text) return t('hostFailure');
  if (language !== 'en') return text;
  const key = hostErrors.get(text);
  if (key) return t(key);
  if (/^第 \d+ 张内嵌图片无法读取/.test(text)) return t('hostImage');
  // Avoid showing untranslated internal library diagnostics.
  return /[\u3400-\u9fff]/.test(text) ? t('hostFailure') : text;
}
