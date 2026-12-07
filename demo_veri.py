"""
Uygulamayı denemek için örnek kullanıcı ve son 3 aylık gerçekçi harcamalar oluşturur.
Her çalıştırıldığında demo kullanıcıyı sıfırlayıp bugüne göre yeniden oluşturur.

    python demo_veri.py

Giriş bilgileri ->  kullanıcı adı: demo   şifre: demo1234
"""

import random
from datetime import date, datetime, timedelta

from veritabani import Veritabani

# kategori: (en az TL, en çok TL, olası notlar)
ORNEKLER = {
    "Market": (120, 950, ["Haftalık alışveriş", "Süt, ekmek, yumurta", "Meyve sebze", "Temizlik malzemesi", ""]),
    "Dışarıdan yemek": (90, 650, ["Öğle yemeği", "Pizza, arkadaşlarla", "Kahve", "Döner", "Burger", "Tatlı", ""]),
    "Ulaşım": (20, 180, ["İstanbulkart dolum", "Taksi", "Otobüs", ""]),
    "Kıyafet": (350, 2400, ["Kazak", "Ayakkabı", "Tişört", "Mont", ""]),
    "Kahve": (60, 160, ["Latte", "Filtre kahve", "Türk kahvesi", ""]),
}

# her ay sabit günlerde gelen faturalar: (ayın günü, not, en az TL, en çok TL)
FATURALAR = [(3, "İnternet", 380, 420), (12, "Elektrik", 450, 950),
             (18, "Telefon", 250, 300), (24, "Doğalgaz", 300, 1400)]


def rastgele_saat(gun, simdi):
    """O gün için 08:00 ile 22:59 arası (bugünse şu andan önce) rastgele bir zaman."""
    bas = datetime(gun.year, gun.month, gun.day, 8, 0)
    bit = datetime(gun.year, gun.month, gun.day, 22, 59)
    if gun == simdi.date():
        bit = min(bit, simdi - timedelta(minutes=5))
        if bit <= bas:                       # gece yarısından hemen sonra çalıştırılırsa
            bas = datetime(gun.year, gun.month, gun.day, 0, 0)
            bit = max(bas, simdi - timedelta(minutes=1))
    saniye = int((bit - bas).total_seconds())
    return bas + timedelta(seconds=random.randint(0, max(saniye, 0)))


def tutar(alt, ust):
    return random.randint(alt, ust) * 100 + random.choice([0, 0, 0, 50, 90])


def main():
    db = Veritabani()
    db.kullanici_sil("demo")
    kullanici = db.kayit_ol("Demo", "Kullanıcı", "demo", "demo1234")
    kid = kullanici["id"]

    db.kategori_ekle(kid, "Kahve")
    kat = {k["isim"]: k["id"] for k in db.kategoriler(kid)}
    db.kategori_limit_ayarla(kid, kat["Dışarıdan yemek"], 3500_00)
    db.kategori_limit_ayarla(kid, kat["Kıyafet"], 2500_00)
    db.kategori_limit_ayarla(kid, kat["Kahve"], 1200_00)

    def ekle(isim, gun, not_=None, alt=None, ust=None):
        a, u, notlar = ORNEKLER.get(isim, (0, 0, [""]))
        db.harcama_ekle(kid, kat[isim], tutar(alt or a, ust or u),
                        not_ if not_ is not None else random.choice(notlar),
                        rastgele_saat(gun, simdi))

    random.seed()
    simdi = datetime.now()
    bugun = date.today()

    for geri in range(90, -1, -1):
        gun = bugun - timedelta(days=geri)
        hafta_sonu = gun.weekday() >= 5

        if gun.weekday() in (1, 5) or random.random() < 0.12:        # salı/cumartesi market
            ekle("Market", gun)
        if random.random() < (0.75 if hafta_sonu else 0.45):
            ekle("Dışarıdan yemek", gun)
        if not hafta_sonu and random.random() < 0.6:
            ekle("Ulaşım", gun)
        if random.random() < 0.35:
            ekle("Kahve", gun)
        if random.random() < 0.04:
            ekle("Kıyafet", gun)
        for fatura_gunu, ad, alt, ust in FATURALAR:
            if gun.day == fatura_gunu:
                ekle("Fatura", gun, ad, alt, ust)

    # bugün ekranı boş görünmesin diye en az iki harcama
    bugun_bas = datetime.combine(bugun, datetime.min.time()).strftime("%Y-%m-%d %H:%M:%S")
    _, bugun_adet = db.donem_toplami(kid, bugun_bas, "9999")
    for isim in ["Kahve", "Dışarıdan yemek"][: max(0, 2 - bugun_adet)]:
        ekle(isim, bugun)

    toplam = len(db.harcamalar(kid))
    db.kapat()
    print(f"Demo veri oluşturuldu ({toplam} harcama).  Kullanıcı adı: demo   Şifre: demo1234")


if __name__ == "__main__":
    main()
