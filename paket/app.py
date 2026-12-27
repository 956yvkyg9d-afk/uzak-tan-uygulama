import ctypes, queue, sys, threading, tkinter as tk
from tkinter import messagebox
from pathlib import Path
import host, viewer

q = queue.Queue()
ZEMIN, KART, YAZI, SOLUK, VURGU = "#10202b", "#1a3040", "#f1f6f8", "#93aab8", "#3fc1d9"

def onay_iste(ip):
    cevap, bitti = [False], threading.Event()
    q.put(("onay", (ip, cevap, bitti)))
    bitti.wait(60)
    return cevap[0]

host.onay = onay_iste
host.komut = lambda m: q.put(("komut", m))  # Mac'te klavye ana iş parçacığında çalışmalı

p = tk.Tk()
p.title("Uzak Masaüstü")
p.iconphoto(True, tk.PhotoImage(file=str(Path(__file__).with_name("icon.png"))).subsample(8))
p.configure(bg=ZEMIN, padx=18, pady=14)
p.resizable(False, False)

def yazi(ust, t, boyut=10, renk=SOLUK, kalin=""):
    e = tk.Label(ust, text=t, font=("Segoe UI", boyut, kalin), bg=ust["bg"], fg=renk)
    e.pack(anchor="w")
    return e

def kart(baslik):
    k = tk.Frame(p, bg=KART, padx=18, pady=14)
    k.pack(fill="x", pady=7)
    yazi(k, baslik, 12, YAZI, "bold")
    return k

def dugme(ust, t, komut, ana=True):
    # Label: Mac'te tk.Button renk kabul etmiyor
    d = tk.Label(ust, text=t, font=("Segoe UI", 11, "bold"), pady=8, cursor="hand2",
                 bg=VURGU if ana else ZEMIN, fg=ZEMIN if ana else VURGU)
    d.bind("<Button-1>", lambda e: komut())
    d.pack(fill="x", pady=(10, 0))

def kopyala(t):
    p.clipboard_clear(); p.clipboard_append(t)

yazi(p, "Uzak Masaüstü", 18, YAZI, "bold")
yazi(p, "reis yeri", 11, VURGU)

k = kart("Bu bilgisayar")
ip = host.yerel_ip()
yazi(k, "Adres"); yazi(k, ip, 22, VURGU, "bold")
yazi(k, "Şifre"); yazi(k, host.SIFRE, 18, YAZI, "bold")
dugme(k, "Şifreyi kopyala", lambda: kopyala(host.SIFRE), False)

k = kart("Başka cihaza bağlan")
yazi(k, "Karşı cihazın adresi")
hedef = tk.Entry(k, font=("Segoe UI", 14), width=22, relief="flat", bg=ZEMIN, fg=YAZI, insertbackground=YAZI)
hedef.pack(fill="x", ipady=6, pady=(4, 0))

def baglan():
    a = hedef.get().strip().replace("http://", "")
    if not a: return
    if a.split(":")[0] == ip:
        return messagebox.showwarning("Adres", "Bu, kendi adresiniz. Karşı cihazın adresini yazın.")
    viewer.ac(p, a if ":" in a else f"{a}:{host.PORT}")

dugme(k, "Bağlan", baglan)
hedef.bind("<Return>", lambda e: baglan())

def duvar_izni(sessiz=False):
    exe = sys.executable
    kural = 'netsh advfirewall firewall'
    komut = (f'/c {kural} delete rule name=all dir=in program="{exe}" & '
             f'{kural} delete rule name=UzakMasaustu & '
             f'{kural} add rule name=UzakMasaustu dir=in action=allow protocol=TCP localport={host.PORT} '
             f'program="{exe}" remoteip=LocalSubnet,100.64.0.0/10 profile=any')
    # "runas": Windows yönetici onayı sorar
    if ctypes.windll.shell32.ShellExecuteW(None, "runas", "cmd.exe", komut, None, 0) > 32 and not sessiz:
        messagebox.showinfo("Güvenlik duvarı", "İzin isteği gönderildi. Artık yerel ağdan bağlanılabilir.")

if sys.platform == "win32":
    if getattr(sys, "frozen", False) and ctypes.windll.shell32.IsUserAnAdmin():
        duvar_izni(sessiz=True)  # yönetici onayı açılışta alındı
        yazi(p, "Güvenlik duvarı izni eklendi (yerel ağ).", 9)
    else:
        dugme(p, "Güvenlik duvarı izni ver", duvar_izni, False)
yazi(p, "Pencereyi kapatırsanız erişim biter.", 9)

def isle():
    try:
        while True:
            tur, v = q.get_nowait()
            if tur == "komut":
                try: host.uygula(v)
                except Exception as e: print(e)
            else:
                adres, cevap, bitti = v
                p.deiconify(); p.lift(); p.attributes("-topmost", True)
                cevap[0] = messagebox.askyesno("Bağlantı isteği", f"{adres} bu bilgisayarı kontrol etmek istiyor. İzin verilsin mi?", default="no", parent=p)
                p.attributes("-topmost", False)
                bitti.set()
    except queue.Empty:
        pass
    p.after(10, isle)

threading.Thread(target=host.calistir, daemon=True).start()
isle()
p.mainloop()
