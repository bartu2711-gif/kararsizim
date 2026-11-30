# PROJE PLANI: [PROJE ADI — henüz belirlenmedi]

> Bu dosya Claude Code için hazırlanmış proje spesifikasyonudur. Proje adı henüz kesinleşmedi. Kodda ve dosya adlarında proje adını **geçirme**: Django proje paketi `config`, uygulamalar `accounts` ve `polls` olacak. Kullanıcıya görünen ad (navbar, `<title>`, footer) `settings.SITE_NAME` ayarından, bir template context processor ile okunacak; isim sonradan tek satırda değişsin.

---

## 0. Claude Code için çalışma kuralları

1. Bu dosyayı baştan sona oku, sonra **yalnızca sana söylenen fazı** uygula. Sonraki fazları kendiliğinden başlatma.
2. Faz bitince o fazın "Kabul kriterleri" listesini tek tek kontrol et, sonucu kısaca özetle ve dur.
3. Bu hedef **prototiptir**. Planda olmayan özellik, kütüphane veya soyutlama ekleme (DRF, Celery, Redis, npm/bundler, CSS framework, JS framework **yok**).
4. Kod, değişken, model ve dosya adları **İngilizce**; kullanıcıya görünen tüm metinler **Türkçe**.
5. Bir şey belirsizse veya planla çelişiyorsa tahmin yürütüp ilerleme; en basit seçeneği seç ve seçimini özetinde belirt. Büyük bir karar gerekiyorsa sor.
6. Vercel'in Python/Django desteği zamanla değişiyor. Deployment adımlarında Vercel'in **güncel** dokümanına bak; bu dosyadaki `vercel.json` örneği başlangıç noktasıdır, kesin çözüm değildir.
7. Her fazın sonunda uygulama yerelde `python manage.py runserver` ile çalışır durumda olmalı.

---

## 1. Proje özeti

Kullanıcıların kararsız kaldıkları konularda diğer kullanıcılara anket açtığı bir web uygulaması.

Örnek: "Bugün sinemaya mı gitsem, tiyatroya mı?" sorusu açılır, 2 ile 5 arasında seçenek eklenir (Sinema, Tiyatro, Evde dizi...). Diğer kullanıcılar anketleri görür ve oy verir.

---

## 2. Temel ürün kararları (değiştirme)

| Konu | Karar |
|---|---|
| Görünürlük | Her anket **herkese** açıktır. Gruplar, arkadaşlar, takip etme, özel anket **yoktur**. |
| Üyeliksiz kullanım | Üye olmayan ziyaretçi anketleri **görebilir ve oy verebilir**. |
| Anket oluşturma | Sadece üyeler. Üye olmayan "Anket oluştur" derse kayıt/giriş sayfasına yönlendirilir; giriş sonrası anket oluşturma sayfasına döner (`?next=`). |
| Seçenek sayısı | Her ankette **en az 2, en fazla 5** seçenek. |
| Kayıt alanları | E-posta, kullanıcı adı, parola. |
| Kimlik gösterimi | Anketlerde **kullanıcı adı** görünür. **E-posta hiçbir yerde (sayfa, JSON, hata mesajı, admin liste başlığı) herkese gösterilmez.** |
| Takip | **Takip/analitik mekanizması yok** (bkz. Bölüm 8). |
| Dil | Arayüz Türkçe. |

---

## 3. Teknoloji yığını

- **Backend:** Python 3.12+ ve Django (güncel kararlı sürüm). Django'nun yerleşik auth sistemi kullanılacak (Supabase Auth **kullanılmayacak**).
- **Veritabanı:** Supabase üzerindeki **Postgres**. Supabase'in JS/Python SDK'sı kullanılmayacak; Django ORM doğrudan Postgres'e bağlanır.
- **Frontend:** Django template'leri + düz HTML, CSS ve JavaScript (vanilla). Aynı repo içinde `templates/` ve `static/` klasörleri. Build adımı, npm, bundler yok.
- **Deployment:** Vercel (serverless Python).
- **Ek paketler (başlangıç):** `psycopg2-binary`, `dj-database-url`, `whitenoise`, `python-dotenv` (yerel geliştirme için). Sorun çıkarsa `psycopg[binary]` denenebilir.

### Serverless kısıtları (önemli)

- SQLite kullanma; dosya sistemi kalıcı değil. Tek veritabanı Supabase Postgres.
- Supabase bağlantısı için **connection pooler (transaction mode, port 6543)** kullan. Bu modda `DISABLE_SERVER_SIDE_CURSORS = True` ve `conn_max_age=0` ayarla.
- Migration'lar Vercel build'inde değil, **yerelden** çalıştırılır (`python manage.py migrate`). Yerelde direct connection (5432) çalışmazsa (IPv6 sorunu) Supabase'in **session pooler** adresini kullan.
- Static dosyalar WhiteNoise ile servis edilecek. `collectstatic`'in Vercel'de nasıl çalıştırılacağını güncel dokümana bakarak belirle; prototip için `staticfiles/` klasörünü repoya commit etmek kabul edilebilir geçici çözümdür.
- `ALLOWED_HOSTS` içine `.vercel.app` ve (varsa) özel alan adı; `CSRF_TRUSTED_ORIGINS` içine `https://*.vercel.app` eklenecek.

---

## 4. Repo yapısı

```
/
├── manage.py
├── config/                  # Django proje paketi (settings, urls, wsgi)
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py              # Vercel için `app = application` değişkeni de burada
│   └── context_processors.py  # SITE_NAME
├── accounts/                # Kullanıcı modeli, kayıt/giriş/çıkış
│   ├── models.py
│   ├── forms.py
│   ├── views.py
│   └── urls.py
├── polls/                   # Anket, seçenek, oy
│   ├── models.py
│   ├── forms.py
│   ├── views.py
│   ├── services.py          # create_poll, cast_vote, results
│   ├── urls.py
│   └── tests.py
├── templates/
│   ├── base.html
│   ├── accounts/            # register.html, login.html
│   └── polls/               # list.html, detail.html, create.html, _poll_card.html
├── static/
│   ├── css/style.css
│   └── js/
│       ├── poll_create.js   # dinamik seçenek ekle/çıkar
│       └── poll_vote.js     # oy verme + sonuç gösterme
├── requirements.txt
├── vercel.json
├── .env.example
├── .gitignore
└── README.md
```

---

## 5. Veri modeli

### accounts.User (`AbstractUser`'dan türer — **ilk migration'dan önce** tanımlanmalı, `AUTH_USER_MODEL = "accounts.User"`)

- `email`: EmailField, unique. Kaydedilmeden önce küçük harfe çevrilip boşlukları kırpılır; benzersizlik büyük/küçük harf duyarsız.
- `username`: 3–20 karakter, yalnızca harf (a-z), rakam ve alt çizgi. Büyük/küçük harf duyarsız benzersiz (ör. `UniqueConstraint(Lower("username"), name=...)`). Django'nun varsayılan username validator'ı yerine bu kural kullanılır.
- `USERNAME_FIELD = "email"`, `REQUIRED_FIELDS = ["username"]` (giriş e-posta + parola ile).
- `__str__` **username** döndürür (e-posta sızıntısını engellemek için).
- `first_name` / `last_name` kullanılmaz.

### polls.Poll

- `author`: FK → User, `on_delete=CASCADE`, `related_name="polls"`
- `question`: CharField(max_length=200), min 5 karakter (form seviyesinde)
- `created_at`: DateTimeField(auto_now_add=True, db_index=True)

### polls.Option

- `poll`: FK → Poll, `on_delete=CASCADE`, `related_name="options"`
- `text`: CharField(max_length=100)
- `position`: PositiveSmallIntegerField (0–4)
- Kısıt: `unique(poll, position)`

### polls.Vote

- `poll`: FK → Poll, `on_delete=CASCADE`
- `option`: FK → Option, `on_delete=CASCADE` (seçeneğin `poll`'u ile oyun `poll`'u aynı olmalı; servis katmanında doğrula)
- `user`: FK → User, `null=True`, `blank=True`, `on_delete=SET_NULL` (üyeliksiz oy → `NULL`)
- `created_at`: DateTimeField(auto_now_add=True)
- Kısıt: `UniqueConstraint(fields=["poll", "user"], condition=Q(user__isnull=False))` → üye başına ankete tek oy.
- Oyu kimin verdiği **hiçbir yerde herkese gösterilmez**; sadece toplam sayılar gösterilir.

---

## 6. Sayfalar ve rotalar

| Rota | Yöntem | Erişim | Açıklama |
|---|---|---|---|
| `/` | GET | Herkes | Anket listesi. `?sort=new` (varsayılan) veya `?sort=popular` (toplam oya göre). Sayfalama (sayfa başı 15). Her kart: soru, yazar kullanıcı adı, tarih, toplam oy, seçenekler. |
| `/polls/<id>/` | GET | Herkes | Anket detayı: oy verme arayüzü + sonuçlar. |
| `/polls/new/` | GET, POST | Sadece üye | Anket oluşturma formu. Üye değilse `/accounts/login/?next=/polls/new/`'e yönlendir. |
| `/polls/<id>/vote/` | POST (JSON) | Herkes | Oy verir. Gövde: `{"option_id": 12}`. Yanıt: güncel sonuçlar JSON (aşağıya bak). |
| `/polls/<id>/delete/` | POST | Sadece anket sahibi | Anketi siler. |
| `/accounts/register/` | GET, POST | Herkes | Kayıt (e-posta, kullanıcı adı, parola, parola tekrar). Başarılıysa otomatik giriş. |
| `/accounts/login/` | GET, POST | Herkes | E-posta + parola ile giriş. `next` parametresini destekle (güvenli yönlendirme: `url_has_allowed_host_and_scheme`). |
| `/accounts/logout/` | POST | Üye | Çıkış. |
| `/admin/` | — | Süper kullanıcı | Django admin (moderasyon için). |

### Oy verme JSON yanıtı

```json
{
  "poll_id": 7,
  "total_votes": 23,
  "chosen_option_id": 12,
  "options": [
    {"id": 12, "text": "Sinema", "votes": 14, "percent": 61},
    {"id": 13, "text": "Tiyatro", "votes": 9, "percent": 39}
  ]
}
```

Hata durumları: `400` (geçersiz seçenek), `404` (anket yok), `409` (üye zaten oy vermiş). Hata yanıtlarında yalnızca kısa Türkçe `{"error": "..."}` mesajı döner.

---

## 7. Davranış ve doğrulama kuralları

### Anket oluşturma
- Soru: 5–200 karakter, baş/son boşluklar kırpılır.
- Seçenek: en az 2, en fazla 5; her biri 1–100 karakter; boş seçenekler yok sayılır; aynı ankette tekrar eden seçenek (büyük/küçük harf duyarsız) reddedilir.
- Kurallar hem istemci (JS) hem **sunucu** tarafında uygulanır; sunucu tek gerçek otorite. Poll + Option kayıtları tek `transaction.atomic()` içinde oluşturulur.
- Formda "Seçenek ekle" butonu 5 seçeneğe kadar çalışır; 2'den fazla seçenek varken her seçenekte "Kaldır" butonu görünür. Başlangıçta 2 boş seçenek alanı gelir.

### Oy verme
- **Üye:** Ankete en fazla bir oy. Zaten oy vermişse `409`; sayfa oyunu ve sonuçları gösterir. Oyunu değiştirme prototipte **yok**.
- **Üyeliksiz ziyaretçi:** Sunucu ziyaretçiyi tanımlayamaz (bilinçli karar, takip yok). Tekrar oy vermeyi nazikçe engellemek için tarayıcının `localStorage`'ında `voted_polls` anahtarı tutulur (`{"7": 12}` = anket 7'de seçenek 12). Bu bilgi **sunucuya gönderilmez**. Kullanıcı bunu aşabilir; prototip için kabul edilebilir.
- Oy verince sonuçlar sayfa yenilenmeden gösterilir (`fetch` + DOM güncelleme). Seçilen seçenek vurgulanır.
- Oy vermemiş kişi "Oy vermeden sonuçları gör" bağlantısıyla sonuçları görebilir.
- Yüzdeler sunucuda hesaplanır, tam sayıya yuvarlanır. Hiç oy yoksa %0.

### Kayıt
- E-posta geçerli biçimde ve benzersiz olmalı.
- Kullanıcı adı Bölüm 5'teki kurala uymalı ve benzersiz olmalı.
- Parola: Django'nun varsayılan `AUTH_PASSWORD_VALIDATORS` ayarı (min 8 karakter vb.).
- "Bu e-posta zaten kayıtlı" mesajı prototipte gösterilebilir (hesap numaralandırma koruması sonraki aşama).
- Prototipte e-posta doğrulaması **yok**.

### Hata mesajları
Türkçe, kısa ve net. `LANGUAGE_CODE = "tr"`, `TIME_ZONE = "Europe/Istanbul"`.

---

## 8. Gizlilik ve güvenlik kuralları

**Takip yok:**
- Google Analytics, Meta Pixel, Vercel Analytics veya herhangi bir üçüncü taraf script **ekleme**.
- Google Fonts / harici CDN kullanma; **sistem font yığını** kullan (`system-ui, sans-serif`).
- IP adresi, user-agent, parmak izi veya konum **kaydetme**; veritabanında bunları tutan alan olmayacak.
- Üyeliksiz ziyaretçi için session oluşturma. Session çerezi yalnızca giriş yapan üyeler için. Django'nun CSRF çerezi güvenlik amaçlıdır ve kabul edilir.
- Hangi kullanıcının hangi seçeneğe oy verdiği herkese açık hiçbir sayfada/JSON'da yer almaz.

**Güvenlik:**
- Tüm POST istekleri CSRF korumalı (fetch isteklerinde `X-CSRFToken` başlığı).
- Django ORM dışında ham SQL yok; template'lerde otomatik escape açık, `|safe` kullanma.
- `SECRET_KEY`, veritabanı bilgileri sadece ortam değişkenlerinde; repoya commit **edilmez**.
- Production'da: `DEBUG=False`, `SECURE_SSL_REDIRECT` (Vercel proxy başlığına göre `SECURE_PROXY_SSL_HEADER`), `SESSION_COOKIE_SECURE=True`, `CSRF_COOKIE_SECURE=True`.
- Yetki: anket silme yalnızca sahibi tarafından; sunucuda kontrol edilir.
- **Supabase RLS (kritik):** Supabase `public` şemasındaki tabloları varsayılan olarak Data API üzerinden dışarı açabilir. Django'nun tüm tabloları (e-posta ve parola hash'i içeren `accounts_user` dahil) migration sonrası **Row Level Security etkinleştirilerek** korunmalı (policy yazma; Django `postgres` rolüyle bağlandığı için etkilenmez). Alternatif: Supabase panelinde Data API'yi tamamen kapat. Yeni tablo eklendiğinde tekrar uygula:

```sql
DO $$
DECLARE r record;
BEGIN
  FOR r IN SELECT tablename FROM pg_tables WHERE schemaname = 'public' LOOP
    EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', r.tablename);
  END LOOP;
END $$;
```

---

## 9. Ortam değişkenleri (`.env.example`)

```
DJANGO_SECRET_KEY=change-me
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,.vercel.app
SITE_NAME=PROJE ADI
# Vercel/runtime için: Supabase transaction pooler (port 6543)
DATABASE_URL=postgresql://postgres.xxxx:PASSWORD@aws-0-REGION.pooler.supabase.com:6543/postgres
# Yerel migration için (opsiyonel): direct veya session pooler
DIRECT_DATABASE_URL=postgresql://postgres:PASSWORD@db.xxxx.supabase.co:5432/postgres
```

`.env` dosyası `.gitignore`'da olmalı.

---

## 10. Fazlar

### FAZ 0 — Altyapı ve boş iskelet deploy

**Önce insanın yapması gerekenler** (Claude Code bunları yapamaz):
1. Supabase'de yeni proje oluştur; transaction pooler ve direct/session pooler bağlantı dizelerini al.
2. Boş bir GitHub reposu oluştur ve yerel klasöre bağla.
3. Vercel hesabında repoyu içe aktar ve ortam değişkenlerini (Bölüm 9) Vercel paneline gir.

**Claude Code görevleri:**
1. Sanal ortam, `requirements.txt`, `.gitignore`, `.env.example`, `README.md` (kurulum adımları dahil).
2. Django projesi `config` adıyla; `accounts` ve `polls` uygulamaları.
3. **Önce** `accounts.User` özel kullanıcı modelini yaz (Bölüm 5), `AUTH_USER_MODEL` ayarla, sonra ilk migration'ı oluştur.
4. `settings.py`: ortam değişkenlerinden okuma, `dj-database-url`, pooler ayarları, WhiteNoise, `LANGUAGE_CODE="tr"`, `TIME_ZONE`, `SITE_NAME` context processor.
5. `templates/base.html` (navbar: logo/ad, "Anket oluştur", giriş/kayıt veya kullanıcı adı/çıkış; boş içerik alanı; footer) ve `static/css/style.css` temel stil dosyası.
6. Geçici ana sayfa: "Merhaba" metni ve veritabanı bağlantısının çalıştığını gösteren küçük bir kontrol (ör. kullanıcı sayısı).
7. `vercel.json` + `wsgi.py` (`app = application`) ve ilk deploy.

**Kabul kriterleri:**
- [ ] Yerelde `runserver` ile ana sayfa açılıyor, veritabanı Supabase'e bağlı.
- [ ] Migration'lar Supabase'e uygulandı; RLS SQL'i çalıştırıldı.
- [ ] Vercel URL'sinde ana sayfa açılıyor ve CSS yükleniyor.
- [ ] Repoda hiçbir gizli bilgi yok.

---

### FAZ 1 — Kayıt, giriş, çıkış

**Görevler:**
1. Kayıt formu (e-posta, kullanıcı adı, parola, parola tekrar) ve doğrulamalar (Bölüm 7).
2. Giriş formu (e-posta + parola), `next` desteği, çıkış (POST).
3. Navbar durumları: ziyaretçi için "Giriş yap" / "Kayıt ol"; üye için kullanıcı adı + "Çıkış".
4. Form hataları Türkçe ve alan altında gösterilir.
5. Admin'de `User` yönetimi (liste başlığında e-posta **gösterme**, kullanıcı adı göster).
6. Bu faz için temel testler: kayıt başarılı, tekrar eden e-posta/kullanıcı adı (büyük/küçük harf farkıyla) reddedilir, geçersiz kullanıcı adı reddedilir.

**Kabul kriterleri:**
- [ ] Yeni hesap oluşturulabiliyor, otomatik giriş yapılıyor.
- [ ] `Ali` ve `ali` kullanıcı adları aynı kabul edilip ikinci kayıt reddediliyor.
- [ ] Çıkış sonrası navbar ziyaretçi haline dönüyor.
- [ ] `python manage.py test` geçiyor.

---

### FAZ 2 — Anket oluşturma ve listeleme

**Görevler:**
1. `Poll`, `Option` modelleri ve migration (RLS'i yeni tablolar için tekrar çalıştır).
2. `services.create_poll(author, question, options)` — atomic, doğrulamalı.
3. Anket oluşturma sayfası ve `poll_create.js` (2 başlangıç alanı, 5'e kadar ekleme, kaldırma).
4. Giriş yapmamış ziyaretçi `/polls/new/`'e gelirse giriş sayfasına yönlendir; giriş sonrası geri dön. Ana sayfada ziyaretçiye "Anket oluşturmak için üye ol" çağrısı göster.
5. Ana sayfa listesi: yeniden eskiye / en çok oy alana göre sıralama, sayfalama, `_poll_card.html` kartı (soru, `@kullanıcı_adı`, göreli veya basit tarih, seçenekler).
6. Anket detay sayfası (bu fazda sadece soru ve seçenekler, oy yok).
7. Admin'de Poll için `Option` inline'ı (`min_num=2`, `max_num=5`).
8. Testler: 1 veya 6 seçenekli anket reddedilir, tekrar eden seçenek reddedilir, ziyaretçi anket oluşturamaz.

**Kabul kriterleri:**
- [ ] Üye 2–5 seçenekli anket oluşturabiliyor; 1 veya 6 seçenek sunucuda reddediliyor.
- [ ] Ziyaretçi anketleri listede ve detayda görüyor, e-posta hiçbir yerde görünmüyor.
- [ ] Ziyaretçi "Anket oluştur"a tıklayınca girişe yönleniyor ve giriş sonrası forma dönüyor.
- [ ] Testler geçiyor.

---

### FAZ 3 — Oylama ve sonuçlar

**Görevler:**
1. `Vote` modeli, kısıtlar ve migration (RLS'i tekrar çalıştır).
2. `services.cast_vote(poll, option_id, user)` ve `services.get_results(poll)` (Bölüm 6'daki JSON biçimi).
3. `/polls/<id>/vote/` JSON endpoint'i (CSRF korumalı, üyeliksiz çalışır, üyede tek oy kuralı).
4. `poll_vote.js`: seçeneğe tıklayınca oy gönder, sonuç çubuklarını (yüzde + oy sayısı) sayfa yenilemeden göster; seçilen seçeneği vurgula.
5. Üyeliksiz ziyaretçi için `localStorage` (`voted_polls`) ile aynı tarayıcıda tekrar oyu engelle ve sonuçları doğrudan göster; üye için sunucudaki oya göre aynı görünüm.
6. "Oy vermeden sonuçları gör" bağlantısı.
7. Liste kartlarında toplam oy sayısı; `popular` sıralamasının çalışması.
8. Testler: üyeliksiz oy `user=NULL` kaydedilir; üye ikinci oyu `409` alır; başka ankete ait seçenek reddedilir; JSON yanıtında e-posta ve oy veren kimliği yok.

**Kabul kriterleri:**
- [ ] Ziyaretçi giriş yapmadan oy verebiliyor ve sonuçları anında görüyor.
- [ ] Üye aynı ankete ikinci kez oy veremiyor.
- [ ] Yüzdeler toplamda mantıklı (yuvarlama kaynaklı ±1 kabul), sıfır oyda hata yok.
- [ ] Sayfa yenilense bile oylanmış anket sonuç görünümünde açılıyor.
- [ ] Testler geçiyor.

---

### FAZ 4 — Cilalama, güvenlik ve yayına alma

**Görevler:**
1. Anket sahibi için "Sil" butonu (onay penceresi + POST); yetki kontrolü sunucuda.
2. Boş durumlar ("Henüz anket yok, ilk anketi sen aç"), 404 ve 500 sayfaları (Türkçe).
3. Mobil öncelikli, responsive arayüz; klavye ile gezinilebilirlik, form etiketleri, yeterli renk kontrastı, odak göstergeleri.
4. Güvenlik gözden geçirmesi: Bölüm 8'deki production ayarları, çerez bayrakları, `DEBUG=False` ile Vercel testi.
5. Üçüncü taraf istek olmadığını doğrula (tarayıcı ağ sekmesinde yalnızca kendi alan adı).
6. `README.md`: kurulum, ortam değişkenleri, migration ve RLS adımları, Vercel deploy notları.
7. Süper kullanıcı oluşturma ve admin üzerinden anket silme (moderasyon) denemesi.

**Kabul kriterleri:**
- [ ] Başkasının anketini silmeye çalışmak reddediliyor.
- [ ] Production'da (Vercel) kayıt → anket oluştur → oy ver → sonuç akışı uçtan uca çalışıyor.
- [ ] Hiçbir sayfada üçüncü taraf istek yok; e-posta hiçbir yerde sızmıyor.
- [ ] README ile sıfırdan kurulum yapılabiliyor.

---

### FAZ 5 — Prototip sonrası fikirler (şimdi YAPMA)

E-posta doğrulama ve parola sıfırlama, oy değiştirme, anketlere süre/kapanış tarihi, kullanıcı profil sayfası (kendi anketleri), anket arama, kategori/etiket, şikayet et butonu, hız sınırlama (rate limiting), kötüye kullanım önleme, karanlık tema, paylaşım bağlantısı/kartı.

---

## 11. Prototip kapsamı dışında (bilinçli olarak yok)

Takip etme/arkadaşlık, yorumlar, beğeniler, bildirimler, özel anketler, resimli seçenekler, çoklu seçim, sosyal giriş (Google vb.), mobil uygulama, analitik, reklam, ödeme, API anahtarları/halka açık API.

---

## 12. Varsayımlar ve açık kararlar

Bu noktalar planlanırken varsayılan olarak karara bağlandı; istersen değiştir:

1. **Üyeliksiz çoklu oy:** Takip olmadığı için sunucu ziyaretçiyi ayırt edemez. `localStorage` yaklaşımı yalnızca nazik bir engeldir; kötü niyetli biri tekrar oy verebilir. Anket sonuçlarına tam güvenilmesi gereken bir senaryo çıkarsa (ör. Faz 5'te) CAPTCHA veya hız sınırı eklenebilir.
2. **Giriş yöntemi:** Giriş e-posta + parola ile; kullanıcı adı sadece görünen isim.
3. **Oy değiştirme:** Prototipte yok.
4. **Sonuç görünürlüğü:** Oy vermeden de sonuçlar görülebilir.
5. **Proje adı:** Kararlaştırılınca yalnızca `SITE_NAME` ortam değişkeni ve README başlığı güncellenir.

---

## 13. Claude Code'a verilecek promptlar

Her faz için aşağıdaki şablonu kullan; sadece faz numarasını değiştir. Aynı oturumda birden fazla faz isteme; her faz bitince testleri/kabul kriterlerini kendin kontrol edip bir sonrakine geç.

**Şablon:**

```
PROJECT_PLAN.md dosyasını baştan sona oku. Sadece FAZ <N>'i uygula, diğer fazlara dokunma.
Planda olmayan özellik veya kütüphane ekleme. İşin bitince FAZ <N>'in kabul kriterlerini
tek tek kontrol et, ne yaptığını ve neyi nasıl doğruladığını kısaca özetle, sonra dur.
```

**Faz 0 için ek not:**

```
Supabase projesini, GitHub reposunu ve Vercel bağlantısını ben kurdum / kuracağım.
Bağlantı dizeleri .env dosyamda. Bu adımları senden istemiyorum; sadece kod ve
yapılandırma dosyalarını hazırla, benim yapmam gereken adımları listele.
```

**Faz 4 öncesi kontrol için:**

```
Bu noktaya kadar yapılan işi PROJECT_PLAN.md Bölüm 8 (gizlilik ve güvenlik) açısından incele.
Bulduğun ihlalleri veya riskleri listele, düzeltmeden önce bana göster.
```
