import asyncio, ctypes, hmac, io, json, secrets, socket, sys, time
from pathlib import Path
if sys.platform == "win32":
    try: ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception: ctypes.windll.user32.SetProcessDPIAware()
import mss
from aiohttp import web, WSMsgType
from PIL import Image
from pynput.keyboard import Controller as Kb, Key
from pynput.mouse import Controller as Ms, Button

PORT = 8765
SIFRE = secrets.token_urlsafe(9)
kb, ms = Kb(), Ms()
hatalar = {}  # ip -> (sayi, zaman)
TUS = {"Enter": Key.enter, "Backspace": Key.backspace, "Tab": Key.tab, "Escape": Key.esc,
       "Delete": Key.delete, "ArrowUp": Key.up, "ArrowDown": Key.down, "ArrowLeft": Key.left,
       "ArrowRight": Key.right, "Home": Key.home, "End": Key.end, "PageUp": Key.page_up,
       "PageDown": Key.page_down, "Win": Key.cmd}
MOD = {"ctrl": Key.ctrl, "alt": Key.alt, "shift": Key.shift, "win": Key.cmd}
BTN = {0: Button.left, 1: Button.middle, 2: Button.right}

if sys.platform == "darwin": MOD["ctrl"] = Key.cmd
onay = lambda ip: True

def kare():
    with mss.mss() as s:
        g = s.grab(s.monitors[1])
    im = Image.frombytes("RGB", g.size, g.bgra, "raw", "BGRX")
    im.thumbnail((1600, 1600))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=60)
    return buf.getvalue()

def uygula(m):
    with mss.mss() as s:
        mon = s.monitors[1]
    t = m.get("t")
    if "x" in m:
        ms.position = (mon["left"] + int(m["x"] * (mon["width"] - 1)),
                       mon["top"] + int(m["y"] * (mon["height"] - 1)))
    if t == "down": ms.press(BTN[m["b"]])
    elif t == "up": ms.release(BTN[m["b"]])
    elif t == "wheel": ms.scroll(0, m["d"])
    elif t == "text": kb.type(m["s"][:500])
    elif t == "key":
        k = TUS.get(m["k"]) or (m["k"] if len(m["k"]) == 1 else None)
        if k is None: return
        mods = [MOD[x] for x in m.get("mods", [])]
        for x in mods: kb.press(x)
        try: kb.press(k); kb.release(k)
        finally:
            for x in reversed(mods): kb.release(x)

async def sayfa(_):
    return web.FileResponse(Path(__file__).with_name("index.html"))

async def baglanti(req):
    origin = req.headers.get("Origin", "")
    if origin.split("//")[-1] != req.host: raise web.HTTPForbidden()
    ws = web.WebSocketResponse(max_msg_size=4096, heartbeat=20)
    await ws.prepare(req)
    ip = req.remote
    n, t = hatalar.get(ip, (0, 0))
    if n >= 5 and time.time() - t < 300:
        await ws.close(message=b"kilit"); return ws
    try: verilen = (await ws.receive_str(timeout=30)).strip()
    except Exception: return ws
    if not hmac.compare_digest(verilen.encode(), SIFRE.encode()):
        hatalar[ip] = (n + 1, time.time())
        await asyncio.sleep(2); await ws.close(); return ws
    hatalar.pop(ip, None)
    if not await asyncio.get_running_loop().run_in_executor(None, onay, ip):
        await ws.close(); return ws
    print(f"*** BAĞLANDI: {ip}")
    await ws.send_str("ok")
    loop = asyncio.get_running_loop()
    hazir = asyncio.Event(); hazir.set()

    async def yayin():
        while not ws.closed:
            await hazir.wait(); hazir.clear()
            await ws.send_bytes(await loop.run_in_executor(None, kare))
            await asyncio.sleep(0.05)

    gorev = asyncio.create_task(yayin())
    basili = set()
    try:
        async for msg in ws:
            if msg.type != WSMsgType.TEXT: continue
            try:
                m = json.loads(msg.data)
                if m.get("t") == "next": hazir.set(); continue
                komut(m)
                if m.get("t") == "down": basili.add(m["b"])
                if m.get("t") == "up": basili.discard(m["b"])
            except Exception as e: print("Komut hatası:", e)
    finally:
        gorev.cancel()
        for b in basili: ms.release(BTN[b])
        print(f"*** Ayrıldı: {ip}")
    return ws

def yerel_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try: s.connect(("10.255.255.255", 1)); return s.getsockname()[0]
    except OSError: return "127.0.0.1"
    finally: s.close()

app = web.Application()
app.add_routes([web.get("/", sayfa), web.get("/ws", baglanti)])
komut = uygula

def calistir():
    asyncio.set_event_loop(asyncio.new_event_loop())
    web.run_app(app, port=PORT, print=None, handle_signals=False)
