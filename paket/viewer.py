import asyncio, io, json, queue, sys, threading, time, tkinter as tk
from tkinter import messagebox, simpledialog
import aiohttp
from PIL import Image, ImageTk

MAC = sys.platform == "darwin"
OZEL = {"Return": "Enter", "KP_Enter": "Enter", "BackSpace": "Backspace", "Tab": "Tab",
        "Escape": "Escape", "Delete": "Delete", "Up": "ArrowUp", "Down": "ArrowDown",
        "Left": "ArrowLeft", "Right": "ArrowRight", "Home": "Home", "End": "End",
        "Prior": "PageUp", "Next": "PageDown", "Super_L": "Win", "Win_L": "Win"}
DUGME = {1: 0, 2: 2, 3: 1} if MAC else {1: 0, 2: 1, 3: 2}

def ac(ana, adres):
    sifre = simpledialog.askstring("Şifre", f"{adres} şifresi:", show="*", parent=ana)
    if not sifre: return
    w = tk.Toplevel(ana); w.title(f"Bağlanıyor: {adres}"); w.geometry("1100x700")
    c = tk.Canvas(w, bg="black", highlightthickness=0); c.pack(fill="both", expand=True)
    gelen, dongu = queue.Queue(), asyncio.new_event_loop()
    d = {"ws": None, "kutu": (0, 0, 1, 1), "son": 0, "acildi": False}

    async def calis():
        try:
            async with aiohttp.ClientSession() as o:
                async with o.ws_connect(f"http://{adres}/ws", origin=f"http://{adres}",
                                        max_msg_size=0) as ws:
                    d["ws"] = ws
                    d["acildi"] = True
                    await ws.send_str(sifre)
                    async for m in ws:
                        if m.type == aiohttp.WSMsgType.BINARY: gelen.put(m.data)
        except Exception as e: print(e)
        gelen.put(None)

    def calistir():
        asyncio.set_event_loop(dongu)
        dongu.run_until_complete(calis())

    def gonder(**m):
        ws = d["ws"]
        if ws and not ws.closed:
            asyncio.run_coroutine_threadsafe(ws.send_str(json.dumps(m)), dongu)

    def ciz():
        if not w.winfo_exists(): return
        try: veri = gelen.get_nowait()
        except queue.Empty: return w.after(15, ciz)
        if veri is None:
            messagebox.showinfo("Bağlantı", "Bağlantı kapandı. Şifre yanlış ya da karşı taraf izin vermedi." if d["acildi"] else
                                "Karşı cihaza ulaşılamadı. Adresi ve karşı taraftaki güvenlik duvarı iznini kontrol edin.", parent=w)
            return w.destroy()
        im = Image.open(io.BytesIO(veri))
        g, y = max(c.winfo_width(), 2), max(c.winfo_height(), 2)
        o = min(g / im.width, y / im.height)
        boy = (max(int(im.width * o), 1), max(int(im.height * o), 1))
        d["kutu"] = ((g - boy[0]) // 2, (y - boy[1]) // 2, *boy)
        c.foto = ImageTk.PhotoImage(im.resize(boy))
        c.delete("all"); c.create_image(d["kutu"][0], d["kutu"][1], image=c.foto, anchor="nw")
        w.title(adres); gonder(t="next"); w.after(15, ciz)

    def nokta(e):
        x, y, g, h = d["kutu"]
        return {"x": min(max((e.x - x) / g, 0), 1), "y": min(max((e.y - y) / h, 0), 1)}

    def bas(e):
        c.focus_set(); gonder(t="down", b=DUGME[e.num], **nokta(e))

    def hareket(e):
        if time.time() - d["son"] > 0.03:
            d["son"] = time.time(); gonder(t="move", **nokta(e))

    def tus(e):
        ctrl = bool(e.state & 0x4) or (MAC and bool(e.state & 0x8))
        alt = bool(e.state & (0x10 if MAC else 0x20000))
        shift = bool(e.state & 0x1)
        mods = [n for n, v in (("ctrl", ctrl), ("alt", alt), ("shift", shift)) if v]
        yazi = e.char and e.char.isprintable()
        if e.keysym in OZEL: gonder(t="key", k=OZEL[e.keysym], mods=mods)
        elif yazi and (not (ctrl or alt) or (ctrl and alt)): gonder(t="text", s=e.char)  # AltGr dahil
        elif (ctrl or alt) and len(e.keysym) == 1: gonder(t="key", k=e.keysym.lower(), mods=mods)
        return "break"

    for n in (1, 2, 3):
        c.bind(f"<ButtonPress-{n}>", bas)
        c.bind(f"<ButtonRelease-{n}>", lambda e: gonder(t="up", b=DUGME[e.num], **nokta(e)))
    c.bind("<Motion>", hareket)
    c.bind("<MouseWheel>", lambda e: gonder(t="wheel", d=1 if e.delta > 0 else -1, **nokta(e)))
    c.bind("<Key>", tus)

    def kapat():
        if d["ws"]: asyncio.run_coroutine_threadsafe(d["ws"].close(), dongu)
        w.destroy()

    w.protocol("WM_DELETE_WINDOW", kapat)
    c.focus_set()
    threading.Thread(target=calistir, daemon=True).start()
    ciz()
