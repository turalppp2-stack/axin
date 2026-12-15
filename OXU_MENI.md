# Axın — TikTok kimi xəbər saytı

Hər ekranda bir xəbər. Barmaqla yuxarı sürüşdürürsən, növbəti xəbər gəlir.

## Necə işləyir
- `scripts/fetch_news.py` Azərbaycan xəbər saytlarının açıq RSS lentlərini oxuyur və `site/data/news.json` yazır.
- `.github/workflows/xeberler.yml` bunu GitHub-da hər 15 dəqiqədən bir özü işlədir və saytı GitHub Pages-də pulsuz yayımlayır. Kompüterin açıq qalmasına ehtiyac yoxdur.
- Sayt (`site/index.html`) hər 3 dəqiqədən bir yeni xəbər olub-olmadığını yoxlayır və "N yeni xəbər" düyməsi göstərir.

## Mənbələr (`scripts/feeds.json`)
Oxu.az, APA, Modern.az, Sia.az (15 Dek 2026 yoxlanıb; Report GitHub serverlərini blokladığı üçün söndürülüb). Yeni sayt əlavə etmək üçün siyahıya bir sətir yaz.
Bir lent xəta versə, qalanları işləməyə davam edir; köhnə xəbərlər 48 saat saxlanılır.

## Xəbərlərin yazılması
`scripts/rewrite.py` hər yeni xəbəri Google Gemini (pulsuz plan) ilə öz sözlərimizlə yazır: başlıq, giriş və 2-5 abzaslıq mətn. Mənbə mətni lentdən və ya xəbər səhifəsindən götürülür, yalnız müvəqqəti istifadə olunur, repoya və sayta düşmür. Faktlar və rəqəmlər dəyişmir; mənbədə olmayan rəqəm çıxsa, mətn atılır.
Xəbər saytın içində açılır, xarici sayta keçid yoxdur. Hər xəbərin sonunda "Mənbə: ..." yazılır, şəkillərin üstündə "Foto: ..." göstərilir.
Quraşdırma: aistudio.google.com-da pulsuz açar yarat, repoda Settings → Secrets and variables → Actions → `GEMINI_API_KEY`. Hələ yenidən yazılmamış xəbərlər, kifayət qədər yazılmış xəbər yığılanda lentdə göstərilmir.

## Müəllif hüququ
Mətn sözbəsöz köçürülmür, yalnız öz sözlərimizlə yazılmış variant göstərilir və mənbə adı qeyd olunur. Şəkillər mənbə saytların serverindən göstərilir; şəkilləri tam söndürmək üçün `feeds.json`-da `"show_images": false` yaz.

## Bir dəfəlik quraşdırma (GitHub)
1. github.com/new — adı məsələn `axin`, **Public**, README-siz boş repo.
2. Bu qovluğun içindəkiləri repoya yüklə (və ya Claude-a repoya giriş ver, o yükləsin).
3. Repo → Settings → Pages → Source: **GitHub Actions**.
4. Repo → Actions → "Xəbərləri yenilə" → **Run workflow**. Bir-iki dəqiqə sonra sayt `https://<istifadəçi>.github.io/axin/` ünvanında açılır.
