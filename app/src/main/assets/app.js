/* connects the page to the phone: saving, sharing, opening files and the clipboard */
(() => {
  const A = window.AndroidApp; if (!A) return;
  const def = (o, k, v) => { try { Object.defineProperty(o, k, { value: v, configurable: true }); } catch (e) {} };
  def(navigator, 'pdfViewerEnabled', false);
  const b64 = b => new Promise((ok, no) => { const r = new FileReader(); r.onload = () => ok(String(r.result).split(',')[1] || ''); r.onerror = no; r.readAsDataURL(b); });
  const STEP = 768 * 1024; // divisible by 3
  async function send(blob, name, what) {
    const id = A.begin(name); if (id < 0) throw new Error('file');
    for (let i = 0; i < blob.size; i += STEP) if (!A.chunk(id, await b64(blob.slice(i, i + STEP)))) throw new Error('file');
    A.end(id, blob.type || '', what);
  }
  const fail = e => { console.error(e); A.toast('फ़ाइल सेव नहीं हो पाई — फ़ोन में जगह देखें'); };
  const click = HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click = function () {
    if (this.hasAttribute('download') && /^(blob|data):/.test(this.href)) { const n = this.download || 'file'; fetch(this.href).then(r => r.blob()).then(b => send(b, n, 'save')).catch(fail); return; }
    return click.call(this);
  };
  def(navigator, 'canShare', d => !!(d && d.files && d.files.length));
  def(navigator, 'share', d => send(d.files[0], d.files[0].name, 'share'));
  window.__appOpen = f => send(f, f.name, 'open').catch(fail);
  def(navigator, 'clipboard', { readText: async () => A.paste(), writeText: async t => { A.copy(String(t)); } });
})();
