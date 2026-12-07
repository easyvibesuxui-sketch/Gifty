# Nodari-ს საიტების SEO — „Daily SEO — all sites“ (Claude Project: CalcHub): სესიის შეჯამება

> შედგენილია 2026-12-07. წყარო: git ისტორია (gifty, wedding-platform, portfolio, classygreens),
> live საიტები (curl), Google Search Console-ის მონაცემები 2026-12-03-ის სესიიდან, Project-ის
> `New Toolkits/_seo/BACKLOG.md`. სადაც რამე ვერ გადავამოწმე, წერია „უცნობია“.
> პაროლები, ტოკენები და API გასაღებები აქ არ არის და არც უნდა იყოს.

## 0. პროექტის ბარათი

### Repo-ები და branch-ები
| Repo | Branch-ები, რომლებიც ვიხმარეთ | უახლესი | შენიშვნა |
|---|---|---|---|
| `easyvibesuxui-sketch/gifty` (askgifty.com) | `main`, `seo/head-tags-2026-12-01` (PR #1), `seo/guide-links` (PR #2), `seo/blog-article-meta` (PR #3) | `main` (`c80cc1a`, 2026-12-06) | ყველა SEO PR შერწყმულია. `origin/claude/admiring-hopper-2qvbzy` არსებობს — დანიშნულება უცნობია |
| `easyvibesuxui-sketch/wedding-platform` (brideinvitation.com) | `main`, `seo/invitation-card-text` (PR #48) | `main` = `63844a6` (2026-12-02); ჩემი სამუშაო — `seo/invitation-card-text` (`47b1212`) | production build ფეილდება 2026-11-30-დან (იხ. §5) |
| `easyvibesuxui-sketch/portfolio` (khomeriki.design) | `main` | `4fe6835` (2026-12-01) | ამ სესიაში არ შეცვლილა |
| `easyvibesuxui-sketch/classygreens` (classygreens.com) | `main` | `dcd9083` (2026-11-29) | ამ სესიაში არ შეცვლილა |
| myclacks.com, belly-bell.com, my-toolkits.com | — | — | **git repo არ აქვთ.** ცოცხლდება zip-ის ატვირთვით Cloudflare Pages-ში. ბილდები და სკრიპტები ინახება Claude Project „CalcHub“-ის docs-ში (`New Toolkits/_seo/…`) და Nodari-ს Mac-ის საქაღალდეში `New Toolkits/_seo/` |

### ღია Pull Request-ები (2026-12-07)
- wedding-platform **#48** — „Invitation-text post: title + card section for 'მოსაწვევი ბარათის ტექსტი'“ — open (ჩემი; ელოდება production build-ის გამოსწორებას).
- wedding-platform **#45** — „მეჯვარის მოვალეობები: რა უნდა გააკეთოს და როდის“ — open (ბლოგის ავტო-ამოცანის).
- wedding-platform **#41** — „დასხდომის გეგმა: როგორ დავსვათ სტუმრები“ — open (ბლოგის ავტო-ამოცანის).
- wedding-platform **#37** — „ნიშნობა: როგორ დავგეგმოთ და რა ტექსტით მოვიწვიოთ“ — open (ბლოგის ავტო-ამოცანის).
- gifty — ღია PR არ არის (#1, #2, #3 შერწყმულია).

### Live ბმულები
- https://askgifty.com (Cloudflare Pages, project `gifty`; `gifty-5r4.pages.dev` და `www` → 301)
- https://myclacks.com (Cloudflare Pages, project `calchub`)
- https://belly-bell.com (Cloudflare Pages, project `plain-glitter-ec44`; ენა `/en/`)
- https://my-toolkits.com (Cloudflare Pages, project `my-toolkit`)
- https://brideinvitation.com (Cloudflare Workers, service `brideinvitation`, OpenNext)
- https://www.khomeriki.design (Vercel project `portfolio`)
- https://www.classygreens.com (Vercel, Next.js + Sanity)
- Figma: ამ სამუშაოში Figma ფაილი არ გამოგვიყენებია — უცნობია / არ არის.

### Tech stack და ბრძანებები
**gifty (askgifty.com)** — სტატიკური HTML `public/` + Cloudflare Pages Functions (`functions/api/gift.js` → Gemini).
```bash
npx wrangler pages dev                 # ლოკალურად http://localhost:8788
python3 scripts/build_catalog.py       # gifts/*, products.json, sitemap.xml, BLOGMETA ბლოკები
bash scripts/check-secrets.sh          # ყოველ commit-მდე, უნდა დაბეჭდოს PASS
python3 scripts/indexnow.py            # IndexNow ping ყველა sitemap URL-ზე
git push origin main                   # = deploy (Cloudflare Pages Git integration)
```
**wedding-platform (brideinvitation.com)** — Next.js 16, React 19, Tailwind, Supabase, `@opennextjs/cloudflare` → Cloudflare Workers.
```bash
npm ci
npm run typecheck
npm run build                              # next build
npx opennextjs-cloudflare build            # Cloudflare-ის ბილდის რეპროდუქცია
npx wrangler deploy --dry-run --outdir /tmp/wbuild   # ბანდლის ზომა (2026-12-03: 3243 KiB gzip)
```
**portfolio (khomeriki.design)** — Python გენერატორი, HTML commit-დება. `python3 build.py`; პრევიუ `python3 -m http.server 8000`. დეტალები repo-ს `CLAUDE.md`-შია.
**classygreens** — Next.js (`npm run dev` / `npm run build` / `npm run start`) + Sanity, Vercel.
**zip საიტები (myclacks / belly-bell / my-toolkits)** — სტატიკური HTML (belly-bell Astro-ს ბილდის გამონატანია; Astro-ს წყარო კოდი ჩვენთან არ არის — უცნობია სად არის).
- ბილდი: უახლესი zip `deploy/`-დან → გახსნა → შედარება live-თან → Python სკრიპტით ცვლილება → ახალი zip.
- ტესტი: headless Chromium (Playwright): ყველა ახალი/შეცვლილი ხელსაწყოს ღილაკზე დაჭერა, შედეგის ხელით შემოწმება.
- Deploy: Chrome-ში `https://dash.cloudflare.com/<account>/pages/view/<project>/deployments/new` → zip-ის ატვირთვა.

## 1. მიზანი: რას ვაკეთებდით და რატომ
- **მიზანი — ორგანული ტრაფიკი.**
  - სამ AdSense საიტს (myclacks, belly-bell, my-toolkits) ტრაფიკი სჭირდება, რომ AdSense-ის განხილვა გაიარონ: სამივე ახლა არის „Low value content“.
  - askgifty-ს შემოსავალი Amazon-ის affiliate დაწკაპუნებებიდან მოდის.
  - სამი პროფილ-საიტი (brideinvitation, khomeriki.design, classygreens) ადვილად უნდა მოიძებნოს იმის მიხედვით, რაც რეალურად არის.
- **ფორმატი:** ყოველდღიური დაგეგმილი ამოცანა „Daily SEO — all sites“, 09:38 თბილისის დროით. ყოველ დღეს ერთი კონკრეტული გაუმჯობესება უნდა გავიდეს live-ზე ან გაეგზავნოს საძიებო სისტემას, მარტო ანგარიში საკმარისი არ არის.
- **ამ სესიის (2026-12-03) ამოცანა:** რიგით მორიგი დღიური გაშვება. ცოცხლად გავიდა askgifty-ს ტექნიკური SEO. belly-bell-ისა და brideinvitation-ის ცვლილებები მზადაა, მაგრამ დაბლოკილია (Cloudflare login / ჩავარდნილი build).

## 2. რა გაკეთდა

### 2026-12-03 (ეს სესია)
1. **askgifty — LIVE.** PR #3 → squash `9e4b57c` „SEO: share tags + BlogPosting/BreadcrumbList JSON-LD on every Journal post“.
   - `scripts/build_catalog.py`-ს დაემატა `blog_meta()` და `first_commit()`. ყველა `public/blog-*.html` ფაილში canonical-ის შემდეგ იწერება ბლოკი `<!-- BLOGMETA:START … END -->`: og:/twitter: თეგები, BlogPosting (datePublished = პირველი commit, dateModified = ბოლო commit) და BreadcrumbList.
   - ფუნქცია idempotent-ია: სუფთა ფაილს არ ეხება. ახალი პოსტები ბლოკს ავტომატურად იღებენ (გადამოწმდა 12/07-ზე: 11 პოსტიდან ყველას აქვს, მათ შორის 12/03–12/06-ის ახლებსაც).
   - `CLAUDE.md`-ში დაემატა წესი BLOGMETA-ზე.
   - IndexNow: 200 (46 URL). GSC sitemap ხელახლა გაიგზავნა (46). Request indexing გაიგზავნა `/blog-gifts-for-mother-in-law`-ზე (Google-მა ეს URL არ იცოდა).
2. **brideinvitation — PR #48 (ღია).** commit `47b1212`, ფაილი `src/lib/blog/posts/invitation-text.ts`.
   - სათაური „საქორწილო მოსაწვევის ტექსტი: 10 ნიმუში ბარათისთვის“ და ახალი description.
   - `updated: '2026-12-03'`.
   - ახალი სექცია ბარათის წინა/უკანა მხარის ნიმუშებით.
   - მიზეზი: query „მოსაწვევი ბარათის ტექსტი“ პოზიციაზე 7.9-ია, 0 დაწკაპუნებით.
   - typecheck/build/opennext build ლოკალურად გადის. PR-ში დაიწერა კომენტარი, რომ ჩავარდნა ამ PR-ის ბრალი არ არის.
3. **belly-bell — ბილდი მზადაა, არ არის ატვირთული.** სკრიპტი `New Toolkits/_seo/bb_conception_2026-12-03.py` (Project docs-ში). იცვლება მხოლოდ `/en/conception-calculator/` და sitemap lastmod:
   - სათაური „Conception Calculator: Work Out Your Conception Date“;
   - ციკლის სიგრძის ველი;
   - განყოფილება „How to work out your conception date yourself“ (3 მაგალითი) და UK შენიშვნა;
   - 2 FAQ;
   - ტელეფონზე ჩამოჭრილი ველების გასწორება.

   Headless-ში შემოწმებულია, ციფრები ხელით გადათვლილია. live-ზე ჯერ ძველი სათაურია („…Work Out When You Conceived“).
4. **აუდიტი:** სამივე AdSense საიტის 140 ხელსაწყო-გვერდზე ყველა inline handler (`onclick`/`oninput`…) განსაზღვრულია. headless-ში ერთადერთი შეცდომა AdSense-ის `TagError`-ია.
5. **BACKLOG.md** შეიკუმშა, რადგან Project-ის ცოდნის ბაზა სავსე იყო (2.0 MB) და ჩაწერა უარყოფილი იყო: დარჩა ღია ამოცანები, ცოდნა და დღევანდელი ციფრები.

### უფრო ადრე (git-ით და BACKLOG-ით დადასტურებული)
- **gifty:** `b93b3a3` (#1, 12/01) — მთავარი გვერდის title/description/h1, share თეგები, JSON-LD; description ყველა გვერდზე; sitemap lastmod. `92881c1` (#2, 12/02) — გზამკვლევების ბმულები ყველა გვერდის footer-ში. Journal პოსტები ყოველდღე: `fc62ef0`, `2fe487d`, `f37dee2`, `6db0596`, `8379233`, `a8576a9`, `67fe547`, `c80cc1a`.
- **wedding-platform:** `ac21747` (#42) — მადლობის წერილის სათაური. `63844a6` (#47, 12/02) — სადღეგრძელოების სია (**live-ზე არ ჩანს**). `2d24635` (#46) — Google sign-in (**live-ზე არ ჩანს**).
- **portfolio:** `4ef25fd` — canonical www-ზე, Person JSON-LD, sitemap.xml, robots.txt. `03f937b` — IndexNow key. `4fe6835` (#28) — CreativeWork + BreadcrumbList.
- **classygreens:** `dcd9083` (#3) — Organization/WebSite JSON-LD, default share image. `lang="en"` live-ზე დადასტურებულია.
- **belly-bell (zip):**
  - 09/11 — 40 ენობრივ stub-ს noindex, sitemap 113 → 68.
  - 10/13 — 6 გაფუჭებული ხელსაწყოს handler-ების აღდგენა.
  - 11/15 — 2 ახალი გზამკვლევი.
  - 11/23 — Chinese gender predictor-ის `predict()` + ცხრილი.
  - 11/29 — ovulation/fertile-window/period-tracker-ის სათაურები; ovulation-ზე „Next 3 cycles“ და ციკლის ცხრილი.
- **myclacks (zip):**
  - 09/11–09/29 — canonical-ები `.html`-ის გარეშე, 177 სათაური, Article+FAQPage JSON-LD.
  - 11/15 — `/annual-income-calculator`, `/sample-size-calculator`, CF script-ების მოშორება, shared.js-ის შეცდომები.
- **my-toolkits (zip):**
  - 09/29 — trailing slash-ის გასწორება, sitemap.
  - 10/10 — 7 თხელი სტატიის გაფართოება.
  - 10/18 — Blueprint re-skin.
  - 11/15 — `/webp-converter/`, `/json-to-csv/`.
  - 11/29 — `/image-compressor/`, `/json-to-image/`.

## 3. გადაწყვეტილებები და მიზეზები (Nodari-ს წესები და პრეფერენციები)
- **ავტონომია (Nodari, 2026-11-28):** SEO/კონტენტ/კოდის გადაწყვეტილებებზე ნებართვას არ ვკითხულობთ: ვაკეთებთ, ვდეპლოიებთ, ვამოწმებთ და შემდეგ ვეუბნებით. მას ვწერთ მხოლოდ მაშინ, როცა საქმე მის ქმედებას მოითხოვს: sign-in (Google, Bing, Cloudflare, GitHub), repo წვდომა, DNS.
- **ენა:** Nodari-ს ვუწერთ ქართულად, მოკლედ. askgifty-ს პოსტები ინგლისურადაა, brideinvitation-ისა ქართულად.
- **არასოდეს:** პაროლების ან ტოკენების შეყვანა; თავად შესვლა ანგარიშებში; AdSense-ზე რამის გაგზავნა მანამ, სანამ ორგანული დაწკაპუნებები მდგრადად არ გაიზრდება (ორნიშნა რიცხვი კვირაში); AdSense-ის ჩასმა askgifty/brideinvitation/khomeriki/classygreens-ზე; ნაყიდი ბმულები, PBN, ფორუმ-სპამი, Product Hunt; გამოგონილი სტატისტიკა, ფასები ან წყაროები.
- **belly-bell = სამედიცინო YMYL:** კონსერვატიული მტკიცებები; disclaimer-ები და „speak to your midwife or doctor“ ყოველთვის რჩება. სასურველია არასამედიცინო თემები.
- AdSense საიტების ყველა გვერდზე რჩება footer `class="ai-notice"`.
- **სათაურების წესი:** გადაწერა მხოლოდ მაშინ, თუ გვერდს აქვს ჩვენებები, 0 დაწკაპუნება და პოზიცია ~20-ის ზემოთ. იგივე გვერდი 3 კვირის განმავლობაში ხელახლა არ იწერება. 11–30 პოზიციები → გვერდის გაძლიერება. query გვერდის გარეშე → ახალი ხელსაწყო ან გზამკვლევი.
- **myclacks:** Google-მა 2026-10-19-ს მთელი საიტი დაწია (≈450 → 0–7 ჩვენება დღეში). ტექნიკური მიზეზი 11/15-ზე გამოირიცხა. გადაწყვეტილება: Google-ისთვის on-page გადაწერა აღარ ვაკეთებთ; ვამუშავებთ Bing-ისთვის და განსაკუთრებული ხელსაწყოებით.
- **12/03 გადაწყვეტილებები:**
  - PR #48 არ შეირწყა, რადგან წესია „merge მხოლოდ გამართული build-ის შემდეგ“.
  - askgifty-ზე „stocking stuffers“ გზამკვლევი არ გაკეთდა, რადგან Christmas editorial-ში ეს სექცია უკვე არსებობს (დუბლიკატი იქნებოდა). სამაგიეროდ ტექნიკური BLOGMETA გაკეთდა.
  - ovulation-ის სათაური არ შეიცვალა (11/29-ზე შეიცვალა, CTR-ის შედარება ~12/20-ზე).
  - „seustudent“ query-ზე (khomeriki) სათაური არ შეიცვალა: ის ნავიგაციურია, ხალხი პორტალს ეძებს.
- **handover ფაილის ადგილი:** Nodari-მ აირჩია gifty → `main` (2026-12-07).

## 4. ტექნიკური დეტალები

### ანგარიშები / ID-ები (საიდუმლო არ არის)
- **Cloudflare account `a2f3243ab8273c87488051f7b57284ba`** (login khomerik.nod): Pages `calchub` (myclacks), `plain-glitter-ec44` (belly-bell), `gifty` (askgifty). askgifty zone ID `b20d80f8e5802e9ce1cd4eb37c1f37df`.
- **Cloudflare account `3b1386102f427f5b7acfc176e3260d9b`** (login easyvibesuxui): Pages `my-toolkit` (my-toolkits); Workers `brideinvitation` და `wedding-platform`. ეს უკანასკნელი ყოველთვის ფეილდება და, სავარაუდოდ, ძველი დუბლიკატია.
- **Google Search Console:**
  - `/u/0/` (khomerik.nod): `sc-domain:myclacks.com`, classygreens (`https://www.classygreens.com/`).
  - `/u/1/` (easyvibesuxui): belly-bell (URL-prefix `https://belly-bell.com/`), `sc-domain:my-toolkits.com`, `sc-domain:askgifty.com`, `sc-domain:brideinvitation.com`, `sc-domain:khomeriki.design`.
  - Request indexing-ის ლიმიტი ~10/დღეში ერთ Google ანგარიშზე. Domain property-ზე sitemap-ის ხელახლა გაგზავნას სრული URL სჭირდება.
- **Bing Webmaster:** belly-bell, my-toolkits, myclacks, www.classygreens.com, askgifty (GSC-დან იმპორტი 11/29). URL Submission — 100 URL/დღეში ერთ საიტზე.
- **IndexNow:** myclacks-ის key `7fb8170d914547e3903dd43761e13239`; ძველი `7082cba9…` აბრუნებს 403-ს. askgifty-ის key ფაილი: `public/d4dd8172239bc26a91de9c8fa820713e.txt`. სხვა key-ები: `New Toolkits/_indexnow_keys.json`.
- **AdSense publisher:** `pub-3313059686726592` (საჯაროა ads.txt-ში). Amazon tag: `nathan120e-20`.

### State ფაილები (Claude Project „CalcHub“, `New Toolkits/_seo/`)
- `BACKLOG.md` — ღია ამოცანები და ცოდნა (12/03-ზე შეკუმშული).
- `METRICS.csv` — დღიური ციფრები. ბოლო ჩანაწერი 11/29-ისაა; 12/03-ის ციფრები BACKLOG-შია.
- `deploy/*.zip` — თითოეული ატვირთული zip; თითო საიტის უახლესი zip = live.
- სკრიპტები: `bb_conception_2026-12-03.py`, `bb_ovulation_2026-11-29.py`, `bb_titles_2026-11-29.py`, `bb_gender_2026-11-23.py`, `content_2026-11-15.py`, `mt_tools_2026-11-29.py`, `patch_bb_tools.py`, `bb_tools.js`, `reskin_mt.py`, `fix_titles.py`, `rebuild.py`.
- **Project-ის მეხსიერება თითქმის სავსეა** (2 MB ლიმიტი), დიდი ფაილი ვერ ჩაიწერება. დედანი Nodari-ს Mac-ზეა, `New Toolkits/_seo/`-ში (ბოლო გაშვებებს ეს საქაღალდე მიერთებული არ ჰქონდათ).

### Live-თან შედარება და ბილდის ხრიკები
- myclacks-ის HTML-ს ჯერ უნდა მოეშოროს Cloudflare-ის ჩაშენებული `<script>(function(){function c(){var b=a.contentDocument…`.
- Python urllib ამ საიტების 308 redirect-ს ვერ მიჰყვება, ამიტომ `curl -sL` გამოიყენეთ.
- belly-bell-ის ხელსაწყოების ლოგიკა ერთ inline სკრიპტშია (`bb_tools.js` / `patch_bb_tools.py`). თარიღები LOCAL-ად უნდა დაიპარსოს.
- belly-bell-ის ამჟამინდელი live = `deploy/belly-bell-titles-2026-11-29.zip` + live-იდან აღებული `en/ovulation-calculator/index.html` (ის ორივე zip-ზე ახალია).
- my-toolkits-ის 30 ხელსაწყო-გვერდი იყენებს `.tk`-ს (არა `.tool`-ს). `.wrap` წესი უნდა შეიზღუდოს `header>.wrap,footer>.wrap`-ით.
- Chrome-ში `file_upload` იღებს cloud path-ს `/mnt/user-data/outputs/<zip>` (Mac path არ მუშაობს).

### askgifty-ის არქიტექტურა
- **კატალოგი:** `data/products.py` (~189 პროდუქტი) → `scripts/build_catalog.py`. ის აგენერირებს:
  - `public/gifts/*` (29 გზამკვლევი; `EDITORIALS` = `christmas-gifts`);
  - `public/data/products.json` და `lib/catalog.js`;
  - მთავარი გვერდის `PROD` ბლოკს;
  - BLOGMETA-ს;
  - `sitemap.xml`-ს (lastmod git-იდან).
- **AI ძიება:** `functions/api/gift.js`. Gemini არჩევს კატალოგის id-ებს; რამდენიმე მოდელია fallback-ით; edge cache 24 სთ (`/v5`).
- **დიზაინი (locked):** cocoa `#2B1810`, cocoa-soft `#3A2318`, blaze `#FF4A1C`, cream `#F5F1E8`, lilac `#C4B5F0`, butter `#F5E960`; შრიფტები Instrument Serif + Hanken Grotesk; ხატულები მხოლოდ outline SVG.

### brideinvitation-ის არქიტექტურა
- ბლოგი არის მონაცემები და არა markup: `src/lib/blog/posts/*.ts` (`BlogPost`: slug, title, description, date, `updated?`, cover, blocks `p|h2|list|sample`). სიაა `src/lib/blog/index.ts`-ში.
- `title` = `<title>` + H1. slug არასოდეს იცვლება.
- ბლოგის წესები: `docs/blog-routine.md`.

## 5. რა დარჩა და ცნობილი პრობლემები
1. **🔴 brideinvitation production არ ახლდება.** Workers Builds „brideinvitation“ ფეილდება ყველა commit-ზე `2d24635`-დან (#46, 2026-11-30); ბოლო წარმატებული ბილდია `4901a0e`.
   - live-ზე არ ჩანს #46 (Google sign-in) და #47 (სადღეგრძელოები; live სათაური ჯერ ძველია).
   - ლოკალური `npm run build` და `opennextjs-cloudflare build` გადის; ბანდლის ზომა იგივეა, რაც ბოლო წარმატებულ commit-ზე.
   - ბილდის ლოგი Cloudflare dashboard-შია: account `3b1386…` → Workers → brideinvitation → Builds. საჭიროა easyvibesuxui login.
   - გამოსწორების შემდეგ: PR #48-ის merge. ბლოგის ავტო-ამოცანის PR-ებიც (#37, #41, #45) ღიაა, მიზეზი უცნობია (სავარაუდოდ იგივე ჩავარდნილი build).
2. **🔴 Cloudflare dashboard signed out-ია** (ორივე login, 12/03). belly-bell-ის conception build-ის ატვირთვას khomerik.nod სჭირდება.
3. **🔴 ამოცანა „Daily SEO — all sites“ (`trig_01S8NFyUyGnGTwjpnjnERP4G`) გამორთულია 2026-12-04-დან.** მიზეზი `device_absent`: ამოცანა მიბმულია Nodari-ს კომპიუტერზე, რომელიც ხელმისაწვდომი არ იყო. თავიდან ჩართვა და კომპიუტერთან მიბმა Nodari-მ უნდა გადაწყვიტოს.
   - ბლოგის ამოცანები („Askgifty daily blog post“ `trig_015x…` და „ბლოგის სტატია ყოველდღე“ `trig_01Gm…`) ჩართულია და 12/07-ზე წარმატებით გაეშვა.
4. **belly-bell:**
   - conception build-ის ატვირთვა; შემდეგ Request indexing, sitemap GSC+Bing, IndexNow.
   - ovulation calculator-ის CTR-ის შემოწმება ~12/20-ზე: 775 ჩვენება, პოზიცია 7.6, 0 დაწკაპუნება.
   - შიდა ბმულები: ~41 გვერდზე 8-ზე ნაკლებია.
   - `/` არის meta-refresh shell (გამოსწორებას Astro-ს წყარო სჭირდება).
   - არაინგლისური საქაღალდეები noindex-ზეა: ან სრულად ითარგმნება, ან ასე რჩება.
5. **my-toolkits:** მთავარ გვერდზე hreflang მიუთითებს `/?lang=de|es|fr|ar|zh|tr|nl|pt`-ზე. ეს იგივე HTML-ია, ამიტომ GSC-ში ჩანს crawled-not-indexed. უნდა წაიშალოს (დარჩეს `en` + `x-default`). საჭიროა easyvibesuxui Cloudflare login.
6. **myclacks:** ჯერ კიდევ დაწეულია Google-ში. 12/03-ზე არ შემოწმებულა. Bing-ის top-10 გვერდები 0 დაწკაპუნებით (11/23): how-to-calculate-mortgage-payment, build-credit, net-worth, gpa-calculator.
7. **მცირე:**
   - გრძელი meta description-ების შემოკლება (≤155).
   - თხელი contact/privacy გვერდები.
   - legit ბმულები (subreddit-ები, awesome-lists, AlternativeTo).
   - gifty: `/blog`-ის ფილტრის ღილაკები არ ფილტრავს; `blog-post-1..3` ძველი, ზოგადი სტატიებია.
   - gifty `CLAUDE.md`: Cloudflare API credential-მა 11/2026-ში „Authentication error“ დააბრუნა; 12/03-ზე სესიაში credential საერთოდ არ იყო.
8. **ბოლო ციფრები (GSC, 28 დღე 11/30-მდე):**
   - belly-bell: 4 დაწკაპუნება / 2.79K ჩვენება / პოზიცია 27.1, ~215 ჩვენება დღეში.
   - my-toolkits: 1 / 1.78K / 48.4.
   - brideinvitation: 12 / 194 / 8.7.
   - askgifty: 0 / 31 / 42; ინდექსში 29 გვერდია, 20 არ არის.
   - khomeriki: 2 / 133 / 10.
   - myclacks: 12/03-ზე არ გაზომილა.
9. **ღია კითხვები Nodari-სთვის:** უნდა თუ არა თავიდან ჩაირთოს Daily SEO ამოცანა და კომპიუტერის გარეშე (cloud-ში) იმუშაოს? რა ბედი ეწევა `wedding-platform` Worker-ს, რომელიც ყოველთვის ფეილდება? სად არის belly-bell-ის Astro წყარო? (სამივე უცნობია)

## 6. ტერმინები და ბიზნეს-ლოგიკა
- **AdSense საიტები:** myclacks, belly-bell, my-toolkits. შემოსავალი რეკლამიდან; ჯერ არ არიან დამტკიცებული („Low value content“).
- **Affiliate:** askgifty-ის ბმულები Amazon search-ზე `tag=nathan120e-20`-ით; ფასები მიახლოებითია („~$40“). PA-API-ს 3 გაყიდვა სჭირდება.
- **პროფილ-საიტები:** brideinvitation (ონლაინ საქორწილო მოსაწვევები ქართულად), khomeriki.design (Nodari-ს პორტფოლიო), classygreens (ფოტო ატელიე, AdSense არასოდეს).
- **YMYL:** „Your Money or Your Life“ — ჯანმრთელობის/ფინანსების თემა, სადაც Google განსაკუთრებით მკაცრია (belly-bell).
- **GSC / Request indexing / sitemap resubmit:** Google Search Console და სწრაფი ინდექსაციის მოთხოვნა.
- **IndexNow:** Bing/Yandex-ისთვის URL-ების პირდაპირი შეტყობინება.
- **Crawled/Discovered – currently not indexed:** Google-მა გვერდი იცის, მაგრამ ინდექსში არ შეიყვანა.
- **CTR / პოზიცია / ჩვენება:** GSC-ის მეტრიკები. წესი: ტოპ-20-ში მყოფი, 0 დაწკაპუნების გვერდი = სათაურის გადაწერის კანდიდატი.
- **zip deploy:** Cloudflare Pages direct upload; ყოველი ატვირთვა მთელ საიტს ანაცვლებს, ამიტომ zip-ში ყველა ფაილი უნდა იყოს.
- **BLOGMETA:** askgifty-ის Journal პოსტების გენერირებული head-ბლოკი (`build_catalog.py`-დან). ხელით არ რედაქტირდება.
- **LMP / cycle / conception (belly-bell):**
  - ჩასახვა ≈ LMP + (ციკლი − 14) დღე;
  - მოსალოდნელი თარიღი = LMP + 280 + (ციკლი − 28);
  - due date-იდან ჩასახვა = due − 266 დღე.
