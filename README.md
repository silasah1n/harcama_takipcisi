# 💸 Harcama Takipçisi

Harcamalarını kategorilere ayırarak kaydeden, aylık toplamları ve en çok neye para harcadığını gösteren bir masaüstü uygulaması.
**Python**, **Tkinter** ve **SQLite** ile yazıldı. Ek kütüphane gerektirmez.

<!-- Ekran görüntüsü eklemek için: görüntüyü "ekran.png" adıyla bu klasöre koy ve aşağıdaki satırın başındaki işaretleri kaldır -->
<!-- ![Ekran görüntüsü](ekran.png) -->

## Özellikler

- 🔐 **Kullanıcı hesabı:** kayıt olma ve giriş yapma. Şifreler PBKDF2-SHA256 ile hash'lenerek saklanır, düz metin olarak asla tutulmaz.
- 🗂️ **Kategoriler:** Market, Dışarıdan yemek gibi hazır kategoriler gelir, istediğin kadar yenisini eklersin.
- ➕ **Harcama ekleme:** tutar ve not girersin; **tarih ve saat otomatik** kaydedilir.
- ✏️ **Düzenleme ve silme:** yanlış girilen harcamalar düzeltilebilir (çift tıklama ya da Delete tuşu).
- 📅 **Günlük / Haftalık / Aylık görünüm:** ‹ › oklarıyla önceki ve sonraki günlere, haftalara, aylara geçiş.
- 📈 **Özet kartları:** toplam harcama, önceki dönemle karşılaştırma, en çok harcanan kategori ve günlük ortalama.
- 📊 **Kategori özeti:** her kategorinin toplamı, yüzdesi ve renkli çubuk grafiği. Bir kategoriye tıklayınca tablo o kategoriye göre süzülür.
- 🚨 **Aylık bütçe limiti:** limitin %80'ine gelince ve limiti aşınca uyarı verir.
- 👥 **Çoklu kullanıcı:** her kullanıcı yalnızca kendi verisini görür.

## Kurulum ve çalıştırma

Bilgisayarında **Python 3.9 veya üstü** olması yeterli ([python.org](https://www.python.org/downloads/)).
Windows'ta kurarken **"Add Python to PATH"** kutusunu işaretle.

```bash
git clone https://github.com/KULLANICI_ADIN/harcama-takipcisi.git
cd harcama-takipcisi
python main.py
```

### Örnek verilerle denemek için

```bash
python demo_veri.py
python main.py
```

Giriş bilgileri: kullanıcı adı **demo**, şifre **demo1234**

`demo_veri.py` her çalıştırıldığında demo kullanıcının son 3 aylık verisini bugüne göre yeniden oluşturur.

## Veritabanı nerede?

Veriler, program klasöründeki **`harcamalar.db`** dosyasında tutulur. Bu dosya ilk çalıştırmada otomatik oluşur.
İçine bakmak istersen ücretsiz [DB Browser for SQLite](https://sqlitebrowser.org/) programıyla açabilirsin.
Kişisel veri içerdiği için `.gitignore` sayesinde GitHub'a yüklenmez.

## Proje yapısı

```
harcama-takipcisi/
├── main.py          # Uygulamayı başlatır
├── arayuz.py        # Pencereler, butonlar, tablolar (Tkinter)
├── veritabani.py    # Tüm veritabanı işlemleri (SQLite)
├── demo_veri.py     # Örnek kullanıcı ve harcamalar oluşturur
└── harcamalar.db    # İlk çalıştırmada otomatik oluşur (GitHub'a yüklenmez)
```

## Veritabanı şeması

```
kullanicilar                 kategoriler                   harcamalar
─────────────                ─────────────                 ─────────────
id            ◄──────┐       id            ◄──────┐        id
ad                   ├────── kullanici_id         │        kullanici_id ───► kullanicilar.id
soyad                │       isim                 └─────── kategori_id
kullanici_adi        │       aylik_limit (kuruş)           tutar (kuruş)
sifre_hash           │                                     aciklama
olusturma            └──────────────────────────────────── tarih_saat
```

**Tasarım kararları**
- Tutarlar **kuruş cinsinden tam sayı** olarak saklanır. Ondalıklı sayılarda oluşan yuvarlama hataları (`0.1 + 0.2 = 0.30000000000000004`) böylece önlenir.
- Bir kategori silinince ona ait harcamalar da silinir (`ON DELETE CASCADE`). Uygulama bunu yapmadan önce kullanıcıdan onay alır.
- Tüm sorgular parametreli yazılmıştır (SQL injection'a karşı).
- Tarih filtrelemesi hızlı olsun diye `(kullanici_id, tarih_saat)` üzerinde index vardır.

## Kullanılan teknolojiler

- Python 3
- Tkinter / ttk (arayüz)
- SQLite3 (veritabanı)
- hashlib (şifre güvenliği)

## Geliştirme fikirleri

- [ ] Gelir kaydı ve "bu ay kalan para" hesabı
- [ ] Aylara göre harcama grafiği
- [ ] Koyu tema
- [ ] Tekrarlayan harcamalar (kira, abonelikler)
