package uzak
import android.app.Activity
import android.content.Intent
import android.media.projection.MediaProjectionManager
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.*
import java.net.NetworkInterface

class Main : Activity() {
    private var web: WebView? = null

    override fun onCreate(b: Bundle?) { super.onCreate(b); ana() }

    private fun ana() {
        web = null
        val kutu = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(48, 96, 48, 48) }
        fun yazi(s: String) = kutu.addView(TextView(this).apply { text = s; textSize = 18f; setTextIsSelectable(true) })
        fun dugme(s: String, is_: () -> Unit) = kutu.addView(Button(this).apply { text = s; setOnClickListener { is_() } })
        val ip = NetworkInterface.getNetworkInterfaces().toList().filter { it.name.startsWith("wlan") || it.name.startsWith("tun") }
            .flatMap { it.inetAddresses.toList() }.mapNotNull { it.hostAddress }.filter { ':' !in it }
        yazi("Adres: ${ip.joinToString(" / ")}\nŞifre: ${Paylasim.sifre}")
        dugme("1. Kontrol iznini aç") { startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)) }
        dugme("2. Paylaşımı başlat") {
            if (Kontrol.servis == null) Toast.makeText(this, "Önce 1. adımı yapın", Toast.LENGTH_LONG).show()
            else startActivityForResult(getSystemService(MediaProjectionManager::class.java).createScreenCaptureIntent(), 1)
        }
        dugme("Paylaşımı durdur") { stopService(Intent(this, Paylasim::class.java)) }
        val hedef = EditText(this).apply { hint = "Bağlanılacak adres"; setSingleLine() }
        kutu.addView(hedef)
        dugme("Bağlan") {
            var a = hedef.text.toString().trim().removePrefix("http://")
            if (a.isNotEmpty()) {
                if (':' !in a) a += ":8765"
                web = WebView(this).apply { settings.javaScriptEnabled = true; webViewClient = WebViewClient(); loadUrl("http://$a") }
                setContentView(web)
            }
        }
        setContentView(ScrollView(this).apply { addView(kutu) })
        if (Build.VERSION.SDK_INT >= 33) requestPermissions(arrayOf(android.Manifest.permission.POST_NOTIFICATIONS), 2)
    }

    override fun onActivityResult(req: Int, sonuc: Int, veri: Intent?) {
        if (req == 1 && sonuc == RESULT_OK && veri != null)
            startForegroundService(Intent(this, Paylasim::class.java).putExtra("kod", sonuc).putExtra("veri", veri))
    }

    @Deprecated("geri tuşu")
    override fun onBackPressed() { if (web != null) ana() else finish() }
}
