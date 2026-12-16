package ch.reinhard.adventskalender

import android.annotation.SuppressLint
import android.app.Activity
import android.content.Context
import android.media.AudioManager
import android.os.Bundle
import android.view.ViewGroup
import android.webkit.JavascriptInterface
import android.webkit.WebView
import android.widget.FrameLayout

/**
 * Hülle der App: zeigt die mitgelieferte Oberfläche (assets/index.html) und
 * speichert den Spielstand dauerhaft auf dem Gerät. Kein Internetzugriff.
 */
class MainActivity : Activity() {

    private lateinit var web: WebView

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        volumeControlStream = AudioManager.STREAM_MUSIC

        web = WebView(this)
        web.setBackgroundColor(getColor(R.color.rot))
        web.isVerticalScrollBarEnabled = false
        web.settings.javaScriptEnabled = true
        web.settings.mediaPlaybackRequiresUserGesture = false
        web.settings.textZoom = 100
        web.addJavascriptInterface(Speicher(this), "Speicher")

        val rahmen = FrameLayout(this)
        rahmen.setBackgroundColor(getColor(R.color.rot))
        rahmen.addView(
            web,
            FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
            )
        )
        // Ab Android 15 zeichnen Apps hinter Status- und Navigationsleiste: Platz dafür freihalten
        @Suppress("DEPRECATION")
        rahmen.setOnApplyWindowInsetsListener { v, insets ->
            v.setPadding(
                insets.systemWindowInsetLeft,
                insets.systemWindowInsetTop,
                insets.systemWindowInsetRight,
                insets.systemWindowInsetBottom
            )
            insets.consumeSystemWindowInsets()
        }
        setContentView(rahmen)
        web.loadUrl("file:///android_asset/index.html")
    }

    /** App verlassen: Jingle stoppen, die gezogene Nummer ist danach sichtbar. */
    override fun onPause() {
        web.evaluateJavascript("window.appPausiert && appPausiert()", null)
        super.onPause()
    }

    override fun onDestroy() {
        web.destroy()
        super.onDestroy()
    }

    /** Zurück schliesst zuerst die Einstellungen, sonst die App. */
    @Suppress("OVERRIDE_DEPRECATION", "DEPRECATION")
    override fun onBackPressed() {
        web.evaluateJavascript("window.appZurueck ? appZurueck() : false") { erledigt ->
            if (erledigt != "true") finish()
        }
    }

    private class Speicher(context: Context) {
        private val prefs =
            context.applicationContext.getSharedPreferences("kalender", Context.MODE_PRIVATE)

        @JavascriptInterface
        fun laden(): String = prefs.getString("stand", "") ?: ""

        // commit statt apply: Der Stand ist gesichert, bevor das Jingle startet
        @JavascriptInterface
        fun speichern(stand: String) {
            prefs.edit().putString("stand", stand).commit()
        }
    }
}
