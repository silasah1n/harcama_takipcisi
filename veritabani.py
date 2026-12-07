"""
Harcama Takipçisi - Veritabanı katmanı (SQLite)

Tablolar:
    kullanicilar  -> giriş yapan kişiler (şifreler hash'lenmiş olarak saklanır)
    kategoriler   -> her kullanıcının kendi kategorileri (isteğe bağlı aylık limit)
    harcamalar    -> her harcama: tutar, not, tarih-saat

Tutarlar kuruş cinsinden tam sayı (INTEGER) olarak saklanır.
Böylece 0.1 + 0.2 gibi ondalık hesap hataları yaşanmaz.
"""

import hashlib
import hmac
import os
import sqlite3
from datetime import datetime

VARSAYILAN_DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "harcamalar.db")
TARIH_FORMATI = "%Y-%m-%d %H:%M:%S"

VARSAYILAN_KATEGORILER = ["Market", "Dışarıdan yemek", "Kıyafet", "Ulaşım", "Fatura"]


class VeritabaniHatasi(Exception):
    """Kullanıcıya gösterilebilecek anlaşılır hata mesajları için."""


# ---------------------------------------------------------------- yardımcılar

def tl_to_kurus(metin):
    """'600', '+600', '49,90', '1.250,50' gibi girişleri kuruşa çevirir."""
    if metin is None:
        raise VeritabaniHatasi("Tutar boş olamaz.")
    temiz = str(metin).strip().replace("TL", "").replace("₺", "").replace(" ", "")
    if temiz.startswith("+"):
        temiz = temiz[1:]
    if not temiz:
        raise VeritabaniHatasi("Tutar boş olamaz.")
    # Türkçe yazım: binlik ayırıcı nokta, ondalık virgül
    if "," in temiz:
        temiz = temiz.replace(".", "").replace(",", ".")
    try:
        deger = round(float(temiz) * 100)
    except ValueError:
        raise VeritabaniHatasi(f"'{metin}' geçerli bir tutar değil.")
    if deger <= 0:
        raise VeritabaniHatasi("Tutar sıfırdan büyük olmalı.")
    if deger > 100_000_000_00:
        raise VeritabaniHatasi("Tutar çok büyük.")
    return deger


def kurus_to_tl(kurus):
    """Kuruşu '1.250,50 TL' biçiminde yazıya çevirir."""
    tl, kr = divmod(int(kurus or 0), 100)
    return f"{tl:,}".replace(",", ".") + f",{kr:02d} TL"


def _sifre_hash(sifre, tuz=None):
    """PBKDF2-SHA256 ile şifre hash'i üretir. Şifrenin kendisi asla saklanmaz."""
    if tuz is None:
        tuz = os.urandom(16)
    ozet = hashlib.pbkdf2_hmac("sha256", sifre.encode("utf-8"), tuz, 200_000)
    return tuz.hex() + "$" + ozet.hex()


def _sifre_dogru_mu(sifre, kayitli):
    try:
        tuz_hex, _ = kayitli.split("$", 1)
    except ValueError:
        return False
    yeni = _sifre_hash(sifre, bytes.fromhex(tuz_hex))
    return hmac.compare_digest(yeni, kayitli)


def ay_araligi(yil, ay):
    """Verilen ayın başlangıç ve bitiş zamanını (bitiş hariç) döndürür."""
    bas = datetime(yil, ay, 1)
    bit = datetime(yil + 1, 1, 1) if ay == 12 else datetime(yil, ay + 1, 1)
    return bas.strftime(TARIH_FORMATI), bit.strftime(TARIH_FORMATI)


# ---------------------------------------------------------------- veritabanı

class Veritabani:
    def __init__(self, yol=VARSAYILAN_DB):
        self.baglanti = sqlite3.connect(yol)
        self.baglanti.row_factory = sqlite3.Row
        self.baglanti.execute("PRAGMA foreign_keys = ON")
        self._tablolari_olustur()

    def kapat(self):
        self.baglanti.close()

    def _tablolari_olustur(self):
        self.baglanti.executescript(
            """
            CREATE TABLE IF NOT EXISTS kullanicilar (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                ad             TEXT NOT NULL,
                soyad          TEXT NOT NULL,
                kullanici_adi  TEXT NOT NULL UNIQUE COLLATE NOCASE,
                sifre_hash     TEXT NOT NULL,
                olusturma      TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS kategoriler (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                kullanici_id  INTEGER NOT NULL REFERENCES kullanicilar(id) ON DELETE CASCADE,
                isim          TEXT NOT NULL,
                aylik_limit   INTEGER,              -- kuruş, NULL = limit yok
                UNIQUE (kullanici_id, isim)
            );

            CREATE TABLE IF NOT EXISTS harcamalar (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                kullanici_id  INTEGER NOT NULL REFERENCES kullanicilar(id) ON DELETE CASCADE,
                kategori_id   INTEGER NOT NULL REFERENCES kategoriler(id) ON DELETE CASCADE,
                tutar         INTEGER NOT NULL CHECK (tutar > 0),   -- kuruş
                aciklama      TEXT NOT NULL DEFAULT '',
                tarih_saat    TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_harcama_kullanici_tarih
                ON harcamalar (kullanici_id, tarih_saat);

            -- Veriyi numarayla saklayıp isimle göstermek için hazır görünüm (view).
            -- DB Browser'da tablolar listesinde 'harcama_listesi' olarak görünür.
            CREATE VIEW IF NOT EXISTS harcama_listesi AS
            SELECT h.id,
                   u.kullanici_adi,
                   u.ad || ' ' || u.soyad                    AS ad_soyad,
                   k.isim                                    AS kategori,
                   printf('%.2f', h.tutar / 100.0)           AS tutar_tl,
                   h.aciklama                                AS notu,
                   substr(h.tarih_saat, 9, 2) || '.' || substr(h.tarih_saat, 6, 2) || '.' ||
                   substr(h.tarih_saat, 1, 4)                AS tarih,
                   substr(h.tarih_saat, 12, 5)               AS saat
            FROM harcamalar h
            JOIN kullanicilar u ON u.id = h.kullanici_id
            JOIN kategoriler  k ON k.id = h.kategori_id
            ORDER BY h.tarih_saat DESC;
            """
        )
        self.baglanti.commit()

    # ------------------------------------------------------------ kullanıcılar

    def kayit_ol(self, ad, soyad, kullanici_adi, sifre):
        ad, soyad, kullanici_adi = ad.strip(), soyad.strip(), kullanici_adi.strip()
        if not (ad and soyad and kullanici_adi):
            raise VeritabaniHatasi("Ad, soyad ve kullanıcı adı boş olamaz.")
        if len(sifre) < 4:
            raise VeritabaniHatasi("Şifre en az 4 karakter olmalı.")
        try:
            imlec = self.baglanti.execute(
                "INSERT INTO kullanicilar (ad, soyad, kullanici_adi, sifre_hash, olusturma) "
                "VALUES (?, ?, ?, ?, ?)",
                (ad, soyad, kullanici_adi, _sifre_hash(sifre), datetime.now().strftime(TARIH_FORMATI)),
            )
        except sqlite3.IntegrityError:
            raise VeritabaniHatasi("Bu kullanıcı adı zaten alınmış.")
        kullanici_id = imlec.lastrowid
        for isim in VARSAYILAN_KATEGORILER:
            self.baglanti.execute(
                "INSERT INTO kategoriler (kullanici_id, isim) VALUES (?, ?)", (kullanici_id, isim)
            )
        self.baglanti.commit()
        return self.kullanici_getir(kullanici_id)

    def giris_yap(self, kullanici_adi, sifre):
        satir = self.baglanti.execute(
            "SELECT * FROM kullanicilar WHERE kullanici_adi = ?", (kullanici_adi.strip(),)
        ).fetchone()
        if satir is None or not _sifre_dogru_mu(sifre, satir["sifre_hash"]):
            raise VeritabaniHatasi("Kullanıcı adı veya şifre hatalı.")
        return dict(satir)

    def kullanici_getir(self, kullanici_id):
        satir = self.baglanti.execute(
            "SELECT * FROM kullanicilar WHERE id = ?", (kullanici_id,)
        ).fetchone()
        return dict(satir) if satir else None

    # ------------------------------------------------------------ kategoriler

    def kategoriler(self, kullanici_id):
        return [
            dict(s)
            for s in self.baglanti.execute(
                "SELECT * FROM kategoriler WHERE kullanici_id = ? ORDER BY isim COLLATE NOCASE",
                (kullanici_id,),
            )
        ]

    def kategori_ekle(self, kullanici_id, isim, aylik_limit_kurus=None):
        isim = isim.strip()
        if not isim:
            raise VeritabaniHatasi("Kategori adı boş olamaz.")
        if len(isim) > 40:
            raise VeritabaniHatasi("Kategori adı en fazla 40 karakter olabilir.")
        mevcut = self.baglanti.execute(
            "SELECT 1 FROM kategoriler WHERE kullanici_id = ? AND lower(isim) = lower(?)",
            (kullanici_id, isim),
        ).fetchone()
        if mevcut:
            raise VeritabaniHatasi(f"'{isim}' kategorisi zaten var.")
        imlec = self.baglanti.execute(
            "INSERT INTO kategoriler (kullanici_id, isim, aylik_limit) VALUES (?, ?, ?)",
            (kullanici_id, isim, aylik_limit_kurus),
        )
        self.baglanti.commit()
        return imlec.lastrowid

    def kategori_limit_ayarla(self, kullanici_id, kategori_id, aylik_limit_kurus):
        self.baglanti.execute(
            "UPDATE kategoriler SET aylik_limit = ? WHERE id = ? AND kullanici_id = ?",
            (aylik_limit_kurus, kategori_id, kullanici_id),
        )
        self.baglanti.commit()

    def kategori_harcama_sayisi(self, kullanici_id, kategori_id):
        return self.baglanti.execute(
            "SELECT COUNT(*) FROM harcamalar WHERE kullanici_id = ? AND kategori_id = ?",
            (kullanici_id, kategori_id),
        ).fetchone()[0]

    def kategori_sil(self, kullanici_id, kategori_id):
        """Kategoriyi ve ona ait tüm harcamaları siler."""
        self.baglanti.execute(
            "DELETE FROM kategoriler WHERE id = ? AND kullanici_id = ?", (kategori_id, kullanici_id)
        )
        self.baglanti.commit()

    # ------------------------------------------------------------ harcamalar

    def harcama_ekle(self, kullanici_id, kategori_id, tutar_kurus, aciklama="", tarih_saat=None):
        self._kategori_kontrol(kullanici_id, kategori_id)
        if tarih_saat is None:
            tarih_saat = datetime.now()
        imlec = self.baglanti.execute(
            "INSERT INTO harcamalar (kullanici_id, kategori_id, tutar, aciklama, tarih_saat) "
            "VALUES (?, ?, ?, ?, ?)",
            (kullanici_id, kategori_id, tutar_kurus, aciklama.strip(), tarih_saat.strftime(TARIH_FORMATI)),
        )
        self.baglanti.commit()
        return imlec.lastrowid

    def harcama_guncelle(self, kullanici_id, harcama_id, kategori_id, tutar_kurus, aciklama):
        self._kategori_kontrol(kullanici_id, kategori_id)
        self.baglanti.execute(
            "UPDATE harcamalar SET kategori_id = ?, tutar = ?, aciklama = ? "
            "WHERE id = ? AND kullanici_id = ?",
            (kategori_id, tutar_kurus, aciklama.strip(), harcama_id, kullanici_id),
        )
        self.baglanti.commit()

    def harcama_sil(self, kullanici_id, harcama_id):
        self.baglanti.execute(
            "DELETE FROM harcamalar WHERE id = ? AND kullanici_id = ?", (harcama_id, kullanici_id)
        )
        self.baglanti.commit()

    def harcamalar(self, kullanici_id, baslangic=None, bitis=None, kategori_id=None):
        sorgu = (
            "SELECT h.id, h.tutar, h.aciklama, h.tarih_saat, h.kategori_id, k.isim AS kategori "
            "FROM harcamalar h JOIN kategoriler k ON k.id = h.kategori_id "
            "WHERE h.kullanici_id = ?"
        )
        param = [kullanici_id]
        if baslangic:
            sorgu += " AND h.tarih_saat >= ?"
            param.append(baslangic)
        if bitis:
            sorgu += " AND h.tarih_saat < ?"
            param.append(bitis)
        if kategori_id:
            sorgu += " AND h.kategori_id = ?"
            param.append(kategori_id)
        sorgu += " ORDER BY h.tarih_saat DESC, h.id DESC"
        return [dict(s) for s in self.baglanti.execute(sorgu, param)]

    def kategori_ozeti(self, kullanici_id, baslangic=None, bitis=None):
        """Her kategori için toplam, adet ve limit bilgisini döndürür (büyükten küçüğe)."""
        kosul, param = "", [kullanici_id]
        if baslangic:
            kosul += " AND h.tarih_saat >= ?"
            param.append(baslangic)
        if bitis:
            kosul += " AND h.tarih_saat < ?"
            param.append(bitis)
        param.append(kullanici_id)
        sorgu = f"""
            SELECT k.id, k.isim, k.aylik_limit,
                   COALESCE(SUM(h.tutar), 0) AS toplam,
                   COUNT(h.id)               AS adet
            FROM kategoriler k
            LEFT JOIN harcamalar h
                   ON h.kategori_id = k.id AND h.kullanici_id = ? {kosul}
            WHERE k.kullanici_id = ?
            GROUP BY k.id
            ORDER BY toplam DESC, k.isim COLLATE NOCASE
        """
        return [dict(s) for s in self.baglanti.execute(sorgu, param)]

    def aylik_kategori_toplami(self, kullanici_id, kategori_id, an=None):
        an = an or datetime.now()
        bas, bit = ay_araligi(an.year, an.month)
        return self.baglanti.execute(
            "SELECT COALESCE(SUM(tutar), 0) FROM harcamalar "
            "WHERE kullanici_id = ? AND kategori_id = ? AND tarih_saat >= ? AND tarih_saat < ?",
            (kullanici_id, kategori_id, bas, bit),
        ).fetchone()[0]

    def harcama_olan_aylar(self, kullanici_id):
        """Harcama bulunan ayları ('2026-12' gibi) yeniden eskiye döndürür."""
        return [
            s[0]
            for s in self.baglanti.execute(
                "SELECT DISTINCT substr(tarih_saat, 1, 7) FROM harcamalar "
                "WHERE kullanici_id = ? ORDER BY 1 DESC",
                (kullanici_id,),
            )
        ]

    def donem_toplami(self, kullanici_id, baslangic, bitis):
        """Verilen aralıktaki toplam tutarı ve harcama sayısını döndürür."""
        satir = self.baglanti.execute(
            "SELECT COALESCE(SUM(tutar), 0), COUNT(*) FROM harcamalar "
            "WHERE kullanici_id = ? AND tarih_saat >= ? AND tarih_saat < ?",
            (kullanici_id, baslangic, bitis),
        ).fetchone()
        return satir[0], satir[1]

    def kullanici_sil(self, kullanici_adi):
        """Kullanıcıyı ve tüm verilerini siler (demo verisini sıfırlamak için)."""
        self.baglanti.execute("DELETE FROM kullanicilar WHERE kullanici_adi = ?", (kullanici_adi,))
        self.baglanti.commit()

    # ------------------------------------------------------------ iç kontroller

    def _kategori_kontrol(self, kullanici_id, kategori_id):
        var = self.baglanti.execute(
            "SELECT 1 FROM kategoriler WHERE id = ? AND kullanici_id = ?", (kategori_id, kullanici_id)
        ).fetchone()
        if not var:
            raise VeritabaniHatasi("Geçerli bir kategori seçmelisin.")
