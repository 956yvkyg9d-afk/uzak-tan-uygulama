import queue, threading, tkinter as tk
from tkinter import messagebox
import host, viewer

q = queue.Queue()

def onay_iste(ip):
    cevap, bitti = [False], threading.Event()
    q.put(("onay", (ip, cevap, bitti)))
    bitti.wait(60)
    return cevap[0]

host.onay = onay_iste
host.komut = lambda m: q.put(("komut", m))  # Mac'te klavye ana iş parçacığında çalışmalı

p = tk.Tk()
p.title("Uzak Masaüstü")
p.resizable(False, False)

def yazi(t, boyut=12):
    tk.Label(p, text=t, font=("Helvetica", boyut)).pack(padx=30, pady=4)

yazi("Bu bilgisayarın adresi")
yazi(host.yerel_ip(), 22)
yazi("Şifre")
s = tk.Entry(p, font=("Helvetica", 18), justify="center", width=16)
s.insert(0, host.SIFRE); s.config(state="readonly"); s.pack()
yazi("Başka bilgisayara bağlan (adres)")
hedef = tk.Entry(p, font=("Helvetica", 14), justify="center")
hedef.pack()

def baglan():
    a = hedef.get().strip().replace("http://", "")
    if a:
        viewer.ac(p, a if ":" in a else f"{a}:{host.PORT}")

tk.Button(p, text="Bağlan", command=baglan).pack(pady=10)
yazi("Bu pencereyi kapatırsanız erişim biter.", 10)

def isle():
    try:
        while True:
            tur, v = q.get_nowait()
            if tur == "komut":
                try: host.uygula(v)
                except Exception as e: print(e)
            else:
                ip, cevap, bitti = v
                p.lift()
                cevap[0] = messagebox.askyesno("Bağlantı isteği", f"{ip} bu bilgisayarı kontrol etmek istiyor. İzin verilsin mi?", default="no")
                bitti.set()
    except queue.Empty:
        pass
    p.after(10, isle)

threading.Thread(target=host.calistir, daemon=True).start()
isle()
p.mainloop()
