# Kararsizim

Kararsız kaldığın konularda diğer kullanıcılara anket açabildiğin bir web uygulaması. Herkes anketleri görebilir ve oy verebilir; anket açmak için üye olmak gerekir. Proje planı: [docs/PROJECT_PLAN.md](docs/PROJECT_PLAN.md).

**Yığın:** Django 6 (Python 3.14), Supabase Postgres (Django ORM ile doğrudan bağlantı), Django template'leri, düz CSS/JS, Vercel. Build adımı, npm veya harici script yok.

## Sıfırdan kurulum

### 1. Supabase

1. Supabase'de bir proje oluştur.
2. SQL Editor'de Django için ayrı bir rol aç (parolayı kendin üret):

   ```sql
   CREATE ROLE django_app WITH LOGIN PASSWORD 'GUCLU-BIR-PAROLA' CREATEDB;
   GRANT USAGE, CREATE ON SCHEMA public TO django_app;
   ```

   `CREATEDB` yalnızca testlerin `test_postgres` veritabanını oluşturabilmesi için gerekir.
3. **Connect** panelinden pooler adresini al. Kullanıcı adı `django_app.<PROJE_REF>` biçimindedir:
   - Transaction pooler (port **6543**) → `DATABASE_URL`
   - Session pooler (port **5432**) → `DIRECT_DATABASE_URL`

### 2. Yerel ortam

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env   # sonra .env içindeki değerleri doldur
python manage.py migrate
python manage.py enable_rls
python manage.py createsuperuser
python manage.py runserver
```

> Yerel `runserver` da Supabase'deki **canlı** veritabanını kullanır. Yerelde açtığın hesaplar ve anketler canlı sitede görünür.

## Ortam değişkenleri

| Değişken | Açıklama |
|---|---|
| `DJANGO_SECRET_KEY` | Django gizli anahtarı. Yerel ve production için farklı değerler kullan; repoya commit edilmez. |
| `DJANGO_DEBUG` | Yerelde `True`, production'da `False`. |
| `DJANGO_ALLOWED_HOSTS` | Virgülle ayrılmış host listesi (`.vercel.app` ve varsa özel alan adı). |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Varsayılan `https://*.vercel.app`. Özel alan adı eklenirse onu da ekle. |
| `SITE_NAME` | Arayüzde görünen site adı. İsim değişirse yalnızca bunu güncelle. |
| `DATABASE_URL` | Supabase **transaction pooler** (port 6543). Uygulama çalışırken bu kullanılır. |
| `DIRECT_DATABASE_URL` | Supabase **session pooler** (port 5432). Yalnızca `migrate` ve `test` komutları kullanır. |

## Veritabanı, migration ve RLS

- Django, Supabase'e `postgres` rolüyle değil, kendi `django_app` rolüyle bağlanır. Tabloların sahibi bu roldür. Supabase'in `anon`/`authenticated` rollerinin bu tablolara erişim yetkisi yoktur.
- Migration'lar Vercel build'inde **çalışmaz**; yerelden çalıştırılır: `python manage.py migrate`.
- **Her migration'dan sonra** `python manage.py enable_rls` çalıştır. Komut, `public` şemasındaki tüm tablolarda Row Level Security'yi açar ve Supabase Data API'nin tablolara erişimini kapatır. Django tablo sahibi olduğu için etkilenmez. Supabase panelindeki "RLS enabled, no policy" bildirimi beklenen durumdur.
- Kod yeni bir migration gerektiriyorsa önce migration'ı ve `enable_rls`'i çalıştır, sonra deploy et.

## Hız sınırları

Oyların script ile şişirilmesini, parola tahmin denemelerini ve toplu sahte hesap açılmasını yavaşlatmak için `ratelimit` uygulaması kullanılır. Sınırlar `config/settings.py` içindeki `RATE_LIMITS` ayarında:

| Sınır | Varsayılan |
|---|---|
| Aynı IP'den aynı ankete oy | 1 saatte 5 |
| Aynı IP'den hatalı giriş (site ve admin) | 15 dakikada 10 |
| Aynı hesaba (e-posta) hatalı giriş, tüm IP'lerden | 1 saatte 20 |
| Aynı IP'den yeni hesap | 1 saatte 5 |

Sayaçlar veritabanındaki `ratelimit_counter` tablosunda tutulur (Vercel'in sunucusuz yapısında bellekte tutulan sayaç güvenilir değildir). Anahtar, IP'nin `SECRET_KEY` ile üretilmiş HMAC'idir; açık IP saklanmaz ve süresi dolan sayaçlar her kontrolde silinir. IP, Vercel'in sahte değer kabul etmeyen `x-vercel-forwarded-for` başlığından okunur.

## Moderasyon

`/admin/` adresine süper kullanıcıyla giriş yap (e-posta + parola). **Anketler** listesinden herhangi bir anketi silebilirsin; anketle birlikte seçenekleri ve oyları da silinir. Kullanıcı listesinde e-posta adresleri gösterilmez.

## Vercel'e deploy

- Vercel'in Django framework preset'i kullanılır (`vercel.json`). Giriş noktası `config/wsgi.py` içindeki `application`'dır. Python sürümü `.python-version` dosyasından okunur.
- Static dosyalar WhiteNoise ile servis edilir. Vercel, build sırasında `collectstatic`'i kendisi çalıştırır; bu yüzden `staticfiles/` repoda tutulmaz.
- Vercel proje ayarlarına ortam değişkenlerini gir: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`, `SITE_NAME`, `DATABASE_URL`. `DIRECT_DATABASE_URL` Vercel'de gerekmez.
- Production sitesinin herkese açık olması için **Deployment Protection → Vercel Authentication** ayarı yalnızca preview deploy'lara uygulanmalı.
- Fonksiyon bölgesini Supabase projesine yakın seç (ör. Supabase `eu-central-1` ise Vercel `fra1`).
- GitHub reposu Vercel projesine bağlıysa (**Settings → Git**) `main` dalına her push otomatik deploy edilir.

## Testler

```powershell
python manage.py test
python manage.py test polls.tests.VoteTests   # tek bir test sınıfı
```

Testler `DIRECT_DATABASE_URL` üzerinden Supabase'deki ayrı bir `test_postgres` veritabanında çalışır; canlı veriye dokunmaz. Supabase pooler'ı veritabanı bağlantılarını açık tuttuğu için test veritabanı silinemez. Bu yüzden her çalıştırmada aynı veritabanı yeniden kullanılır (`config/test_runner.py`) ve her test kendi transaction'ı içinde geri alınır. Testler ağ gecikmesi nedeniyle birkaç dakika sürebilir; ara sıra görülen `connection already closed` hatası geçici bir bağlantı kopmasıdır, tekrar çalıştırmak yeterlidir.

## Gizlilik

- Üçüncü taraf script, font, CDN veya analitik yok; sayfalar yalnızca kendi alan adından kaynak yükler.
- User-agent veya konum kaydedilmez. IP adresi **açık haliyle hiçbir yerde tutulmaz**; yalnızca hız sınırı için, gizli anahtarla tek yönlü şifrelenmiş (HMAC) hali sınır süresi boyunca (en fazla 1 saat) saklanır ve süre dolunca silinir (bkz. **Hız sınırları**).
- Üye olmayan ziyaretçiler için oturum açılmaz; yalnızca güvenlik amaçlı CSRF çerezi kullanılır.
- Üyeliksiz ziyaretçinin hangi ankete oy verdiği yalnızca kendi tarayıcısında (`localStorage`) tutulur ve sunucuya gönderilmez. Bu, tekrar oyu yalnızca nazikçe engeller.
- E-posta adresleri ve kimin hangi seçeneğe oy verdiği hiçbir herkese açık sayfada veya JSON yanıtında yer almaz.
