# Kondisofra

[Canlı uygulamayı aç](https://kondisofra.streamlit.app/)

Kondisofra, spor yapanların evdeki malzemeler ve antrenman günlerine göre yemek seçmesine yardımcı olur. Bir öğün için porsiyonları hesaplayabilir veya 1–7 günlük bir öğün programı oluşturabilirsin.

## Hızlı deneme

1. **Örnek verilerle dene** düğmesine bas. Hesap ve API anahtarı gerekmez.
2. **Malzemelerim** bölümüne virgülle ayırarak birkaç ürün ekle.
3. **Asistan** bölümünde gün sayısını ve bir veya birkaç öğünü seç. **Program oluştur** düğmesine bas.
4. **Yemeklerim** bölümünde programı veya tek bir tarifi favorilere ekle. Eksik listesini indir. Gramı girilen ürünler günler arasında paylaştırılır. Geçmiş tarifler kayıtlı programlardan ve sohbet tariflerinden oluşur.
5. **Profil → Planım** bölümünde günleri seç ve antrenmanlarını yaz. Her seçili güne dört öğün oluşturabilirsin.

Örnek veriler geçicidir. Sayfayı yenileyince silinir. Paylaşım bu modda sadece kendi sekmende görünür.

## Teknolojiler ve dosyalar

Uygulama Python ve Streamlit ile yazıldı. Supabase Auth kullanıcı girişini, PostgreSQL ve RLS verilerin saklanmasını ve erişimini yönetir. Gemini bağlantısı google-genai ile kurulur.

- app.py giriş ekranını ve sayfa geçişlerini yönetir.
- pages/ kullanıcı ekranlarını içerir.
- utils/ veri erişimi, tarif önerileri, hesaplamalar ve Gemini isteklerini içerir.
- supabase.sql boş bir projede tabloları ve erişim kurallarını oluşturur.
- .streamlit/ görünüm ayarlarını ve anahtarsız örnek ayar dosyasını içerir.

## Kurulum

Python 3.11 ile proje klasörünü aç. Windows'ta Kondisofra-Ac.cmd dosyasına çift tıkla veya sanal ortamda aşağıdaki komutları çalıştır.

```sh
python -m pip install -r requirements.txt
streamlit run app.py
```

Kalıcı hesaplar için yeni bir Supabase projesinde SQL Editor ile supabase.sql dosyasını bir kez çalıştır. On tabloda RLS açık olmalı. Connect menüsünden Project URL ile Publishable key al. .streamlit/secrets.toml.example dosyasını aynı klasörde secrets.toml adıyla kopyalayıp değerleri doldur. Bu dosyayı Git'e ekleme.

E-posta kodları için özel SMTP gerekir. Supabase Authentication → Emails → Templates altında Confirm sign up ve Reset password şablonlarının gövdesine `<p>Kondisofra kodun {{ .Token }}</p>` yaz. İkisini kaydettiğinde EMAIL_CODES_READY değerini true yap. Bu ayar kapalıyken yalnızca mevcut hesaplarla giriş yapılır.

Gemini için [Google AI Studio](https://aistudio.google.com/api-keys) üzerinden ücretsiz projede anahtar oluştur. Faturalandırmayı etkinleştirmeden GEMINI_API_KEY alanını doldur. GEMINI_MODEL alanı model adını belirler. Başlangıç değeri gemini-3.8-flash. Uygulamayı yeniden başlat.

## Gizlilik ve sınırlar

Gemini yalnızca gerçek hesaplarda kullanılır. Hesap başına günlük 10 istek sınırı vardır. Google ücretsiz katmanda gönderilen içerikleri ürün geliştirmede kullanabilir. Özel bilgi paylaşma.

Mifflin-St Jeor formülü dinlenme enerjisini tahmin eder. Günlük hedef ve besin değerleri yaklaşık sonuçlardır. Alerji filtresi tüm türevleri yakalayamaz. Ürün etiketlerini kontrol et. Uygulama diyetisyen yerine geçmez.

## Ekran görüntüleri

![Asistan ile program oluşturma](docs/oneriler.jpg)

![Yemeklerim ve favoriler](docs/hafta.jpg)

![Antrenman ve plan ayarları](docs/profil.jpg)
