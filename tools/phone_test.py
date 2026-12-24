# runs the app on an Android emulator and uses it like a person would
import subprocess as sp, json, time, re, os, sys, urllib.request
import websocket
PK='com.buxarplot.pptbook'; O='shots'; os.makedirs(O,exist_ok=True); bad=0
def adb(*a,t=60): return sp.run(['adb',*a],capture_output=True,timeout=t).stdout.decode(errors='replace')
def sh(c): return adb('shell',c)
def shot(n): open(f'{O}/{n}.png','wb').write(sp.run(['adb','exec-out','screencap','-p'],capture_output=True).stdout)
def ok(n,c,x=''):
    global bad; bad+=not c; print('PASS' if c else 'FAIL',n,str(x)[:300],flush=True)
class Page:
    def __init__(s):
        for _ in range(40):
            pid=sh(f'pidof {PK}').strip()
            if pid:
                adb('forward','tcp:9333',f'localabstract:webview_devtools_remote_{pid.split()[0]}')
                try:
                    t=[x for x in json.load(urllib.request.urlopen('http://localhost:9333/json',timeout=5)) if 'index.html' in x['url']]
                    if t: s.w=websocket.create_connection(t[0]['webSocketDebuggerUrl'],suppress_origin=True,timeout=90); s.i=0; s.err=[]; s.cmd('Runtime.enable'); return
                except Exception as e: s.e=e
            time.sleep(1)
        raise Exception('no page')
    def cmd(s,m,**p):
        s.i+=1; s.w.send(json.dumps({'id':s.i,'method':m,'params':p}))
        while 1:
            r=json.loads(s.w.recv())
            if r.get('method')=='Runtime.exceptionThrown': s.err.append(json.dumps(r['params'])[:400])
            if r.get('id')==s.i: return r
    def js(s,e):
        r=s.cmd('Runtime.evaluate',expression=e,awaitPromise=True,returnByValue=True,userGesture=True)
        if 'exceptionDetails' in r.get('result',{}): return 'ERR '+json.dumps(r['result']['exceptionDetails'])[:300]
        return r['result']['result'].get('value')
    def click(s,q): return s.js(f"(()=>{{const e=document.querySelector({json.dumps(q)});if(!e)return 'none';setTimeout(()=>e.click(),50);return 'ok'}})()")
def ui(): sh('uiautomator dump /sdcard/u.xml'); return sh('cat /sdcard/u.xml')
def tap(txt,part=False):
    x=ui()
    for m in re.finditer(r'<node [^>]*>',x):
        n=m.group(0); t=re.search(r' text="([^"]*)"',n).group(1)
        if (part and txt.lower() in t.lower()) or t.lower()==txt.lower():
            b=list(map(int,re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"',n).groups())); sh(f'input tap {(b[0]+b[2])//2} {(b[1]+b[3])//2}'); return True
    return False
def files(): return sh('ls -l /sdcard/Download').strip()
def waitfile(ext,t=60):
    for _ in range(t):
        f=files()
        if re.search(ext+r'\s*$',f,re.M): return f
        time.sleep(1)
    return ''
def top(): return sh('dumpsys activity activities | grep -E "topResumedActivity|mResumedActivity|ResumedActivity" | head -2')
apk=sys.argv[1]
sh('rm -rf /sdcard/Download/*'); print(adb('install','-r',apk,t=180)); print('webview',sh('dumpsys webviewupdate | grep -i "current webview"'))
sh('cmd connectivity airplane-mode enable'); time.sleep(3)   # everything first without internet
sh(f'am start -n {PK}/.MainActivity'); time.sleep(8); p=Page(); time.sleep(4); shot('01_open')
ok('opens without internet',p.js('document.title'),p.js('document.title')); ok('login hidden',p.js("getComputedStyle(document.querySelector('#authBtn')).display")=='none')
ok('first page',p.js("document.querySelectorAll('#home .hmc').length")==3 and p.js("document.body.classList.contains('athome')"))
p.click('#home [data-mk="ppt"]'); time.sleep(1); p.click('#tabs [data-t="ppt"]'); time.sleep(1)
def finger(sel):
    b=p.js(f"(()=>{{const r=document.querySelector({json.dumps(sel)}).getBoundingClientRect();return [(r.left+Math.min(60,r.width/2))*devicePixelRatio,(r.top+r.height/2)*devicePixelRatio,innerHeight*devicePixelRatio]}})()"); print(sel,b); sh(f'input tap {int(b[0])} {int(b[1])+TOP}')
H=int(re.search(r'x(\d+)',sh('wm size')).group(1)); NAV=63; TOP=int(H-NAV-p.js('innerHeight*devicePixelRatio')); print('top',TOP)
finger('.tapq'); time.sleep(3); shot('01b_write_on_slide'); ok('write on empty slide',p.js("!document.querySelector('#sled').hidden && document.activeElement.id==='sledT'"))
sh('input text "Hello"'); time.sleep(1); ok('typed text on slide',p.js("__app.Q[0].text")=='Hello',p.js("__app.Q[0].text")); finger('#sledB [data-s="ok"]'); time.sleep(2); ok('done closes box',p.js("document.querySelector('#sled').hidden"))
finger('#sprev [data-ed="q0"]'); time.sleep(3); sh('input text "World"'); time.sleep(1); shot('01c_edit_question'); ok('touch question and type',p.js("__app.Q[0].text")=='HelloWorld',p.js("__app.Q[0].text")); finger('#sledB [data-s="ok"]'); time.sleep(2)
p.click('#tabs [data-t="paste"]'); time.sleep(1)
q=open('tools/test_questions.txt',encoding='utf8').read()
p.js(f'navigator.clipboard.writeText({json.dumps(q)})'); p.click('#pasteBtn'); time.sleep(2)
ok('paste button',p.js("document.querySelector('#raw').value.length")>5000,p.js("document.querySelector('#raw').value.length")); shot('02_paste')
p.click('#doParse'); time.sleep(3); ok('24 questions',p.js("document.querySelector('#qcount').textContent")=='24'); 
p.click('[data-t="ppt"]'); time.sleep(3); shot('03_ppt'); p.click('#dlPPT'); f=waitfile('.pptx'); ok('PPT saved',f,f[-90:]); time.sleep(1); shot('04_ppt_saved')
p.click('#dlSPDF'); f=waitfile('.pdf',90); ok('slides PDF saved',f,f[-90:]); time.sleep(3)
p.click('#homeBtn'); time.sleep(1); shot('04b_home'); p.click('#home [data-mk="book"]'); time.sleep(1); shot('04c_setup'); p.click('#tabs [data-t="book"]'); time.sleep(3); shot('05_book'); p.click('#dlDOC'); f=waitfile('.docx'); ok('Word saved',f,f[-90:]); time.sleep(3)
p.click('#tagAddBk'); time.sleep(1); p.js("(()=>{const n=document.querySelector('#tgN');n.value='6';n.oninput();document.querySelector('#tgTx').value='Type 9 समद्विबाहु त्रिभुज';document.querySelector('#tgW [data-w=\"1\"]').click();document.querySelector('#tgBg [data-c=\"#1a237e\"]').click()})()"); time.sleep(1); shot('05b_heading'); p.click('#tgOk'); time.sleep(3)
ok('full page heading',p.js("document.querySelectorAll('#bwrap .ntag.wide.span').length")==1)
n=files().count('.pdf'); p.click('#dlPDF')
for _ in range(90):
    if files().count('.pdf')>n: break
    time.sleep(1)
ok('book PDF saved',files().count('.pdf')>n); time.sleep(2); shot('06_book_saved')
p.click('#mobar .vw'); time.sleep(6); shot('07_pdf_view'); ok('PDF pages drawn',(p.js("[...document.querySelectorAll('.pvpages canvas')].filter(c=>c.width>300).length") or 0)>=1)
sh('input keyevent 4'); time.sleep(2); ok('back closes window',p.js("document.querySelectorAll('.libm.on').length")==0)
sh('input keyevent 4'); time.sleep(2); ok('back goes to first tab',p.js("document.querySelector('#tabs .on').dataset.t")=='set',p.js("document.querySelector('#tabs .on').dataset.t"))
sh('input keyevent 4'); time.sleep(1); ok('back goes to first page',p.js("document.body.classList.contains('athome')")); sh('input keyevent 4'); time.sleep(1); ok('one back does not close app',PK in top(),top()); p.click('#home [data-mk="book"]'); time.sleep(1)
time.sleep(3); p.click('[data-t="book"]'); time.sleep(2); p.click('#dlSave'); time.sleep(3); shot('08_name_box'); ok('name box OK',tap('OK')); time.sleep(12)
p.click('#libOpen'); time.sleep(2); shot('09_files'); ok('file in my files',(p.js("document.querySelectorAll('#libList .libit').length") or 0)>=1)
ok('privacy link',p.js("!!document.querySelector('#libM a[href*=privacy]')"))
p.click('#libExp'); f=waitfile('.pptbook'); ok('backup saved',f,f[-90:]); time.sleep(4)
p.click('#libList .libnm'); time.sleep(8); shot('10_saved_pdf'); ok('share button',p.js("!!document.querySelector('[data-pvsh]')"))
p.click('[data-pvsh]'); time.sleep(5); shot('11_share'); t=top(); ok('share sheet opens','hooser' in t or 'esolver' in t or 'intentresolver' in t,t); sh('input keyevent 4'); time.sleep(3)
ok('back in app',PK in top()); sh('input keyevent 4'); time.sleep(2)
# app closed completely and opened again: work must still be there
sh('input keyevent 3'); time.sleep(3); p.w.close(); sh(f'am force-stop {PK}'); time.sleep(2); sh(f'am start -n {PK}/.MainActivity'); time.sleep(6); e1=p.err; p=Page(); time.sleep(4)
ok('work kept after restart',p.js("document.querySelector('#qcount').textContent")=='24'); 
# backup into a fresh install
adb('uninstall',PK); adb('install',apk,t=180); sh(f'am start -n {PK}/.MainActivity'); time.sleep(8); p.w.close(); p=Page(); time.sleep(4)
p.click('#libOpen'); time.sleep(2); p.click('#libM .libfoot input[type=file]'); time.sleep(5); shot('12_picker'); ok('file picker opens','documentsui' in top().lower(),top())
g=tap('.pptbook',True)
if not g: sh('input swipe 500 1600 500 600'); time.sleep(2); g=tap('.pptbook',True)
time.sleep(6); shot('13_restored'); ok('backup restored',g and (p.js("document.querySelectorAll('#libList .libit').length") or 0)>=1,g)
sh('input keyevent 4'); time.sleep(1)
p.click('#home [data-mk="book"]'); time.sleep(1); p.click('[data-t="paste"]'); time.sleep(1); p.js("document.querySelector('#raw').scrollIntoView({block:'center'})"); time.sleep(1); b=p.js("(()=>{const r=document.querySelector('#raw').getBoundingClientRect();return [(r.left+60)*devicePixelRatio,(r.top+40)*devicePixelRatio]})()"); sh(f'input tap {int(b[0])} {int(b[1])+70}'); time.sleep(3); shot('14_keyboard')
sh('input keyevent 4'); sh('settings put system accelerometer_rotation 0; settings put system user_rotation 1'); time.sleep(3); shot('15_sideways'); ok('turning keeps page',p.js('document.title')); sh('settings put system user_rotation 0'); time.sleep(2)
big=q
for k in range(25,121): big+=f"**Q{k}. The base of triangle number {k} is {k*2} cm and its height is {k+3} cm. Find the area of the triangle.**\n**त्रिभुज का आधार {k*2} सेमी और ऊँचाई {k+3} सेमी है। क्षेत्रफल ज्ञात कीजिए।**\n(a) {k*(k+3)} cm²\n(b) {k+5} cm²\n(c) {k+9} cm²\n(d) {k+4} cm²\n[SSC CGL 05/09/2025 Shift 2]\n\n"
p.js(f"(()=>{{const r=document.querySelector('#raw');r.value={json.dumps(big)};r.dispatchEvent(new Event('input',{{bubbles:true}}))}})()"); p.click('#doParse'); time.sleep(8); ok('120 questions',p.js("document.querySelector('#qcount').textContent")=='120')
n=files().count('.pdf'); t0=time.time(); p.click('[data-t="book"]'); time.sleep(5); p.click('#dlPDF')
for _ in range(150):
    if files().count('.pdf')>n: break
    time.sleep(1)
ok('big book PDF',files().count('.pdf')>n,f'{time.time()-t0:.0f}s'); shot('16_big')
p.click('#uiLang [data-l0="en"]'); time.sleep(1); p.click('#homeBtn'); time.sleep(1); shot('16a_english'); ok('English screen',p.js("document.querySelector('.hmh h2').textContent").startswith('What do you'),p.js("document.querySelector('.hmh h2').textContent"))
p.click('#home [data-mk="book"]'); time.sleep(1); p.click('[data-hs="test"]'); time.sleep(1); p.click('#tabs [data-t="book"]'); time.sleep(6); shot('16c_heading'); ok('heading design',p.js("document.querySelectorAll('#bwrap .bk-title.hs').length")==1 and p.js("document.querySelectorAll('#bwrap .hsr').length")>5)
p.click('#homeBtn'); time.sleep(1); p.click('#home [data-mk="ebook"]'); time.sleep(1); p.click('#tabs [data-t="paste"]'); nt=open('tools/test_notes.txt',encoding='utf8').read(); p.js(f"(()=>{{const r=document.querySelector('#raw');r.value={json.dumps(nt)};r.dispatchEvent(new Event('input',{{bubbles:true}}))}})()"); p.click('#doParse'); time.sleep(4); p.click('#tabs [data-t="book"]'); time.sleep(6); shot('16b_ebook'); p.js("document.querySelector('#bwrap').scrollIntoView()"); time.sleep(1); shot('16d_ebook'); ok('e-book notes',p.js("[document.querySelectorAll('#bwrap .ebc').length,document.querySelectorAll('#bwrap .eban').length,document.querySelectorAll('#bwrap .ebtb').length].join()")=='12,1,1')
n=files().count('.pdf'); p.click('#dlPDF')
for _ in range(60):
    if files().count('.pdf')>n: break
    time.sleep(1)
ok('e-book PDF',files().count('.pdf')>n)
ok('page errors',not e1+p.err,e1+p.err)
sh('cmd connectivity airplane-mode disable')
print(adb('install','-r','out/trial.apk',t=180)); sh(f'am start -n {PK}.test/{PK}.MainActivity'); time.sleep(9); shot('17_trial'); ok('trial app opens beside the real one',PK+'.test/' in top() and PK in sh('pm list packages').replace(PK+'.test',''),top())
print(files()); adb('pull','/sdcard/Download',O+'/files',t=120)
cr=sh('logcat -d -b crash'); ok('no crash',PK not in cr,cr[-600:]); print('BAD',bad)
