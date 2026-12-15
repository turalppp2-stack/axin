# Axın — TikTok kimi xəbər saytı

Hər ekranda bir xəbər. Barmaqla yuxarı sürüşdürürsən, növbəti xəbər gəlir.

## Necə işləyir
- `scripts/fetch_news.py` Azərbaycan xəbər saytlarının açıq RSS lentlərini oxuyur və `site/data/news.json` yazır.
- `.github/workflows/xeberler.yml` bunu GitHub-da hər 15 dəqiqədən bir özü işlədir və saytı GitHub Pages-də pulsuz yayımlayır. Kompüterin açıq qalmasına ehtiyac yoxdur.
- Sayt (`site/index.html`) hər 3 dəqiqədən bir yeni xəbər olub-olmadığını yoxlayır və "N yeni xəbər" düyməsi göstərir.

## Mənbələr (`scripts/feeds.json`)
Oxu.az, APA, Modern.az, Sia.az (15 Dek 2026 yoxlanıb; Report GitHub serverlərini blokladığı üçün söndürülüb). Yeni sayt əlavə etmək üçün siyahıya bir sətir yaz.
Bir lent xəta versə, qalanları işləməyə davam edir; köhnə xəbərlər 48 saat saxlanılır.

## Başlıqların yenidən yazılması
`scripts/rewrite.py` hər yeni xəbərin başlığını və qısa mətnini Google Gemini (pulsuz plan) ilə öz sözlərimizlə yenidən yazır. Faktlar və rəqəmlər dəyişmir; başlıqdakı rəqəmlər uyğun gəlməsə, orijinal başlıq qalır. Yazılanlar `scripts/rewrites.json`-da saxlanılır ki, eyni xəbər iki dəfə göndərilməsin.
Quraşdırma: aistudio.google.com/apikey-də pulsuz açar yarat, sonra repoda Settings → Secrets and variables → Actions → New repository secret: adı `GEMINI_API_KEY`, dəyəri açar. Açar yoxdursa və ya limit dolubsa, xəbər müvəqqəti orijinal başlıqla görünür.

## Müəllif hüququ
Tam mətn köçürülmür: yalnız öz sözlərimizlə yazılmış başlıq və qısa mətn, mənbə adı və orijinala keçid.
Şəkillər öz serverimizə köçürülmür, birbaşa mənbə saytdan göstərilir. Şəkilləri tam söndürmək üçün `feeds.json`-da `"show_images": false` yaz.

## Bir dəfəlik quraşdırma (GitHub)
1. github.com/new — adı məsələn `axin`, **Public**, README-siz boş repo.
2. Bu qovluğun içindəkiləri repoya yüklə (və ya Claude-a repoya giriş ver, o yükləsin).
3. Repo → Settings → Pages → Source: **GitHub Actions**.
4. Repo → Actions → "Xəbərləri yenilə" → **Run workflow**. Bir-iki dəqiqə sonra sayt `https://<istifadəçi>.github.io/axin/` ünvanında açılır.
