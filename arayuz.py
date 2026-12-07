"""
Harcama Takipçisi - Pencere arayüzü (Tkinter)

Hazır Tkinter görünümü eski durduğu için butonlar, seçiciler ve kartlar
düz (flat) ve modern bir tasarımla burada sıfırdan çiziliyor.
"""

import tkinter as tk
from datetime import date, datetime, time, timedelta
from tkinter import messagebox, ttk

from veritabani import VeritabaniHatasi, kurus_to_tl, tl_to_kurus

# ============================================================ tasarım sabitleri

F = "Segoe UI"
F_NORMAL = (F, 10)
F_KUCUK = (F, 9)
F_KALIN = (F, 10, "bold")
F_BASLIK = (F, 20, "bold")
F_KART_BASLIK = (F, 12, "bold")
F_DONEM = (F, 13, "bold")
F_BUYUK = (F, 18, "bold")

ARKA = "#f4f5fb"
KART = "#ffffff"
CIZGI = "#e6e8f0"
ZEMIN = "#f1f2f7"
GIRIS_ZEMIN = "#f8f9fc"
ANA = "#5b5bd6"
ANA_KOYU = "#4848c0"
ANA_ACIK = "#eeeefc"
YAZI = "#1e1f2e"
SOLUK = "#7a7d91"
KIRMIZI = "#e5484d"
KIRMIZI_ACIK = "#fdeeee"
YESIL = "#2f9e6e"
TURUNCU = "#e5932f"

KATEGORI_RENKLERI = ["#5b5bd6", "#12a594", "#e5932f", "#e5484d", "#3e9ae0",
                     "#a35bd6", "#d6409f", "#46a758", "#8d6e63", "#7c8a3a"]

AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
         "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]

GUNLUK, HAFTALIK, AYLIK = "Günlük", "Haftalık", "Aylık"
DB_FORMAT = "%Y-%m-%d %H:%M:%S"


# ============================================================ dönem hesapları

def donem_araligi(tur, gun):
    """Seçilen günü içeren günün / haftanın / ayın başlangıç ve bitiş zamanı."""
    if tur == GUNLUK:
        bas = datetime.combine(gun, time())
        return bas, bas + timedelta(days=1)
    if tur == HAFTALIK:
        bas = datetime.combine(gun - timedelta(days=gun.weekday()), time())
        return bas, bas + timedelta(days=7)
    bas = datetime(gun.year, gun.month, 1)
    bit = datetime(gun.year + 1, 1, 1) if gun.month == 12 else datetime(gun.year, gun.month + 1, 1)
    return bas, bit


def donem_kaydir(tur, gun, yon):
    """Bir önceki (yon=-1) ya da bir sonraki (yon=1) döneme geçer."""
    if tur == GUNLUK:
        return gun + timedelta(days=yon)
    if tur == HAFTALIK:
        return gun + timedelta(days=7 * yon)
    ay = gun.month - 1 + yon
    return date(gun.year + ay // 12, ay % 12 + 1, 1)


def donem_etiketi(tur, gun):
    if tur == GUNLUK:
        bugun = date.today()
        if gun == bugun:
            on = "Bugün"
        elif gun == bugun - timedelta(days=1):
            on = "Dün"
        else:
            on = GUNLER[gun.weekday()]
        return f"{on}, {gun.day} {AYLAR[gun.month - 1]} {gun.year}"
    if tur == HAFTALIK:
        pzt = gun - timedelta(days=gun.weekday())
        paz = pzt + timedelta(days=6)
        if pzt.year != paz.year:
            return f"{pzt.day} {AYLAR[pzt.month - 1]} {pzt.year} – {paz.day} {AYLAR[paz.month - 1]} {paz.year}"
        if pzt.month != paz.month:
            return f"{pzt.day} {AYLAR[pzt.month - 1]} – {paz.day} {AYLAR[paz.month - 1]} {paz.year}"
        return f"{pzt.day} – {paz.day} {AYLAR[paz.month - 1]} {paz.year}"
    return f"{AYLAR[gun.month - 1]} {gun.year}"


def tarih_saat_ayir(metin):
    """'2026-12-07 14:31:05' -> ('07.12.2026', '14:31')"""
    tarih, saat = metin.split(" ")
    y, a, g = tarih.split("-")
    return f"{g}.{a}.{y}", saat[:5]


# ============================================================ özel bileşenler

class Buton(tk.Label):
    """Düz, renkli, üzerine gelince rengi değişen buton."""

    TURLER = {
        "ana": (ANA, "white", ANA_KOYU, "white"),
        "ikincil": (ANA_ACIK, ANA, "#e3e3fa", ANA_KOYU),
        "gri": (ZEMIN, YAZI, "#e6e7ef", YAZI),
        "tehlike": (KIRMIZI_ACIK, KIRMIZI, "#fbdcdc", KIRMIZI),
    }

    def __init__(self, ust, metin, komut, tur="ana", bg=None, font=F_KALIN, padx=16, pady=8, **kw):
        if tur == "link":
            self.renkler = (bg, ANA, bg, ANA_KOYU)
        elif tur == "hayalet":
            self.renkler = (bg, SOLUK, bg, YAZI)
        else:
            self.renkler = self.TURLER[tur]
        super().__init__(ust, text=metin, bg=self.renkler[0], fg=self.renkler[1], font=font,
                         padx=padx, pady=pady, cursor="hand2", **kw)
        self.komut = komut
        self.aktif = True
        self.bind("<Enter>", lambda e: self._boya(True))
        self.bind("<Leave>", lambda e: self._boya(False))
        self.bind("<Button-1>", self._tikla)

    def _boya(self, uzerinde):
        if not self.aktif:
            return
        bg, fg = (self.renkler[2], self.renkler[3]) if uzerinde else self.renkler[:2]
        self.config(bg=bg, fg=fg)

    def _tikla(self, _):
        if self.aktif and self.komut:
            self.komut()

    def etkin(self, deger):
        self.aktif = deger
        self.config(fg=self.renkler[1] if deger else "#c4c6d4", bg=self.renkler[0],
                    cursor="hand2" if deger else "arrow")


class Secici(tk.Frame):
    """[ Günlük | Haftalık | Aylık ] gibi yan yana seçim butonları."""

    def __init__(self, ust, secenekler, komut):
        super().__init__(ust, bg=ZEMIN, padx=4, pady=4)
        self.komut = komut
        self.secili = None
        self.dugmeler = {}
        for s in secenekler:
            d = tk.Label(self, text=s, font=F_KALIN, padx=20, pady=7, cursor="hand2", bg=ZEMIN, fg=SOLUK)
            d.pack(side="left")
            d.bind("<Button-1>", lambda e, s=s: self.sec(s, cagir=True))
            self.dugmeler[s] = d

    def sec(self, secim, cagir=False):
        self.secili = secim
        for s, d in self.dugmeler.items():
            d.config(bg=KART if s == secim else ZEMIN, fg=YAZI if s == secim else SOLUK)
        if cagir:
            self.komut(secim)


class IstatKart(tk.Frame):
    """Üstteki özet kutuları: başlık, büyük değer, alt açıklama."""

    def __init__(self, ust, baslik):
        super().__init__(ust, bg=KART, highlightthickness=1, highlightbackground=CIZGI)
        ic = tk.Frame(self, bg=KART)
        ic.pack(fill="both", expand=True, padx=20, pady=12)
        self.baslik = tk.Label(ic, text=baslik, font=F_KUCUK, bg=KART, fg=SOLUK)
        self.baslik.pack(anchor="w")
        self.deger = tk.Label(ic, text="", font=F_BUYUK, bg=KART, fg=YAZI)
        self.deger.pack(anchor="w", pady=(2, 0))
        self.alt = tk.Label(ic, text="", font=F_KUCUK, bg=KART, fg=SOLUK)
        self.alt.pack(anchor="w")

    def ayarla(self, baslik, deger, alt="", alt_renk=SOLUK, deger_renk=YAZI):
        self.baslik.config(text=baslik)
        self.deger.config(text=deger, fg=deger_renk)
        self.alt.config(text=alt, fg=alt_renk)


def kart(ust, padx=22, pady=20):
    """Beyaz, ince kenarlıklı kutu. (dış çerçeve, iç alan) döndürür."""
    dis = tk.Frame(ust, bg=KART, highlightthickness=1, highlightbackground=CIZGI)
    ic = tk.Frame(dis, bg=KART)
    ic.pack(fill="both", expand=True, padx=padx, pady=pady)
    return dis, ic


def giris_kutusu(ust, font=F_NORMAL, gizli=False, **kw):
    return tk.Entry(ust, font=font, relief="flat", bd=0, bg=GIRIS_ZEMIN, fg=YAZI,
                    insertbackground=YAZI, highlightthickness=1, highlightbackground=CIZGI,
                    highlightcolor=ANA, show="•" if gizli else "", **kw)


def etiket(ust, metin, font=F_NORMAL, renk=YAZI, bg=KART, **kw):
    return tk.Label(ust, text=metin, font=font, fg=renk, bg=bg, **kw)


def stilleri_ayarla(kok):
    stil = ttk.Style(kok)
    try:
        stil.theme_use("clam")
    except tk.TclError:
        pass
    kok.configure(bg=ARKA)
    kok.option_add("*TCombobox*Listbox.font", F_NORMAL)
    kok.option_add("*TCombobox*Listbox.selectBackground", ANA)

    # Tablo: kenarlıksız, sade başlıklar
    stil.layout("Duz.Treeview", [("Duz.Treeview.treearea", {"sticky": "nswe"})])
    stil.configure("Duz.Treeview", background=KART, fieldbackground=KART, foreground=YAZI,
                   rowheight=36, font=F_NORMAL, borderwidth=0)
    stil.map("Duz.Treeview", background=[("selected", ANA_ACIK)], foreground=[("selected", YAZI)])
    stil.configure("Duz.Treeview.Heading", background=KART, foreground=SOLUK, font=(F, 9, "bold"),
                   relief="flat", borderwidth=0, padding=(6, 6), lightcolor=KART, darkcolor=KART,
                   bordercolor=KART)
    stil.map("Duz.Treeview.Heading", background=[("active", KART)])

    # İnce kaydırma çubuğu (oksuz)
    stil.layout("Ince.Vertical.TScrollbar", [
        ("Vertical.Scrollbar.trough", {"sticky": "ns", "children": [
            ("Vertical.Scrollbar.thumb", {"expand": "1", "sticky": "nswe"})]})])
    stil.configure("Ince.Vertical.TScrollbar", troughcolor=KART, background="#d9dbe6",
                   bordercolor=KART, lightcolor="#d9dbe6", darkcolor="#d9dbe6", width=8,
                   arrowsize=8, relief="flat", gripcount=0)
    stil.map("Ince.Vertical.TScrollbar", background=[("active", "#c4c6d4")])

    # Açılır liste (sadece düzenleme penceresinde)
    stil.configure("TCombobox", fieldbackground=GIRIS_ZEMIN, background=GIRIS_ZEMIN,
                   bordercolor=CIZGI, lightcolor=GIRIS_ZEMIN, darkcolor=GIRIS_ZEMIN,
                   arrowcolor=SOLUK, foreground=YAZI, padding=6)
    stil.map("TCombobox", fieldbackground=[("readonly", GIRIS_ZEMIN)],
             selectbackground=[("readonly", GIRIS_ZEMIN)], selectforeground=[("readonly", YAZI)])


# ============================================================ küçük pencereler

class Diyalog(tk.Toplevel):
    def __init__(self, ust, baslik):
        super().__init__(ust)
        self.title(baslik)
        self.configure(bg=KART)
        self.resizable(False, False)
        self.transient(ust.winfo_toplevel())
        self.sonuc = None
        self.govde = tk.Frame(self, bg=KART)
        self.govde.pack(fill="both", expand=True, padx=28, pady=24)
        self.govde.columnconfigure(0, weight=1)
        self.bind("<Escape>", lambda e: self.destroy())
        self.satir = 0

    def baslik(self, metin, alt=None):
        etiket(self.govde, metin, F_KART_BASLIK).grid(row=self.satir, column=0, sticky="w")
        self.satir += 1
        if alt:
            etiket(self.govde, alt, F_KUCUK, SOLUK).grid(row=self.satir, column=0, sticky="w")
            self.satir += 1
        tk.Frame(self.govde, bg=KART, height=12).grid(row=self.satir, column=0)
        self.satir += 1

    def alan(self, metin, ipucu=None, genislik=32):
        etiket(self.govde, metin, F_KUCUK, SOLUK).grid(row=self.satir, column=0, sticky="w")
        giris = giris_kutusu(self.govde, width=genislik)
        giris.grid(row=self.satir + 1, column=0, sticky="ew", ipady=7, pady=(3, 2))
        self.satir += 2
        if ipucu:
            etiket(self.govde, ipucu, F_KUCUK, "#a3a6b8").grid(row=self.satir, column=0, sticky="w")
            self.satir += 1
        tk.Frame(self.govde, bg=KART, height=8).grid(row=self.satir, column=0)
        self.satir += 1
        return giris

    def butonlar(self, tamam_yazi, tamam_komut, tur="ana"):
        cerceve = tk.Frame(self.govde, bg=KART)
        cerceve.grid(row=self.satir, column=0, sticky="e", pady=(10, 0))
        Buton(cerceve, tamam_yazi, tamam_komut, tur).pack(side="right")
        Buton(cerceve, "Vazgeç", self.destroy, "gri").pack(side="right", padx=(0, 8))
        self.bind("<Return>", lambda e: tamam_komut())
        self.satir += 1

    def goster(self):
        self.update_idletasks()
        ust = self.master.winfo_toplevel()
        x = ust.winfo_rootx() + (ust.winfo_width() - self.winfo_width()) // 2
        y = ust.winfo_rooty() + (ust.winfo_height() - self.winfo_height()) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.grab_set()
        self.wait_window()
        return self.sonuc


class KategoriEkleDiyalog(Diyalog):
    def __init__(self, ust):
        super().__init__(ust, "Yeni kategori")
        self.baslik("Yeni kategori", "Örneğin: Kahve, Kitap, Spor salonu")
        self.isim = self.alan("Kategori adı")
        self.limit = self.alan("Aylık limit (TL)", "İsteğe bağlı. Limite yaklaşınca uyarılırsın.")
        self.butonlar("Ekle", self.tamam)
        self.isim.focus_set()

    def tamam(self):
        isim = self.isim.get().strip()
        if not isim:
            messagebox.showwarning("Eksik bilgi", "Kategori adı yaz.", parent=self)
            return
        limit = None
        if self.limit.get().strip():
            try:
                limit = tl_to_kurus(self.limit.get())
            except VeritabaniHatasi as h:
                messagebox.showwarning("Hatalı limit", str(h), parent=self)
                return
        self.sonuc = (isim, limit)
        self.destroy()


class HarcamaDuzenleDiyalog(Diyalog):
    def __init__(self, ust, kategoriler, harcama):
        super().__init__(ust, "Harcamayı düzenle")
        self.kategoriler = kategoriler
        tarih, saat = tarih_saat_ayir(harcama["tarih_saat"])
        self.baslik("Harcamayı düzenle", f"{tarih} • {saat}")

        etiket(self.govde, "Kategori", F_KUCUK, SOLUK).grid(row=self.satir, column=0, sticky="w")
        self.kategori = ttk.Combobox(self.govde, state="readonly", font=F_NORMAL,
                                     values=[k["isim"] for k in kategoriler])
        self.kategori.grid(row=self.satir + 1, column=0, sticky="ew", pady=(3, 10))
        self.kategori.set(harcama["kategori"])
        self.satir += 2

        self.tutar = self.alan("Tutar (TL)")
        self.tutar.insert(0, f"{harcama['tutar'] / 100:.2f}".replace(".", ","))
        self.aciklama = self.alan("Not")
        self.aciklama.insert(0, harcama["aciklama"])
        self.butonlar("Kaydet", self.tamam)
        self.tutar.focus_set()
        self.tutar.select_range(0, "end")

    def tamam(self):
        try:
            tutar = tl_to_kurus(self.tutar.get())
        except VeritabaniHatasi as h:
            messagebox.showwarning("Hatalı tutar", str(h), parent=self)
            return
        kategori = next(k for k in self.kategoriler if k["isim"] == self.kategori.get())
        self.sonuc = (kategori["id"], tutar, self.aciklama.get())
        self.destroy()


class KategoriYonetDiyalog(Diyalog):
    def __init__(self, ust, db, kullanici_id):
        super().__init__(ust, "Kategorileri yönet")
        self.db, self.kullanici_id = db, kullanici_id
        self.degisti = False
        self.baslik("Kategoriler", "Bir kategori seçip limitini değiştirebilir ya da silebilirsin.")

        self.liste = ttk.Treeview(self.govde, columns=("isim", "limit"), show="headings",
                                  height=8, style="Duz.Treeview", selectmode="browse")
        self.liste.heading("isim", text="KATEGORİ", anchor="w")
        self.liste.heading("limit", text="AYLIK LİMİT", anchor="e")
        self.liste.column("isim", width=230, anchor="w")
        self.liste.column("limit", width=140, anchor="e")
        self.liste.grid(row=self.satir, column=0, sticky="nsew")
        self.satir += 1

        alt = tk.Frame(self.govde, bg=KART)
        alt.grid(row=self.satir, column=0, sticky="ew", pady=(16, 0))
        Buton(alt, "Limit ayarla", self.limit_ayarla, "gri").pack(side="left")
        Buton(alt, "Sil", self.sil, "tehlike").pack(side="left", padx=8)
        Buton(alt, "Kapat", self.destroy, "ana").pack(side="right")
        self.yenile()

    def yenile(self):
        self.liste.delete(*self.liste.get_children())
        for k in self.db.kategoriler(self.kullanici_id):
            limit = kurus_to_tl(k["aylik_limit"]) if k["aylik_limit"] else "—"
            self.liste.insert("", "end", iid=str(k["id"]), values=(k["isim"], limit))

    def secili(self):
        secim = self.liste.selection()
        if not secim:
            messagebox.showinfo("Seçim yok", "Önce listeden bir kategori seç.", parent=self)
            return None
        return int(secim[0])

    def limit_ayarla(self):
        kid = self.secili()
        if kid is None:
            return
        isim = self.liste.item(str(kid), "values")[0]
        pencere = Diyalog(self, "Aylık limit")
        pencere.baslik(f"{isim} için aylık limit")
        giris = pencere.alan("Limit (TL)", "Limiti kaldırmak için boş bırak.")

        def kaydet():
            metin = giris.get().strip()
            try:
                limit = tl_to_kurus(metin) if metin else None
            except VeritabaniHatasi as h:
                messagebox.showwarning("Hatalı limit", str(h), parent=pencere)
                return
            self.db.kategori_limit_ayarla(self.kullanici_id, kid, limit)
            self.degisti = True
            pencere.destroy()

        pencere.butonlar("Kaydet", kaydet)
        giris.focus_set()
        pencere.goster()
        self.grab_set()
        self.yenile()

    def sil(self):
        kid = self.secili()
        if kid is None:
            return
        isim = self.liste.item(str(kid), "values")[0]
        adet = self.db.kategori_harcama_sayisi(self.kullanici_id, kid)
        mesaj = f"'{isim}' kategorisi silinsin mi?"
        if adet:
            mesaj += f"\n\nBu kategorideki {adet} harcama da silinecek. Bu işlem geri alınamaz."
        if messagebox.askyesno("Kategoriyi sil", mesaj, icon="warning", parent=self):
            self.db.kategori_sil(self.kullanici_id, kid)
            self.degisti = True
            self.yenile()


# ============================================================ giriş ekranı

class GirisEkrani(tk.Frame):
    def __init__(self, uygulama):
        super().__init__(uygulama.kok, bg=ARKA)
        self.uygulama = uygulama
        self.kart = None
        self.giris_formu()

    def _yeni_kart(self, baslik, alt):
        if self.kart:
            self.kart.destroy()
        self.kart, ic = kart(self, padx=40, pady=36)
        self.kart.place(relx=0.5, rely=0.47, anchor="center")
        self.ic = ic
        ic.columnconfigure(0, weight=1)

        logo = tk.Canvas(ic, width=52, height=52, bg=KART, highlightthickness=0)
        logo.create_oval(2, 2, 50, 50, fill=ANA, outline="")
        logo.create_text(26, 27, text="₺", fill="white", font=(F, 20, "bold"))
        logo.grid(row=0, column=0, pady=(0, 12))
        etiket(ic, baslik, (F, 17, "bold")).grid(row=1, column=0)
        etiket(ic, alt, F_NORMAL, SOLUK).grid(row=2, column=0, pady=(2, 22))
        self.satir = 3

    def _alan(self, metin, gizli=False):
        etiket(self.ic, metin, F_KUCUK, SOLUK).grid(row=self.satir, column=0, sticky="w")
        giris = giris_kutusu(self.ic, gizli=gizli, width=34)
        giris.grid(row=self.satir + 1, column=0, sticky="ew", ipady=8, pady=(3, 12))
        self.satir += 2
        return giris

    def _alt_satir(self, soru, link, komut):
        satir = tk.Frame(self.ic, bg=KART)
        satir.grid(row=self.satir + 1, column=0, pady=(14, 0))
        etiket(satir, soru, F_NORMAL, SOLUK).pack(side="left")
        Buton(satir, link, komut, "link", bg=KART, padx=4, pady=0).pack(side="left")

    def giris_formu(self):
        self._yeni_kart("Harcama Takipçisi", "Hesabına giriş yap")
        self.k_adi = self._alan("Kullanıcı adı")
        self.sifre = self._alan("Şifre", gizli=True)
        Buton(self.ic, "Giriş yap", self.giris, pady=10).grid(row=self.satir, column=0, sticky="ew", pady=(6, 0))
        self._alt_satir("Hesabın yok mu?", "Kayıt ol", self.kayit_formu)
        self.uygulama.kok.bind("<Return>", lambda e: self.giris())
        self.k_adi.focus_set()

    def kayit_formu(self):
        self._yeni_kart("Yeni hesap", "Birkaç bilgiyle hemen başla")
        ad_soyad = tk.Frame(self.ic, bg=KART)
        ad_soyad.grid(row=self.satir, column=0, sticky="ew")
        ad_soyad.columnconfigure((0, 1), weight=1, uniform="a")
        etiket(ad_soyad, "Ad", F_KUCUK, SOLUK).grid(row=0, column=0, sticky="w")
        etiket(ad_soyad, "Soyad", F_KUCUK, SOLUK).grid(row=0, column=1, sticky="w", padx=(10, 0))
        self.ad = giris_kutusu(ad_soyad, width=15)
        self.ad.grid(row=1, column=0, sticky="ew", ipady=8, pady=(3, 12))
        self.soyad = giris_kutusu(ad_soyad, width=15)
        self.soyad.grid(row=1, column=1, sticky="ew", ipady=8, pady=(3, 12), padx=(10, 0))
        self.satir += 1
        self.k_adi = self._alan("Kullanıcı adı")
        self.sifre = self._alan("Şifre (en az 4 karakter)", gizli=True)
        self.sifre2 = self._alan("Şifre tekrar", gizli=True)
        Buton(self.ic, "Hesap oluştur", self.kayit, pady=10).grid(row=self.satir, column=0, sticky="ew", pady=(6, 0))
        self._alt_satir("Zaten hesabın var mı?", "Giriş yap", self.giris_formu)
        self.uygulama.kok.bind("<Return>", lambda e: self.kayit())
        self.ad.focus_set()

    def giris(self):
        try:
            kullanici = self.uygulama.db.giris_yap(self.k_adi.get(), self.sifre.get())
        except VeritabaniHatasi as h:
            messagebox.showerror("Giriş yapılamadı", str(h))
            self.sifre.delete(0, "end")
            return
        self.uygulama.ana_ekrana_gec(kullanici)

    def kayit(self):
        if self.sifre.get() != self.sifre2.get():
            messagebox.showwarning("Şifreler aynı değil", "İki şifre birbirini tutmuyor.")
            return
        try:
            kullanici = self.uygulama.db.kayit_ol(
                self.ad.get(), self.soyad.get(), self.k_adi.get(), self.sifre.get())
        except VeritabaniHatasi as h:
            messagebox.showerror("Kayıt olunamadı", str(h))
            return
        self.uygulama.ana_ekrana_gec(kullanici)


# ============================================================ ana ekran

class AnaEkran(tk.Frame):
    def __init__(self, uygulama, kullanici):
        super().__init__(uygulama.kok, bg=ARKA, padx=28, pady=22)
        self.uygulama = uygulama
        self.db = uygulama.db
        self.kullanici = kullanici
        self.kid = kullanici["id"]
        self.kategori_listesi = []
        self.secili_kategori_id = None   # yeni harcama için seçilen kategori
        self.filtre_kategori_id = None   # tabloyu süzmek için tıklanan kategori
        self.tur = GUNLUK
        self.gun = date.today()
        self._kayitlar = {}
        self._ozet = []
        self._ozet_satirlari = []
        self.uygulama.kok.unbind("<Return>")

        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)
        self._ust_bolum()
        self._donem_cubugu()
        self._istatistikler()
        self._ana_bolum()
        self.secici.sec(self.tur)
        self.yenile()

    # ------------------------------------------------------------ yerleşim

    def _ust_bolum(self):
        ust = tk.Frame(self, bg=ARKA)
        ust.grid(row=0, column=0, sticky="ew")
        sol = tk.Frame(ust, bg=ARKA)
        sol.pack(side="left")
        etiket(sol, f"Merhaba, {self.kullanici['ad']}", F_BASLIK, bg=ARKA).pack(anchor="w")
        bugun = date.today()
        etiket(sol, f"{GUNLER[bugun.weekday()]}, {bugun.day} {AYLAR[bugun.month - 1]} {bugun.year}",
               F_NORMAL, SOLUK, bg=ARKA).pack(anchor="w")
        Buton(ust, "Çıkış yap", self.uygulama.cikis_yap, "gri").pack(side="right", anchor="n")
        Buton(ust, "Kategoriler", self.kategorileri_yonet, "gri").pack(side="right", anchor="n", padx=8)

    def _donem_cubugu(self):
        cubuk = tk.Frame(self, bg=ARKA)
        cubuk.grid(row=1, column=0, sticky="ew", pady=(14, 12))
        self.secici = Secici(cubuk, [GUNLUK, HAFTALIK, AYLIK], self.tur_degisti)
        self.secici.pack(side="left")

        gezinme = tk.Frame(cubuk, bg=ARKA)
        gezinme.pack(side="left", padx=(20, 0))
        self.geri = Buton(gezinme, "‹", lambda: self.kaydir(-1), "gri", font=(F, 14, "bold"), padx=12, pady=2)
        self.geri.pack(side="left")
        self.donem_yazisi = etiket(gezinme, "", F_DONEM, bg=ARKA, width=22)
        self.donem_yazisi.pack(side="left", padx=6)
        self.ileri = Buton(gezinme, "›", lambda: self.kaydir(1), "gri", font=(F, 14, "bold"), padx=12, pady=2)
        self.ileri.pack(side="left")
        self.bugune_don = Buton(gezinme, "Bugüne dön", self.bugune, "link", bg=ARKA, font=F_NORMAL)
        self.bugune_don.pack(side="left", padx=(10, 0))

    def _istatistikler(self):
        satir = tk.Frame(self, bg=ARKA)
        satir.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        satir.columnconfigure((0, 1, 2), weight=1, uniform="istat")
        self.istat1 = IstatKart(satir, "Toplam harcama")
        self.istat2 = IstatKart(satir, "En çok harcanan")
        self.istat3 = IstatKart(satir, "Günlük ortalama")
        for i, k in enumerate((self.istat1, self.istat2, self.istat3)):
            k.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 8, 0 if i == 2 else 8))

    def _ana_bolum(self):
        govde = tk.Frame(self, bg=ARKA)
        govde.grid(row=3, column=0, sticky="nsew")
        govde.columnconfigure(1, weight=1)
        govde.rowconfigure(0, weight=1)

        sol = tk.Frame(govde, bg=ARKA, width=350)
        sol.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        sol.pack_propagate(False)
        self._yeni_harcama_karti(sol)
        self._kategori_karti(sol)
        self._tablo_karti(govde)

    def _yeni_harcama_karti(self, ust):
        dis, ic = kart(ust)
        dis.pack(fill="x")
        ic.columnconfigure(0, weight=1)
        etiket(ic, "Yeni harcama", F_KART_BASLIK).grid(row=0, column=0, sticky="w")

        etiket(ic, "Kategori", F_KUCUK, SOLUK).grid(row=1, column=0, sticky="w", pady=(12, 4))
        self.cipler = tk.Frame(ic, bg=KART)
        self.cipler.grid(row=2, column=0, sticky="ew")
        self.cipler.columnconfigure((0, 1), weight=1, uniform="cip")

        tutar_satiri = tk.Frame(ic, bg=KART)
        tutar_satiri.grid(row=3, column=0, sticky="ew", pady=(12, 0))
        tutar_satiri.columnconfigure(0, weight=3, uniform="t")
        tutar_satiri.columnconfigure(1, weight=4, uniform="t")
        etiket(tutar_satiri, "Tutar (TL)", F_KUCUK, SOLUK).grid(row=0, column=0, sticky="w")
        etiket(tutar_satiri, "Not (isteğe bağlı)", F_KUCUK, SOLUK).grid(row=0, column=1, sticky="w", padx=(10, 0))
        self.tutar_girisi = giris_kutusu(tutar_satiri, font=(F, 12, "bold"), width=8)
        self.tutar_girisi.grid(row=1, column=0, sticky="ew", ipady=7, pady=(3, 0))
        self.not_girisi = giris_kutusu(tutar_satiri, width=12)
        self.not_girisi.grid(row=1, column=1, sticky="nsew", ipady=7, pady=(3, 0), padx=(10, 0))
        for g in (self.tutar_girisi, self.not_girisi):
            g.bind("<Return>", lambda e: self.harcama_ekle())

        Buton(ic, "Harcama ekle", self.harcama_ekle, pady=10).grid(row=4, column=0, sticky="ew", pady=(14, 0))
        etiket(ic, "Tarih ve saat otomatik kaydedilir.", F_KUCUK, "#a3a6b8").grid(
            row=5, column=0, sticky="w", pady=(6, 0))

    def _kategori_karti(self, ust):
        dis, ic = kart(ust, pady=16)
        dis.pack(fill="both", expand=True, pady=(12, 0))
        baslik = tk.Frame(ic, bg=KART)
        baslik.pack(fill="x")
        etiket(baslik, "Kategorilere göre", F_KART_BASLIK).pack(side="left")
        etiket(ic, "Süzmek için bir kategoriye tıkla", F_KUCUK, "#a3a6b8").pack(anchor="w", pady=(0, 8))
        alan = tk.Frame(ic, bg=KART)
        alan.pack(fill="both", expand=True)
        self.ozet_tuval = tk.Canvas(alan, bg=KART, highlightthickness=0, height=60)
        self.ozet_kaydirma = ttk.Scrollbar(alan, orient="vertical", command=self.ozet_tuval.yview,
                                           style="Ince.Vertical.TScrollbar")
        self.ozet_tuval.configure(yscrollcommand=self.ozet_kaydirma.set)
        self.ozet_tuval.pack(side="left", fill="both", expand=True)
        self.ozet_tuval.bind("<Configure>", lambda e: self._ozeti_ciz())
        self.ozet_tuval.bind("<Button-1>", self._ozet_tiklandi)
        self.ozet_tuval.bind("<MouseWheel>", lambda e: self.ozet_tuval.yview_scroll(-e.delta // 120, "units"))

    def _tablo_karti(self, ust):
        dis, ic = kart(ust, padx=22, pady=18)
        dis.grid(row=0, column=1, sticky="nsew")
        ic.columnconfigure(0, weight=1)
        ic.rowconfigure(1, weight=1)

        baslik = tk.Frame(ic, bg=KART)
        baslik.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        etiket(baslik, "Harcamalar", F_KART_BASLIK).pack(side="left")
        self.filtre_cipi = Buton(baslik, "", self.filtreyi_kaldir, "ikincil", font=F_KUCUK, padx=10, pady=3)

        kolonlar = ("tarih", "saat", "kategori", "not", "tutar")
        self.tablo = ttk.Treeview(ic, columns=kolonlar, show="headings", selectmode="browse",
                                  style="Duz.Treeview")
        for kolon, yazi, gen, hiza, esne in [
            ("tarih", "TARİH", 100, "w", False), ("saat", "SAAT", 60, "w", False),
            ("kategori", "KATEGORİ", 150, "w", False), ("not", "NOT", 180, "w", True),
            ("tutar", "TUTAR", 120, "e", False),
        ]:
            self.tablo.heading(kolon, text=yazi, anchor=hiza)
            self.tablo.column(kolon, width=gen, minwidth=50, anchor=hiza, stretch=esne)
        self.tablo.tag_configure("cift", background="#fafbfd")
        self.tablo.grid(row=1, column=0, sticky="nsew")
        kaydirma = ttk.Scrollbar(ic, orient="vertical", command=self.tablo.yview,
                                 style="Ince.Vertical.TScrollbar")
        kaydirma.grid(row=1, column=1, sticky="ns", padx=(6, 0))
        self.tablo.configure(yscrollcommand=kaydirma.set)
        self.tablo.bind("<Double-1>", lambda e: self.harcama_duzenle())
        self.tablo.bind("<Delete>", lambda e: self.harcama_sil())

        self.bos_yazi = etiket(ic, "Bu dönemde henüz harcama yok.\nSoldan ilk harcamanı ekleyebilirsin.",
                               F_NORMAL, "#a3a6b8", justify="center")

        tk.Frame(ic, bg=CIZGI, height=1).grid(row=2, column=0, columnspan=2, sticky="ew", pady=(10, 12))
        alt = tk.Frame(ic, bg=KART)
        alt.grid(row=3, column=0, columnspan=2, sticky="ew")
        Buton(alt, "Düzenle", self.harcama_duzenle, "gri").pack(side="left")
        Buton(alt, "Sil", self.harcama_sil, "tehlike").pack(side="left", padx=8)
        self.toplam_etiketi = etiket(alt, "", (F, 17, "bold"), ANA)
        self.toplam_etiketi.pack(side="right")
        self.toplam_baslik = etiket(alt, "", F_NORMAL, SOLUK)
        self.toplam_baslik.pack(side="right", padx=(0, 10))

    # ------------------------------------------------------------ yardımcılar

    def renk(self, kategori_id):
        ids = sorted(k["id"] for k in self.kategori_listesi)
        sira = ids.index(kategori_id) if kategori_id in ids else kategori_id
        return KATEGORI_RENKLERI[sira % len(KATEGORI_RENKLERI)]

    def kategori(self, kategori_id):
        return next((k for k in self.kategori_listesi if k["id"] == kategori_id), None)

    def aralik(self, gun=None):
        bas, bit = donem_araligi(self.tur, gun or self.gun)
        return bas.strftime(DB_FORMAT), bit.strftime(DB_FORMAT)

    # ------------------------------------------------------------ dönem

    def tur_degisti(self, tur):
        self.tur = tur
        self.yenile()

    def kaydir(self, yon):
        self.gun = donem_kaydir(self.tur, self.gun, yon)
        self.yenile()

    def bugune(self):
        self.gun = date.today()
        self.yenile()

    # ------------------------------------------------------------ yenileme

    def yenile(self):
        self.kategori_listesi = self.db.kategoriler(self.kid)
        if self.secili_kategori_id not in [k["id"] for k in self.kategori_listesi]:
            self.secili_kategori_id = self.kategori_listesi[0]["id"] if self.kategori_listesi else None
        if self.filtre_kategori_id and not self.kategori(self.filtre_kategori_id):
            self.filtre_kategori_id = None

        _, bit_dt = donem_araligi(self.tur, self.gun)
        simdiki_donem = bit_dt > datetime.now()
        self.donem_yazisi.config(text=donem_etiketi(self.tur, self.gun))
        self.ileri.etkin(not simdiki_donem)
        if simdiki_donem:
            self.bugune_don.pack_forget()
        elif not self.bugune_don.winfo_ismapped():
            self.bugune_don.pack(side="left", padx=(10, 0))

        self._cipleri_ciz()
        self._istatistikleri_guncelle()
        self._tabloyu_doldur()
        self._ozet = self.db.kategori_ozeti(self.kid, *self.aralik())
        self._ozeti_ciz()

    def _cipleri_ciz(self):
        for w in self.cipler.winfo_children():
            w.destroy()
        ogeler = self.kategori_listesi + [None]
        for i, k in enumerate(ogeler):
            if k is None:
                cip = Buton(self.cipler, "+ Yeni kategori", self.kategori_ekle, "ikincil",
                            font=F_KUCUK, padx=8, pady=6)
            else:
                secili = k["id"] == self.secili_kategori_id
                renk = self.renk(k["id"])
                cip = tk.Label(self.cipler, text=k["isim"], font=(F, 9, "bold") if secili else F_KUCUK,
                               bg=renk if secili else ZEMIN, fg="white" if secili else YAZI,
                               padx=8, pady=6, cursor="hand2")
                cip.bind("<Button-1>", lambda e, kid=k["id"]: self._kategori_sec(kid))
            cip.grid(row=i // 2, column=i % 2, sticky="ew", padx=(0 if i % 2 == 0 else 3, 3 if i % 2 == 0 else 0),
                     pady=3)

    def _kategori_sec(self, kategori_id):
        self.secili_kategori_id = kategori_id
        self._cipleri_ciz()
        self.tutar_girisi.focus_set()

    def _istatistikleri_guncelle(self):
        bas, bit = self.aralik()
        toplam, adet = self.db.donem_toplami(self.kid, bas, bit)
        onceki_toplam, _ = self.db.donem_toplami(self.kid, *self.aralik(donem_kaydir(self.tur, self.gun, -1)))
        onceki_adi = {GUNLUK: "önceki gün", HAFTALIK: "önceki hafta", AYLIK: "önceki ay"}[self.tur]

        # 1) toplam ve önceki dönemle karşılaştırma
        _, bit_dt = donem_araligi(self.tur, self.gun)
        devam_ediyor = bit_dt > datetime.now()
        if onceki_toplam and devam_ediyor:
            # dönem bitmediği için yüzde kıyas yanıltıcı olur, sadece önceki toplamı göster
            alt, alt_renk = f"{onceki_adi.capitalize()}: {kurus_to_tl(onceki_toplam)}", SOLUK
        elif onceki_toplam:
            fark = (toplam - onceki_toplam) * 100 / onceki_toplam
            ok = "▲" if fark > 0 else "▼" if fark < 0 else "="
            alt = f"{ok} %{abs(fark):.0f}  ·  {onceki_adi}: {kurus_to_tl(onceki_toplam)}"
            alt_renk = KIRMIZI if fark > 0 else YESIL if fark < 0 else SOLUK
        else:
            alt, alt_renk = f"{onceki_adi.capitalize()} harcama yok", SOLUK
        self.istat1.ayarla("Toplam harcama", kurus_to_tl(toplam), alt, alt_renk)

        # 2) en çok harcanan kategori
        ozet = [o for o in self.db.kategori_ozeti(self.kid, bas, bit) if o["toplam"] > 0]
        if ozet:
            en = ozet[0]
            self.istat2.ayarla("En çok harcanan", en["isim"],
                               f"{kurus_to_tl(en['toplam'])}  ·  %{en['toplam'] * 100 / toplam:.0f} pay",
                               deger_renk=self.renk(en["id"]))
        else:
            self.istat2.ayarla("En çok harcanan", "—", "Henüz harcama yok")

        # 3) günlük modda işlem sayısı, diğerlerinde günlük ortalama
        if self.tur == GUNLUK:
            ort = kurus_to_tl(toplam // adet) if adet else "—"
            self.istat3.ayarla("Harcama sayısı", str(adet), f"Harcama başına ortalama: {ort}")
        else:
            bas_dt, bit_dt = donem_araligi(self.tur, self.gun)
            yarin = datetime.combine(date.today() + timedelta(days=1), time())
            gun_sayisi = max(1, (min(bit_dt, yarin) - bas_dt).days)
            self.istat3.ayarla("Günlük ortalama", kurus_to_tl(toplam // gun_sayisi),
                               f"{adet} harcama  ·  {gun_sayisi} gün")

    def _tabloyu_doldur(self):
        self.tablo.delete(*self.tablo.get_children())
        kayitlar = self.db.harcamalar(self.kid, *self.aralik(), kategori_id=self.filtre_kategori_id)
        self._kayitlar = {str(h["id"]): h for h in kayitlar}
        toplam = 0
        for i, h in enumerate(kayitlar):
            tarih, saat = tarih_saat_ayir(h["tarih_saat"])
            self.tablo.insert("", "end", iid=str(h["id"]), tags=("cift",) if i % 2 else (),
                              values=(tarih, saat, h["kategori"], h["aciklama"], kurus_to_tl(h["tutar"])))
            toplam += h["tutar"]

        if kayitlar:
            self.bos_yazi.place_forget()
        else:
            self.bos_yazi.place(relx=0.5, rely=0.42, anchor="center")

        filtre = self.kategori(self.filtre_kategori_id) if self.filtre_kategori_id else None
        if filtre:
            self.filtre_cipi.config(text=f"{filtre['isim']}  ✕")
            self.filtre_cipi.pack(side="left", padx=10)
            self.toplam_baslik.config(text=f"{len(kayitlar)} harcama  ·  {filtre['isim']} toplamı")
        else:
            self.filtre_cipi.pack_forget()
            self.toplam_baslik.config(text=f"{len(kayitlar)} harcama  ·  TOPLAM")
        self.toplam_etiketi.config(text=kurus_to_tl(toplam))

    def _ozeti_ciz(self):
        t = self.ozet_tuval
        t.delete("all")
        g = max(t.winfo_width(), 200)
        dolu = [o for o in self._ozet if o["toplam"] > 0]
        genel = sum(o["toplam"] for o in dolu)
        self._ozet_satirlari = []
        if not dolu:
            t.create_text(g // 2, 40, text="Bu dönemde harcama yok", fill="#a3a6b8", font=F_NORMAL)
            t.configure(scrollregion=(0, 0, g, 80))
            self.ozet_kaydirma.pack_forget()
            return

        y = 2
        for o in dolu:
            limit_var = self.tur == AYLIK and o["aylik_limit"]
            yukseklik = 56 if limit_var else 42
            if o["id"] == self.filtre_kategori_id:
                t.create_rectangle(0, y, g, y + yukseklik - 4, fill=ANA_ACIK, outline="")
            renk = self.renk(o["id"])
            yuzde = o["toplam"] * 100 / genel
            t.create_oval(8, y + 7, 16, y + 15, fill=renk, outline="")
            isim = t.create_text(24, y + 11, text=o["isim"], anchor="w", font=F_NORMAL, fill=YAZI)
            sag_kenar = t.bbox(isim)[2] if t.bbox(isim) else 120
            t.create_text(sag_kenar + 6, y + 11, text=f"%{yuzde:.0f}", anchor="w", font=F_KUCUK, fill=SOLUK)
            t.create_text(g - 8, y + 11, text=kurus_to_tl(o["toplam"]), anchor="e", font=F_KALIN, fill=YAZI)

            bar_y, bas_x, bit_x = y + 28, 10, g - 10
            t.create_line(bas_x, bar_y, bit_x, bar_y, width=6, capstyle="round", fill=ZEMIN)
            dolu_x = bas_x + (bit_x - bas_x) * min(yuzde, 100) / 100
            asim = limit_var and o["toplam"] > o["aylik_limit"]
            if dolu_x > bas_x + 1:
                t.create_line(bas_x, bar_y, dolu_x, bar_y, width=6, capstyle="round",
                              fill=KIRMIZI if asim else renk)
            if limit_var:
                oran = o["toplam"] * 100 / o["aylik_limit"]
                r = KIRMIZI if oran > 100 else TURUNCU if oran >= 80 else SOLUK
                t.create_text(10, y + 43, anchor="w", font=F_KUCUK, fill=r,
                              text=f"Aylık limit {kurus_to_tl(o['aylik_limit'])}  ·  %{oran:.0f} kullanıldı")
            self._ozet_satirlari.append((y, y + yukseklik, o["id"]))
            y += yukseklik
        # sığmıyorsa kaydırma çubuğunu göster
        if y > t.winfo_height() + 2:
            if not self.ozet_kaydirma.winfo_ismapped():
                self.ozet_kaydirma.pack(side="right", fill="y", padx=(4, 0))
        else:
            self.ozet_kaydirma.pack_forget()
        t.configure(scrollregion=(0, 0, g, y))

    def _ozet_tiklandi(self, olay):
        y = self.ozet_tuval.canvasy(olay.y)
        for bas, bit, kid in self._ozet_satirlari:
            if bas <= y < bit:
                self.filtre_kategori_id = None if self.filtre_kategori_id == kid else kid
                self._tabloyu_doldur()
                self._ozeti_ciz()
                return

    def filtreyi_kaldir(self):
        self.filtre_kategori_id = None
        self._tabloyu_doldur()
        self._ozeti_ciz()

    # ------------------------------------------------------------ eylemler

    def harcama_ekle(self):
        kategori = self.kategori(self.secili_kategori_id)
        if kategori is None:
            messagebox.showwarning("Kategori seç", "Önce bir kategori seç ya da yeni kategori ekle.")
            return
        try:
            tutar = tl_to_kurus(self.tutar_girisi.get())
            self.db.harcama_ekle(self.kid, kategori["id"], tutar, self.not_girisi.get())
        except VeritabaniHatasi as h:
            messagebox.showwarning("Eklenemedi", str(h))
            return
        self.tutar_girisi.delete(0, "end")
        self.not_girisi.delete(0, "end")
        self.tutar_girisi.focus_set()
        # yeni harcama görünsün diye bugüne dön
        self.gun = date.today()
        self.yenile()
        self._limit_uyarisi(kategori)

    def _limit_uyarisi(self, kategori):
        limit = kategori.get("aylik_limit")
        if not limit:
            return
        bu_ay = self.db.aylik_kategori_toplami(self.kid, kategori["id"])
        oran = bu_ay * 100 / limit
        if oran > 100:
            messagebox.showwarning(
                "Limit aşıldı",
                f"'{kategori['isim']}' için bu ayki limitini aştın!\n\n"
                f"Harcanan: {kurus_to_tl(bu_ay)}\nLimit: {kurus_to_tl(limit)}")
        elif oran >= 80:
            messagebox.showinfo(
                "Limite yaklaşıyorsun",
                f"'{kategori['isim']}' için bu ayki limitinin %{oran:.0f}'ini kullandın.\n\n"
                f"Kalan: {kurus_to_tl(limit - bu_ay)}")

    def kategori_ekle(self):
        sonuc = KategoriEkleDiyalog(self).goster()
        if not sonuc:
            return
        isim, limit = sonuc
        try:
            yeni_id = self.db.kategori_ekle(self.kid, isim, limit)
        except VeritabaniHatasi as h:
            messagebox.showwarning("Eklenemedi", str(h))
            return
        self.secili_kategori_id = yeni_id
        self.yenile()
        self.tutar_girisi.focus_set()

    def kategorileri_yonet(self):
        pencere = KategoriYonetDiyalog(self, self.db, self.kid)
        pencere.goster()
        if pencere.degisti:
            self.yenile()

    def _secili_harcama(self):
        secim = self.tablo.selection()
        if not secim:
            messagebox.showinfo("Seçim yok", "Önce tablodan bir harcama seç.")
            return None
        return self._kayitlar.get(secim[0])

    def harcama_duzenle(self):
        harcama = self._secili_harcama()
        if not harcama:
            return
        sonuc = HarcamaDuzenleDiyalog(self, self.kategori_listesi, harcama).goster()
        if not sonuc:
            return
        kategori_id, tutar, aciklama = sonuc
        try:
            self.db.harcama_guncelle(self.kid, harcama["id"], kategori_id, tutar, aciklama)
        except VeritabaniHatasi as h:
            messagebox.showwarning("Kaydedilemedi", str(h))
            return
        self.yenile()

    def harcama_sil(self):
        harcama = self._secili_harcama()
        if not harcama:
            return
        tarih, saat = tarih_saat_ayir(harcama["tarih_saat"])
        if messagebox.askyesno(
                "Harcamayı sil",
                f"{tarih} {saat} • {harcama['kategori']} • {kurus_to_tl(harcama['tutar'])}\n\n"
                "Bu harcama silinsin mi?"):
            self.db.harcama_sil(self.kid, harcama["id"])
            self.yenile()


# ============================================================ uygulama

class Uygulama:
    def __init__(self, db):
        self.db = db
        self.kok = tk.Tk()
        self.kok.title("Harcama Takipçisi")
        self.kok.geometry("1240x800")
        self.kok.minsize(1100, 720)
        stilleri_ayarla(self.kok)
        self.ekran = None
        self.giris_ekranina_gec()

    def _ekran_degistir(self, yeni):
        if self.ekran:
            self.ekran.destroy()
        self.ekran = yeni
        self.ekran.pack(fill="both", expand=True)

    def giris_ekranina_gec(self):
        self._ekran_degistir(GirisEkrani(self))

    def ana_ekrana_gec(self, kullanici):
        self._ekran_degistir(AnaEkran(self, kullanici))

    def cikis_yap(self):
        self.giris_ekranina_gec()

    def calistir(self):
        self.kok.mainloop()
