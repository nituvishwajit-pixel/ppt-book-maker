# website index.html -> the copy that lives inside the app.  usage: make_assets.py <site folder>
import sys,shutil
src=sys.argv[1]; out='app/src/main/assets/'
s=open(src+'/index.html',encoding='utf8').read()
def r(a,b,n=1):
    global s
    c=s.count(a); assert c==n,(c,a[:80]); s=s.replace(a,b)
r('<link rel="manifest" href="manifest.webmanifest">\n','<script src="app.js"></script>\n<style>#authBtn,#libCloud,#tplBar [data-tb="login"]{display:none!important}</style>\n')
i=s.index("const FBCFG = {"); j=s.index("\n",i); s=s[:i]+"const FBCFG = null; // Google login comes in the next app version"+s[j:]
# back button is handled by the app itself
i=s.index("/* back button in the app:"); j=s.index("if ('serviceWorker' in navigator",i); k=s.index("\n",j)
s=s[:i]+"window.__appBack = () => { const m = [...document.querySelectorAll('.libm.on')].pop(); if (m) { m.classList.remove('on'); return true; } if (CURTAB !== 'paste') { goTab('paste'); return true; } return false; };"+s[k:]
r("""${pdf ? '<button class="vw">👁 देखें</button>' : ''}<button class="x">""","""${pdf ? '<button class="vw">👁 देखें</button>' : '<button class="op">📂 खोलें</button>'}<button class="x">""")
r("if (b.className === 'wa') return shareF(blob, name);","if (b.className === 'wa') return shareF(blob, name); if (b.className === 'op') return window.__appOpen(fileOf(blob, name));")
r("सारी फ़ाइलें कंप्यूटर में सेव करें (बैकअप)","सारी फ़ाइलें फ़ोन में सेव करें (बैकअप)")
open(out+'index.html','w',encoding='utf8').write(s)
for f in ('pdf.min.js','pdf.worker.min.js'): shutil.copy(src+'/lib/'+f,out+'lib/'+f)
