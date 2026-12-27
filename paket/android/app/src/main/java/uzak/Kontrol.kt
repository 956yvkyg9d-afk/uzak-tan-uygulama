package uzak
import android.accessibilityservice.AccessibilityService
import android.accessibilityservice.GestureDescription
import android.app.AlertDialog
import android.graphics.Path
import android.os.*
import android.view.WindowManager
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo
import org.json.JSONObject
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit

class Kontrol : AccessibilityService() {
    companion object { @Volatile var servis: Kontrol? = null }
    private val ana = Handler(Looper.getMainLooper())
    private var bx = 0f
    private var by = 0f
    private var zaman = 0L
    private var sag = false

    override fun onServiceConnected() { servis = this }
    override fun onDestroy() { servis = null; super.onDestroy() }
    override fun onAccessibilityEvent(e: AccessibilityEvent?) {}
    override fun onInterrupt() {}

    fun onay(ip: String): Boolean {
        val bekle = CountDownLatch(1)
        var evet = false
        var pencere: AlertDialog? = null
        ana.post {
            pencere = AlertDialog.Builder(this, android.R.style.Theme_DeviceDefault_Dialog_Alert)
                .setTitle("Bağlantı isteği").setMessage("$ip bu telefonu kontrol etmek istiyor. İzin verilsin mi?")
                .setPositiveButton("İzin ver") { _, _ -> evet = true; bekle.countDown() }
                .setNegativeButton("Reddet") { _, _ -> bekle.countDown() }
                .setCancelable(false).create().apply {
                    window!!.setType(WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY); show()
                }
        }
        bekle.await(60, TimeUnit.SECONDS)
        ana.post { pencere?.dismiss() }
        return evet
    }

    private fun hareket(x1: Float, y1: Float, x2: Float, y2: Float, ms: Long) {
        val yol = Path().apply { moveTo(x1, y1); lineTo(x2, y2) }
        dispatchGesture(GestureDescription.Builder().addStroke(GestureDescription.StrokeDescription(yol, 0, ms)).build(), null, null)
    }

    private fun yaz(degistir: (String) -> String) {
        val n = rootInActiveWindow?.findFocus(AccessibilityNodeInfo.FOCUS_INPUT) ?: return
        val eski = if (n.isShowingHintText) "" else n.text?.toString() ?: ""
        n.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT, Bundle().apply {
            putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, degistir(eski))
        })
    }

    fun uygula(j: JSONObject) = ana.post {
        val m = resources.displayMetrics
        val x = (j.optDouble("x", 0.5).coerceIn(0.0, 1.0) * (m.widthPixels - 1)).toFloat()
        val y = (j.optDouble("y", 0.5).coerceIn(0.0, 1.0) * (m.heightPixels - 1)).toFloat()
        when (j.optString("t")) {
            "down" -> { bx = x; by = y; zaman = SystemClock.uptimeMillis(); sag = j.optInt("b") == 2 }
            "up" -> {
                val sure = SystemClock.uptimeMillis() - zaman
                if (sag) hareket(bx, by, bx, by, 700) else hareket(bx, by, x, y, sure.coerceIn(50, 1000))
            }
            "wheel" -> hareket(x, y, x, (y + j.optInt("d") * m.heightPixels / 4f).coerceIn(0f, m.heightPixels - 1f), 200)
            "text" -> yaz { it + j.optString("s") }
            "key" -> when (j.optString("k")) {
                "Escape" -> performGlobalAction(GLOBAL_ACTION_BACK)
                "Win" -> performGlobalAction(GLOBAL_ACTION_HOME)
                "Tab" -> performGlobalAction(GLOBAL_ACTION_RECENTS)
                "Backspace" -> yaz { it.dropLast(1) }
                "Enter" -> yaz { it + "\n" }
            }
        }
    }
}
