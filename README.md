# Kararsizim

Kararsız kaldığın konularda diğer kullanıcılara anket açabildiğin bir web uygulaması. Proje planı: [docs/PROJECT_PLAN.md](docs/PROJECT_PLAN.md).

**Yığın:** Django 6, Supabase Postgres (Django ORM ile doğrudan bağlantı), Django template'leri, düz CSS/JS, Vercel.

## Yerel kurulum

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env   # sonra .env içindeki değerleri doldur
python manage.py migrate
python manage.py enable_rls
python manage.py runserver
```

## Ortam değişkenleri

| Değişken | Açıklama |
|---|---|
| `DJANGO_SECRET_KEY` | Django gizli anahtarı. Repoya commit edilmez. |
| `DJANGO_DEBUG` | Yerelde `True`, production'da `False`. |
| `DJANGO_ALLOWED_HOSTS` | Virgülle ayrılmış host listesi (`.vercel.app` dahil). |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Varsayılan `https://*.vercel.app`. |
| `SITE_NAME` | Arayüzde görünen site adı. İsim değişirse yalnızca bunu güncelle. |
| `DATABASE_URL` | Supabase **transaction pooler** (port 6543). Uygulama çalışırken bu kullanılır. |
| `DIRECT_DATABASE_URL` | Supabase **session pooler** (port 5432). Yalnızca `migrate` komutu bunu kullanır. |

## Veritabanı

- Django, Supabase'e `postgres` rolüyle değil, kendine ait `django_app` rolüyle bağlanır. Tabloların sahibi bu roldür ve Supabase'in `anon`/`authenticated` rollerinin bu tablolara yetkisi yoktur.
- Migration'lar Vercel build'inde **çalışmaz**. Yerelden çalıştırılır: `python manage.py migrate`.
- **Her migration'dan sonra** `python manage.py enable_rls` çalıştır. Bu komut `public` şemasındaki tüm tablolarda Row Level Security'yi açar ve Supabase Data API'nin tablolara erişimini kapatır. Django tablo sahibi olduğu için etkilenmez.

## Static dosyalar

Static dosyalar WhiteNoise ile servis edilir. Vercel'in Django preset'i build sırasında `collectstatic`'i kendisi çalıştırır, bu yüzden `staticfiles/` klasörü repoda tutulmaz. Yerelde `DJANGO_DEBUG=False` ile denemek istersen önce `python manage.py collectstatic --noinput` çalıştır.

## Vercel'e deploy

- Vercel'in Django framework preset'i kullanılır (`vercel.json`). Giriş noktası `config/wsgi.py` içindeki `application`'dır.
- Python sürümü `.python-version` dosyasından okunur.
- Ortam değişkenlerini (yukarıdaki tablo, `DJANGO_DEBUG=False`) Vercel proje ayarlarına gir. `DIRECT_DATABASE_URL` Vercel'de gerekmez.
- `main` dalına her push otomatik deploy edilir.

## Testler

```powershell
python manage.py test
```

Testler `DIRECT_DATABASE_URL` ile Supabase'deki ayrı bir `test_postgres` veritabanında çalışır; canlı veriye dokunmaz. Supabase pooler'ı veritabanı bağlantılarını açık tuttuğu için test veritabanı silinemiyor. Bu yüzden her çalıştırmada aynı test veritabanı yeniden kullanılır (`config/test_runner.py`). Her test kendi transaction'ı içinde geri alınır. `django_app` rolünün `CREATEDB` yetkisi olmalıdır.
