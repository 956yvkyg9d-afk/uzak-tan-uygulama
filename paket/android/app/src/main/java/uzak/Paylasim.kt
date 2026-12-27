package uzak
import android.app.*
import android.content.Intent
import android.content.pm.ServiceInfo
import android.graphics.Bitmap
import android.graphics.PixelFormat
import android.hardware.display.DisplayManager
import android.media.ImageReader
import android.media.projection.MediaProjection
import android.media.projection.MediaProjectionManager
import android.os.*
import fi.iki.elonen.NanoHTTPD
import fi.iki.elonen.NanoWSD
import org.json.JSONObject
import java.io.ByteArrayOutputStream
import java.io.IOException
import java.security.SecureRandom
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit

class Paylasim : Service() {
    companion object {
        private const val HARF = "abcdefghjkmnpqrstuvwxyz23456789"
        val sifre = SecureRandom().let { r -> (1..10).map { HARF[r.nextInt(HARF.length)] }.joinToString("") }
    }
    private var yansi: MediaProjection? = null
    private var okuyucu: ImageReader? = null
    private var sunucu: Sunucu? = null
    private val is_ = Executors.newSingleThreadScheduledExecutor()
    private var son: ByteArray? = null
    @Volatile private var bagli: NanoWSD.WebSocket? = null
    private var hata = 0
    private var kilit = 0L

    override fun onBind(i: Intent?) = null

    override fun onStartCommand(i: Intent?, f: Int, id: Int): Int {
        if (i?.action == "dur" || i == null) { stopSelf(); return START_NOT_STICKY }
        if (yansi != null) return START_NOT_STICKY
        getSystemService(NotificationManager::class.java)
            .createNotificationChannel(NotificationChannel("p", "Paylaşım", NotificationManager.IMPORTANCE_LOW))
        val dur = PendingIntent.getService(this, 0, Intent(this, Paylasim::class.java).setAction("dur"), PendingIntent.FLAG_IMMUTABLE)
        val n = Notification.Builder(this, "p").setSmallIcon(android.R.drawable.ic_menu_share)
            .setContentTitle("Ekran paylaşımı açık").setContentText("Durdurmak için dokunun").setContentIntent(dur).build()
        if (Build.VERSION.SDK_INT >= 29) startForeground(1, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PROJECTION)
        else startForeground(1, n)
        @Suppress("DEPRECATION") val veri = i.getParcelableExtra<Intent>("veri")!!
        yansi = getSystemService(MediaProjectionManager::class.java).getMediaProjection(i.getIntExtra("kod", 0), veri)
        yansi!!.registerCallback(object : MediaProjection.Callback() { override fun onStop() = stopSelf() }, Handler(Looper.getMainLooper()))
        val m = resources.displayMetrics
        val g = m.widthPixels / 2
        val y = m.heightPixels / 2
        okuyucu = ImageReader.newInstance(g, y, PixelFormat.RGBA_8888, 2)
        yansi!!.createVirtualDisplay("uzak", g, y, m.densityDpi, DisplayManager.VIRTUAL_DISPLAY_FLAG_AUTO_MIRROR, okuyucu!!.surface, null, null)
        sunucu = Sunucu().also { it.start(0) }
        return START_NOT_STICKY
    }

    private fun kare(): ByteArray? {
        okuyucu?.acquireLatestImage()?.use { r ->
            val p = r.planes[0]
            val tam = Bitmap.createBitmap(p.rowStride / p.pixelStride, r.height, Bitmap.Config.ARGB_8888)
            tam.copyPixelsFromBuffer(p.buffer)
            val c = ByteArrayOutputStream()
            Bitmap.createBitmap(tam, 0, 0, r.width, r.height).compress(Bitmap.CompressFormat.JPEG, 60, c)
            son = c.toByteArray()
        }
        return son
    }

    private fun gonder(ws: NanoWSD.WebSocket) {
        is_.schedule({
            if (bagli === ws) try { kare()?.let { ws.send(it) } ?: gonder(ws) } catch (e: Exception) { bagli = null }
        }, 100, TimeUnit.MILLISECONDS)
    }

    inner class Sunucu : NanoWSD(8765) {
        override fun serveHttp(s: NanoHTTPD.IHTTPSession): NanoHTTPD.Response =
            NanoHTTPD.newChunkedResponse(NanoHTTPD.Response.Status.OK, "text/html; charset=utf-8", assets.open("index.html"))

        override fun openWebSocket(h: NanoHTTPD.IHTTPSession): WebSocket = object : WebSocket(h) {
            var girdi = false
            fun kes() = try { close(WebSocketFrame.CloseCode.PolicyViolation, "red", false) } catch (e: IOException) {}
            override fun onOpen() {
                if (h.headers["origin"]?.substringAfter("//") != h.headers["host"]) kes()
            }
            override fun onMessage(m: WebSocketFrame) {
                val s = m.textPayload ?: return
                if (!girdi) {
                    if (System.currentTimeMillis() < kilit || bagli?.isOpen == true) { kes(); return }
                    if (s.trim() != sifre) {
                        if (++hata >= 5) { kilit = System.currentTimeMillis() + 300000; hata = 0 }
                        Thread.sleep(2000); kes(); return
                    }
                    if (Kontrol.servis?.onay(h.remoteIpAddress) != true) { kes(); return }
                    girdi = true; hata = 0; bagli = this
                    send("ok"); gonder(this); return
                }
                val j = JSONObject(s)
                if (j.optString("t") == "next") gonder(this) else Kontrol.servis?.uygula(j)
            }
            override fun onClose(c: WebSocketFrame.CloseCode?, r: String?, uzak: Boolean) { if (bagli === this) bagli = null }
            override fun onPong(p: WebSocketFrame?) {}
            override fun onException(e: IOException?) { if (bagli === this) bagli = null }
        }
    }

    override fun onDestroy() {
        bagli = null
        sunucu?.stop(); is_.shutdownNow(); yansi?.stop()
        super.onDestroy()
    }
}
