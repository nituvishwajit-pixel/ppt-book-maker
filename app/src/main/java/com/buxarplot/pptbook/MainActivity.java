package com.buxarplot.pptbook;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.*;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageInfo;
import android.graphics.Color;
import android.net.Uri;
import android.os.*;
import android.provider.MediaStore;
import android.util.Base64;
import android.view.*;
import android.webkit.*;
import android.widget.*;
import androidx.core.content.FileProvider;
import androidx.core.graphics.Insets;
import androidx.core.view.*;
import androidx.webkit.WebViewAssetLoader;
import java.io.*;
import java.util.*;

/** The whole software is inside the app (assets/index.html); this class only connects it to the phone. */
public class MainActivity extends Activity {
  static final String HOST = "appassets.androidplatform.net", HOME = "https://" + HOST + "/assets/index.html";
  static final int PICK = 7;
  FrameLayout root; WebView web; ValueCallback<Uri[]> picker; long lastBack;

  @Override protected void onCreate(Bundle b) {
    super.onCreate(b);
    WindowCompat.setDecorFitsSystemWindows(getWindow(), false);
    root = new FrameLayout(this); root.setBackgroundColor(getColor(R.color.brand)); setContentView(root);
    WindowInsetsControllerCompat c = WindowCompat.getInsetsController(getWindow(), root);
    c.setAppearanceLightStatusBars(false); c.setAppearanceLightNavigationBars(false);
    ViewCompat.setOnApplyWindowInsetsListener(root, (v, in) -> {
      Insets i = in.getInsets(WindowInsetsCompat.Type.systemBars() | WindowInsetsCompat.Type.displayCutout() | WindowInsetsCompat.Type.ime());
      v.setPadding(i.left, i.top, i.right, i.bottom); return WindowInsetsCompat.CONSUMED;
    });
    clean(new File(getCacheDir(), "out"));
    if (oldWebView()) {
      new AlertDialog.Builder(this).setTitle("एक चीज़ अपडेट करें").setMessage("ऐप चलाने के लिए Play Store से \"Android System WebView\" को अपडेट करें, फिर ऐप दोबारा खोलें।")
        .setPositiveButton("अपडेट करें", (d, w) -> { view(Uri.parse("https://play.google.com/store/apps/details?id=com.google.android.webview")); finish(); })
        .setNegativeButton("फिर भी खोलें", (d, w) -> start()).setCancelable(false).show();
    } else start();
  }

  boolean oldWebView() {
    try { PackageInfo p = WebView.getCurrentWebViewPackage(); return p != null && Integer.parseInt(p.versionName.split("\\.")[0]) < 85; } catch (Exception e) { return false; }
  }

  void start() {
    if ((getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) != 0) WebView.setWebContentsDebuggingEnabled(true);
    web = new WebView(this); web.setBackgroundColor(Color.rgb(244, 241, 234));
    root.addView(web, new FrameLayout.LayoutParams(-1, -1));
    WebSettings s = web.getSettings();
    s.setJavaScriptEnabled(true); s.setDomStorageEnabled(true); s.setDatabaseEnabled(true);
    s.setAllowFileAccess(false); s.setAllowContentAccess(false); s.setSupportZoom(false); s.setTextZoom(100);
    WebViewAssetLoader loader = new WebViewAssetLoader.Builder().addPathHandler("/assets/", new WebViewAssetLoader.AssetsPathHandler(this)).build();
    web.setWebViewClient(new WebViewClient() {
      @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) { return loader.shouldInterceptRequest(r.getUrl()); }
      @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
        if (HOST.equals(r.getUrl().getHost())) return false;
        String k = r.getUrl().getScheme();
        if (r.isForMainFrame() && k != null && (k.matches("https?|tel|mailto|whatsapp"))) view(r.getUrl());
        return true;
      }
      @Override public boolean onRenderProcessGone(WebView v, RenderProcessGoneDetail d) {
        say("फ़ोन की मेमोरी भर गई थी, ऐप दोबारा खुल रहा है"); root.removeView(v); v.destroy(); web = null; start(); return true;
      }
    });
    web.setWebChromeClient(new WebChromeClient() {
      @Override public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams p) {
        if (picker != null) picker.onReceiveValue(null); picker = cb;
        boolean img = false; for (String a : p.getAcceptTypes()) if (a.startsWith("image")) img = true;
        Intent i = new Intent(Intent.ACTION_GET_CONTENT).addCategory(Intent.CATEGORY_OPENABLE).setType(img ? "image/*" : "*/*")
          .putExtra(Intent.EXTRA_ALLOW_MULTIPLE, p.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE);
        try { startActivityForResult(i, PICK); } catch (ActivityNotFoundException e) { picker = null; say("फ़ाइल चुनने वाला ऐप नहीं मिला"); return false; }
        return true;
      }
      @Override public boolean onJsAlert(WebView v, String u, String m, JsResult r) { ask(m, null, r); return true; }
      @Override public boolean onJsConfirm(WebView v, String u, String m, JsResult r) { ask(m, null, r); return true; }
      @Override public boolean onJsPrompt(WebView v, String u, String m, String d, JsPromptResult r) {
        EditText e = new EditText(MainActivity.this); e.setText(d); e.setSingleLine(true); e.setSelectAllOnFocus(true); ask(m, e, r); return true;
      }
      void ask(String m, EditText e, JsResult r) {
        AlertDialog.Builder b = new AlertDialog.Builder(MainActivity.this).setMessage(m).setOnCancelListener(d -> r.cancel())
          .setPositiveButton("OK", (d, w) -> { if (e != null) ((JsPromptResult) r).confirm(e.getText().toString()); else r.confirm(); })
          .setNegativeButton("Cancel", (d, w) -> r.cancel());
        if (e != null) { FrameLayout f = new FrameLayout(MainActivity.this); int p = (int) (20 * getResources().getDisplayMetrics().density); f.setPadding(p, 0, p, 0); f.addView(e); b.setView(f); }
        b.show();
      }
    });
    web.addJavascriptInterface(new Phone(), "AndroidApp");
    web.loadUrl(HOME);
  }

  @Override protected void onActivityResult(int q, int res, Intent d) {
    super.onActivityResult(q, res, d);
    if (q != PICK || picker == null) return;
    Uri[] out = null;
    if (res == RESULT_OK && d != null) {
      if (d.getClipData() != null) { ClipData c = d.getClipData(); out = new Uri[c.getItemCount()]; for (int i = 0; i < out.length; i++) out[i] = c.getItemAt(i).getUri(); }
      else if (d.getData() != null) out = new Uri[]{ d.getData() };
    }
    picker.onReceiveValue(out); picker = null;
  }

  @SuppressWarnings("deprecation") @Override public void onBackPressed() {
    if (web == null) { finish(); return; }
    web.evaluateJavascript("window.__appBack?__appBack():false", x -> {
      if ("true".equals(x)) return;
      long n = SystemClock.elapsedRealtime();
      if (n - lastBack < 2500) moveTaskToBack(true); else { lastBack = n; say("बाहर जाने के लिए फिर से पीछे दबाएँ"); }
    });
  }

  @Override protected void onDestroy() { if (web != null) { root.removeView(web); web.destroy(); web = null; } super.onDestroy(); }

  void show(String t) { Toast.makeText(this, t, Toast.LENGTH_LONG).show(); }
  // the page knows the chosen screen language and gives the words back in it
  void say(String t) {
    runOnUiThread(() -> {
      if (web == null) { show(t); return; }
      web.evaluateJavascript("window.__uiTr?__uiTr(" + org.json.JSONObject.quote(t) + "):null", x -> {
        String r = t; try { Object o = new org.json.JSONTokener(x).nextValue(); if (o instanceof String && !((String) o).isEmpty()) r = (String) o; } catch (Exception e) { r = t; }
        show(r);
      });
    });
  }
  void view(Uri u) { try { startActivity(new Intent(Intent.ACTION_VIEW, u)); } catch (ActivityNotFoundException e) { say("इसे खोलने वाला ऐप नहीं मिला"); } }
  static void clean(File f) { File[] l = f.listFiles(); if (l != null) for (File x : l) clean(x); f.delete(); }

  static String mime(String name, String type) {
    String n = name.toLowerCase(Locale.ROOT);
    if (n.endsWith(".pdf")) return "application/pdf";
    if (n.endsWith(".pptx")) return "application/vnd.openxmlformats-officedocument.presentationml.presentation";
    if (n.endsWith(".docx")) return "application/vnd.openxmlformats-officedocument.wordprocessingml.document";
    if (type.startsWith("image/")) return type;
    return "application/octet-stream"; // keeps .pptbook / .ppbset as the file ending
  }

  /** what the page may ask the phone to do; only the app's own page is ever loaded here */
  class Phone {
    final Map<Integer, File> files = new HashMap<>(); final Map<Integer, OutputStream> outs = new HashMap<>(); int next = 1;

    @JavascriptInterface public synchronized int begin(String name) {
      try {
        String n = name.replaceAll("[\\\\/:*?\"<>|\\x00-\\x1f]", "_").trim(); if (n.isEmpty() || n.startsWith(".")) n = "file" + n;
        File dir = new File(getCacheDir(), "out/" + System.nanoTime()); if (!dir.mkdirs()) return -1;
        File f = new File(dir, n); outs.put(next, new BufferedOutputStream(new FileOutputStream(f))); files.put(next, f); return next++;
      } catch (Exception e) { return -1; }
    }
    @JavascriptInterface public synchronized boolean chunk(int id, String b64) {
      try { outs.get(id).write(Base64.decode(b64, Base64.DEFAULT)); return true; } catch (Exception e) { return false; }
    }
    @JavascriptInterface public synchronized void end(int id, String type, String what) {
      File f = files.remove(id);
      try {
        outs.remove(id).close(); String m = mime(f.getName(), type);
        if ("save".equals(what)) { save(f, m); f.delete(); say("✔ Downloads में सेव: " + f.getName()); return; }
        Uri u = FileProvider.getUriForFile(MainActivity.this, getPackageName() + ".files", f);
        Intent i = "share".equals(what) ? new Intent(Intent.ACTION_SEND).setType(m).putExtra(Intent.EXTRA_STREAM, u) : new Intent(Intent.ACTION_VIEW).setDataAndType(u, m);
        i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION); i.setClipData(ClipData.newRawUri("", u));
        runOnUiThread(() -> { try { startActivity("share".equals(what) ? Intent.createChooser(i, "भेजें") : i); } catch (ActivityNotFoundException e) { say("इसे खोलने वाला ऐप (जैसे WPS Office या PowerPoint) फ़ोन में नहीं है"); } });
      } catch (Exception e) { say("फ़ाइल सेव नहीं हो पाई — फ़ोन में जगह देखें"); }
    }
    void save(File f, String m) throws IOException {
      ContentResolver r = getContentResolver(); ContentValues v = new ContentValues();
      v.put(MediaStore.MediaColumns.DISPLAY_NAME, f.getName()); v.put(MediaStore.MediaColumns.MIME_TYPE, m);
      v.put(MediaStore.MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS); v.put(MediaStore.MediaColumns.IS_PENDING, 1);
      Uri u = r.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, v); if (u == null) throw new IOException();
      try (InputStream in = new FileInputStream(f); OutputStream o = r.openOutputStream(u)) { byte[] b = new byte[65536]; int n; while ((n = in.read(b)) > 0) o.write(b, 0, n); }
      catch (IOException | RuntimeException e) { r.delete(u, null, null); throw e; }
      v.clear(); v.put(MediaStore.MediaColumns.IS_PENDING, 0); r.update(u, v, null, null);
    }
    @JavascriptInterface public String paste() {
      ClipData c = ((ClipboardManager) getSystemService(CLIPBOARD_SERVICE)).getPrimaryClip();
      CharSequence t = c == null || c.getItemCount() == 0 ? null : c.getItemAt(0).coerceToText(MainActivity.this); return t == null ? "" : t.toString();
    }
    @JavascriptInterface public void copy(String t) { ((ClipboardManager) getSystemService(CLIPBOARD_SERVICE)).setPrimaryClip(ClipData.newPlainText("", t)); }
    @JavascriptInterface public void toast(String t) { say(t); }
  }
}
