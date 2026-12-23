package de.fokus.app;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.CookieManager;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;
import java.io.File;
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;

/** Окно Fokus: запускает сервер на Python внутри приложения и показывает его страницу. */
public class MainActivity extends Activity {
    private WebView web;
    private String home;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        boolean debug = (getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) != 0;
        WebView.setWebContentsDebuggingEnabled(debug);
        web = new WebView(this);
        web.setBackgroundColor(Color.rgb(0x1f, 0x1f, 0x1f));
        web.getSettings().setJavaScriptEnabled(true);
        web.getSettings().setDomStorageEnabled(true);
        web.getSettings().setAllowFileAccess(false);
        web.setWebChromeClient(new WebChromeClient());  // окна подтверждения
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                if (home != null && r.getUrl().toString().startsWith(home)) return false;
                try { startActivity(new Intent(Intent.ACTION_VIEW, r.getUrl())); } catch (Exception ignored) { }
                return true;
            }
        });
        setContentView(web);
        new Thread(this::startFokus, "fokus-start").start();
    }

    private void startFokus() {
        try {
            try (InputStream in = getAssets().open("index.html")) {
                Files.copy(in, new File(getFilesDir(), "index.html").toPath(), StandardCopyOption.REPLACE_EXISTING);
            }
            if (!Python.isStarted()) Python.start(new AndroidPlatform(getApplicationContext()));
            // «Выключить Fokus»: закрыть окно и процесс; база на SQLite, запись уже завершена
            Runnable off = () -> runOnUiThread(() -> { finishAndRemoveTask(); web.postDelayed(() -> System.exit(0), 300); });
            String[] r = Python.getInstance().getModule("android_main")
                    .callAttr("start", getFilesDir().getPath(), off).toString().split(" ");
            home = "http://127.0.0.1:" + r[0] + "/";
            runOnUiThread(() -> {
                CookieManager.getInstance().setCookie(home, "fokus_token=" + r[1] + "; Path=/; HttpOnly; SameSite=Strict");
                web.loadUrl(home);
            });
        } catch (Exception e) {
            runOnUiThread(() -> new AlertDialog.Builder(this).setTitle("Fokus")
                    .setMessage(String.valueOf(e.getMessage())).setPositiveButton("OK", (d, w) -> finish()).show());
        }
    }

    @Override protected void onPause() { super.onPause(); web.onPause(); CookieManager.getInstance().flush(); }
    @Override protected void onResume() { super.onResume(); web.onResume(); }

    /** «Назад»: сначала закрыть меню, окно, форму или панель; потом прошлый экран; потом свернуть приложение. */
    @Override
    public void onBackPressed() {
        web.evaluateJavascript("window.fokusBack ? window.fokusBack() : false", done -> {
            if ("true".equals(done)) return;
            if (web.canGoBack()) web.goBack(); else moveTaskToBack(true);
        });
    }
}
