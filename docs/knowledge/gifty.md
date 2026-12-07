# Gifty (askgifty.com): სესიის შეჯამება

> დაწერილია 2026-12-07-ს, repo-სა და git ისტორიაზე დაყრდნობით. პროექტის სახელმძღვანელოა `CLAUDE.md`, ისტორია და გადაწყვეტილებები კი `docs/decisions.md`-შია. ორივე წაიკითხე, სანამ რამეს შეცვლი.
> ამ ფაილში საიდუმლო მონაცემები (გასაღებები, ტოკენები, პაროლები) არ არის.

---

## 0. პროექტის ბარათი

**Repo:** `easyvibesuxui-sketch/Gifty` (GitHub, public)

**ბრანჩები:**

| ბრანჩი | სტატუსი |
|---|---|
| `main` | **უახლესი, production.** push → Cloudflare Pages ავტომატურად აქვეყნებს. HEAD: `c80cc1a` (2026-12-06) |
| `claude/admiring-hopper-2qvbzy` | ამ სესიის სამუშაო ბრანჩი. `main`-ის ტოლია (fast-forward), ცალკე commit-ები არ აქვს |
| `seo/head-tags-2026-12-01` | PR #1-ის ბრანჩი, უკვე merged |
| `seo/guide-links` | PR #2-ის ბრანჩი, უკვე merged |
| `seo/blog-article-meta` | PR #3-ის ბრანჩი, უკვე merged |

`seo/*` ბრანჩებზე `main`-ს თითო commit აკლია (squash-merge-ის შედეგი). შინაარსი უკვე `main`-შია და ამ ბრანჩების წაშლა შეიძლება.

**Pull request-ები:** ღია PR არ არის.

| # | სათაური | მდგომარეობა |
|---|---|---|
| 1 | SEO: homepage title, description, h1, share tags; descriptions on every page; sitemap lastmod | merged 2026-12-01 |
| 2 | SEO: guide links from homepage and every footer | merged 2026-12-02 |
| 3 | SEO: share tags + BlogPosting JSON-LD on Journal posts | merged 2026-12-03 |

**ლაივ ბმულები:**
- საიტი: https://askgifty.com. `www.askgifty.com` და ძველი `https://gifty-5r4.pages.dev` 301-ით აქ გადადის.
- გიდები: https://askgifty.com/gifts/ · Christmas: https://askgifty.com/gifts/christmas-gifts
- Branch preview: `https://claude-admiring-hopper-2qvbz.gifty-5r4.pages.dev`. preview-ზე `GEMINI_KEY` არ არის, ამიტომ AI ძიება იქ არ მუშაობს.
- GitHub Pages / Vercel: არ გამოიყენება.
- Figma: ბმული ან node id ამ პროექტში არ გამოყენებულა (უცნობია, არსებობს თუ არა).

**ტექნოლოგიები:** სტატიკური HTML/CSS/vanilla JS (framework-ის და npm build-ის გარეშე) + Cloudflare Pages Functions (JS) + Cloudflare KV + ერთი ცალკე Cloudflare Worker (`gifty-mailer`) + Google Gemini API + Python 3 build სკრიპტი.

**გაშვება, ბილდი, ტესტი:**
```bash
# ლოკალურად (საჭიროა .dev.vars ფაილი GEMINI_KEY-ით — gitignored, .dev.vars.example-დან)
npx wrangler pages dev                 # http://localhost:8788  (public/ + functions/)

# კატალოგის/გიდების/sitemap-ის/homepage grid-ის/Journal meta-ს ბილდი
python3 scripts/build_catalog.py       # data/products.py-ის შეცვლის შემდეგ ყოველთვის

# საიდუმლოების შემოწმება — ყოველი commit-ის წინ, უნდა დაწეროს PASS
bash scripts/check-secrets.sh

# Bing/Yandex-ისთვის ახალი გვერდების გაგზავნა (IndexNow)
python3 scripts/indexnow.py

# deploy = push main-ზე (Cloudflare Pages Git integration, პროექტი "gifty")
git push origin HEAD:main

# deploy-ის შემდეგ შემოწმება
curl -s -X POST https://askgifty.com/api/gift -H 'Content-Type: application/json' -d '{"q":"dad who loves coffee"}'
for p in /.dev.vars /wrangler.toml /CLAUDE.md; do curl -sL https://askgifty.com$p | grep -qE 'GEMINI_KEY=|AQ\.[A-Za-z0-9_-]{20,}' && echo "LEAK $p"; done
```
ავტომატური ტესტები (unit/e2e) repo-ში არ არის. ამ სესიაში შემოწმება ასე ხდებოდა: Node-ით, mock fetch-ით, `functions/api/gift.js`-ის ლოკალური გაშვება; Playwright-ით (Chromium უკვე დაყენებულია, `/opt/node-tools/node_modules/playwright`) ეკრანის სურათები 1280px და 390px სიგანეზე; და `curl` ლაივ საიტზე.

---

## 1. მიზანი: რას ვაკეთებდით და რატომ

**Gifty** არის AI საჩუქრების მაძიებელი ინგლისურენოვანი, საერთაშორისო (ძირითადად US) აუდიტორიისთვის. **ქართული ბაზრისთვის არ არის**. მომხმარებელი აღწერს ადამიანს (მაგ. „dad who loves coffee and fishing, under $50“), AI სთავაზობს 3–4 რეალურ პროდუქტს და ლინკი Amazon-ზე მიდის affiliate tag-ით.

**შემოსავლის მოდელი:** Amazon Associates-ის საკომისიო. ზედმეტი ფასი მომხმარებელს არ ეხება.

პროექტი ძველი Cowork-იდან გადმოვიდა. ამ სესიის მიზანი იყო, რომ საიტი რეალურ, შემოსავლიან და Google-ში მოსაძებნ პროდუქტად ექცია. სამუშაო ფაზებად წარიმართა:
1. **ფაზა 1:** მოწესრიგება და შემოსავალი. ყალბი ციფრები და ელფოსტები მოვაშორეთ, დავამატეთ Amazon tag და AI ძიების სტაბილურობა.
2. **ფაზა 2:** დომენი `askgifty.com`, ელფოსტა, გადამისამართება, SEO-ს საფუძვლები.
3. **ფაზა 3:** პროდუქტების კატალოგი, SEO გიდების გვერდები; AI კატალოგიდან ირჩევს.
4. შემდეგ: სეზონური კონტენტი (Christmas), Journal სტატიები, SEO meta-ები.

---

## 2. რა გაკეთდა

### ფუნქციები / გვერდები (ყველა ლაივზეა)
- **მთავარი გვერდი** (`public/index.html`): hero ვიდეო, AI ძიება hero-ში, სტატისტიკა მართალი ციფრებით (4 იდეა, ~3 წმ, რეგისტრაციის გარეშე, $0) და „Curated right now“ grid. grid-ი 12 პროდუქტს აჩვენებს კატალოგიდან (generated) ფილტრებით: Everything / Under $50 / Splurge / For her / For him.
- **AI ძიება** (`/api/gift`): Gemini ჩვენი კატალოგიდან ირჩევს. დამატებულია ბიუჯეტის ფილტრი, 24 საათიანი edge cache, სათადარიგო პასუხი და 8 წამის deadline. დეტალები §4-შია.
- **კატალოგი:** 189 რეალური პროდუქტი (`data/products.py`).
- **გიდების გვერდები** `/gifts/*`: სულ 31 HTML ფაილი.
  - hub `/gifts/`;
  - 29 ავტომატური გიდი: ადამიანის, ინტერესის, ბიუჯეტის და შემთხვევის მიხედვით;
  - 1 ხელით შედგენილი სექციებიანი გიდი `/gifts/christmas-gifts` (49 საჩუქარი, 7 სექცია).
  - თითოეულ გვერდს აქვს ფასის ფილტრი, ItemList JSON-LD და affiliate ლინკები.
- **Journal (ბლოგი):** `public/blog.html` + `public/blog-*.html`. ძველი 3 სტატია (`blog-post-1..3`) და 8 ახალი (2026-11-29 → 12-06, ავტორი Claude, სხვა სესიიდან). თემები: Secret Santa under $25, dad who wants nothing, host who doesn't drink, mother-in-law, teen who has everything, someone you just started dating, grandparents, stocking stuffers for adults.
- **კონტაქტის ფორმა** (`/api/contact`): შეტყობინება ინახება KV-ში და იგზავნება მფლობელის Gmail-ზე პრივატული Worker-ით.
- **ელფოსტა:** `hello@askgifty.com` და catch-all `*@askgifty.com` → მფლობელის Gmail (Cloudflare Email Routing).
- **SEO:**
  - canonical, `sitemap.xml` (50 URL, `lastmod` git-იდან) და `robots.txt`;
  - meta description და ერთი h1 ყველა გვერდზე;
  - og/twitter ტეგები;
  - JSON-LD (WebSite, WebApplication, ItemList, BlogPosting, BreadcrumbList);
  - IndexNow Bing/Yandex-ისთვის.

### მნიშვნელოვანი ფაილები და ფოლდერები
```
public/                    ← მხოლოდ ეს ქვეყნდება. საიდუმლო აქ არასოდეს!
  index.html               homepage (PROD:START…PROD:END ბლოკი — generated)
  gifts/                   GENERATED გიდები — ხელით არ შეცვალო
  data/products.json       GENERATED
  sitemap.xml, robots.txt  sitemap GENERATED
  blog.html, blog-*.html   Journal (BLOGMETA ბლოკი თითო პოსტში — generated)
  d4dd8172239bc26a91de9c8fa820713e.txt   IndexNow key ფაილი (საჯაროა განზრახ)
  hero.mp4/.webm, hero-poster.jpg        Kling-ით გენერირებული hero ვიდეო
data/products.py           კატალოგის წყარო (SOURCE OF TRUTH)
scripts/build_catalog.py   ბილდი: gifts/*, products.json, lib/catalog.js, homepage grid, sitemap, blog meta
scripts/check-secrets.sh   გაჟონვის სკანერი (AQ. და AIza ფორმატები)
scripts/indexnow.py        IndexNow ping
lib/catalog.js             GENERATED კომპაქტური კატალოგი Function-ისთვის
functions/_middleware.js   301: www + gifty-5r4.pages.dev → askgifty.com
functions/api/gift.js      AI ძიება (Gemini)
functions/api/contact.js   კონტაქტის ფორმა (KV + MAILER)
workers/mailer/            პრივატული Worker "gifty-mailer" (send_email) — Pages-ის ნაწილი არ არის, API-ით იტვირთება
wrangler.toml              Pages config: output dir, KV (RATE, MESSAGES), service binding MAILER
CLAUDE.md                  მთავარი სახელმძღვანელო აგენტებისთვის
docs/decisions.md          ისტორია, რესურსების ID-ები, გოჩები
docs/plan.md               ორიგინალი 100k-პროდუქტის არქიტექტურის გეგმა
```

### ბოლო commit-ები (`main`, ახლიდან ძველისკენ)
| hash | თარიღი | აღწერა |
|---|---|---|
| `c80cc1a` | 12-06 | Journal: Stocking Stuffers for Adults That Actually Get Used |
| `67fe547` | 12-05 | Journal: Christmas Gifts for Grandparents |
| `a8576a9` | 12-04 | Journal: Christmas Gifts for Someone You Just Started Dating |
| `8379233` | 12-03 | Journal: Gifts for a Teen Who Has Everything |
| `9e4b57c` | 12-03 | SEO: share tags + BlogPosting/BreadcrumbList JSON-LD (#3) |
| `92881c1` | 12-02 | SEO: guide links from every page (#2) |
| `6db0596` | 12-02 | Journal: Gifts for a Mother-in-Law |
| `b93b3a3` | 12-01 | SEO: homepage title/description/h1/JSON-LD; sitemap lastmod (#1) |
| `f37dee2` | 12-01 | Journal: Host Who Doesn't Drink |
| `2fe487d` | 11-30 | Journal: Dad Who Says He Wants Nothing |
| `fc62ef0` | 11-29 | Journal: Secret Santa Gifts Under $25 |
| `8ee0eed` | 11-24 | AI search: 8s overall deadline, backup model after 4s |
| `febf521` | 11-23 | AI search: retry once on 429/500/503, third model |
| `90d835b` | 11-23 | AI search: safe failure reasons in fallback |
| `1902740` | 11-23 | Catalogue: +37 products, photographer & wine/whiskey guides |
| `40572bb` | 11-23 | Homepage grid from catalogue, Christmas 2026 guide |
| `9e42860` | 10-04 | IndexNow key + ping script |
| `f1f7151` | 10-04 | AI: server-side budget filter, catalogue fallback |
| `924232a` | 10-04 | AI search picks from the catalogue |
| `da2b97a` | 10-04 | Phase 3: catalogue + 27 SEO guides |
| `36c4fa7` | 10-04 | Contact form → email via gifty-mailer Worker |
| `14f6864` | 10-04 | Go live on askgifty.com (redirects, hello@) |
| `ccb0ba9` | 10-04 | Brand rename Giftly → Gifty, sitemap/robots/canonical |
| `5a63c64` | 10-02 | AI: hedged calls, edge cache, fallback |
| `f1e806b` | 10-02 | Amazon Associates tag on all links |
| `7ad745a` | 10-02 | Phase 1: honest stats, fake emails removed |
| `05432c6` | 10-01 | (ძველი Cowork-იდან) Studio Loop redesign, hero AI search |

---

## 3. გადაწყვეტილებები და მიზეზები

### მფლობელის წესები და პრეფერენციები (აუცილებლად დაიცავი)
- მფლობელი **ქართულად** წერს. პასუხი ქართულად უნდა იყოს: მოკლე და გასაგები. გრძელი, ბევრვარიანტიანი პასუხები აღიზიანებს. კოდი, ფაილები და პროდუქტების სახელები ინგლისურად რჩება.
- **ბრძანებებს თვითონ არ უშვებს.** აგენტი მთელ ციკლს თვითონ აკეთებს: edit → `check-secrets` → commit → push → ლაივზე შემოწმება → მოკლე ანგარიში.
- გაჩერება მხოლოდ იმისთვის შეიძლება, რასაც მხოლოდ ის გააკეთებს: შესვლა, OAuth/GitHub ნებართვა, გადახდა. თხოვნა „აღარ შემაწუხო ყოველ ნაბიჯზე“ ითქვა, ამიტომ თუ ჩართვა აუცილებელია, ნაბიჯები მიეცი **step-by-step, დანომრილად**, ზუსტი ბმულებით.
- **გასაღებს ჩატში არასოდეს სთხოვო.** credential მხოლოდ environment-ის ფორმაში ან Cloudflare secret-ში უნდა ჩაიწეროს.
- ვიზუალურად მუშაობს: აჩვენე ლაივ ბმული, ნუ აღწერ.
- `main`-ზე პირდაპირ push-ის ნებართვა მისცა („1. ატვირთე“). მას შემდეგ ცვლილებები სამუშაო ბრანჩზეც და `main`-ზეც იტვირთება. PR-ებით მუშაობაც მისაღებია (PR #1–#3 ასე გაკეთდა).
- **ქართული ბაზრისთვის არ არის.** აუდიტორია ინგლისურენოვანია, დომენი `.com`.

### ტექნიკური და ბიზნეს გადაწყვეტილებები
| გადაწყვეტილება | მიზეზი |
|---|---|
| ყალბი სტატისტიკის (100K პროდუქტი, 2.4M) და არარსებული `@giftly.ai` ელფოსტების მოშორება; ასევე „100,000 products“ და „vector database“ ტექსტების | პატიოსნება და Amazon-ის განაცხადის განხილვა; ასეთი ტექნოლოგია რეალურად არ არსებობდა |
| Amazon tag `nathan120e-20` ყველა ლინკზე, `rel="sponsored"` და Amazon-ის სავალდებულო ფრაზა | შემოსავალი; Associates-ის წესები |
| დომენი `askgifty.com` Cloudflare Registrar-ზე (2026-10-03, ვადა 2027-10-03) | `.com` საერთაშორისო აუდიტორიისთვის; Cloudflare = თვითღირებულების ფასი და ავტომატური DNS |
| ბრენდი **Giftly → Gifty** ყველგან | დომენს დაემთხვა; giftly.com დაკავებულია |
| ძველი Direct-Upload პროექტი `giftly` (giftly-aza.pages.dev) წაიშალა | Gemini-ს გასაღებს იყენებდა და SEO-ში დუბლიკატს ქმნიდა |
| ყველაფერი Cloudflare-ზე (khomerik-ის ანგარიში); Easyvibes ანგარიშზე არ გადაიტანეს | მფლობელმა ამ ანგარიშზე დატოვება ამჯობინა |
| კატალოგი **სტატიკურ** Python data ფაილში, Supabase/pgvector-ის ნაცვლად | ~200 პროდუქტისთვის სწრაფი და უფასოა, SEO-სთვის კი საუკეთესო (სტატიკური HTML). `docs/plan.md`-იც 500–2000-ით დაწყებას ურჩევს |
| ფასები მიახლოებითია („~$40“), ლინკები კი Amazon **search**-ია, პროდუქტის გვერდი არა | Amazon PA-API მხოლოდ 3 გაყიდვის შემდეგ იხსნება; სურათები და ზუსტი ფასები ამის შემდეგ დაემატება |
| ხატულები მხოლოდ outline SVG-ია, emoji არა | დიზაინის წესი („slop icons“ აკრძალულია) |
| AI ირჩევს **კატალოგიდან** (id-ებით), გარედან მაქსიმუმ 1 პროდუქტი | ლინკები ყოველთვის რეალურ პროდუქტზე მიდის, ფასები ჩვენია, ჰალუცინაცია ნაკლებია |
| ბიუჯეტს სერვერი ამოიცნობს და ფილტრავს | Gemini $50-ის ბიუჯეტზე $80-იან ნივთს სთავაზობდა |
| hedged მოდელები, retry, 8 წამის deadline, კატალოგზე დაფუძნებული fallback | Google ხშირად აბრუნებს 503/429-ს; ვიზიტორს შეცდომა არასოდეს უნდა ნახოს და დიდხანს არ უნდა ელოდოს |
| კონტაქტის მეილი ცალკე Worker-ით (`gifty-mailer`) | Pages-ის wrangler.toml `send_email` binding-ს არ იღებს (build failure დადასტურდა) |
| Cloudflare API ტოკენი environment credential-ად ინახება (proxy ჰედერს თვითონ ამატებს) | აგენტი ტოკენს ვერასოდეს ხედავს; მფლობელმა სთხოვა: „ყველა ნაბიჯზე ნუ მომწერ“ |

---

## 4. ტექნიკური დეტალები

### არქიტექტურა
```
ბრაუზერი ── askgifty.com (Cloudflare Pages, პროექტი "gifty")
   │   ├─ static: public/*
   │   ├─ functions/_middleware.js   (301 redirects)
   │   ├─ POST /api/gift     → Gemini API (x-goog-api-key header; key = Pages secret GEMINI_KEY)
   │   │                        ├─ edge cache caches.default (24h, key …/__cache/gift/v5?q=<normalized>)
   │   │                        └─ KV RATE (per-IP rate limit, best-effort)
   │   └─ POST /api/contact  → KV MESSAGES + service binding MAILER → Worker gifty-mailer → send_email → Gmail
   └─ links → amazon.com/s?k=<query>&tag=nathan120e-20
```

### `/api/gift` (functions/api/gift.js)
- მოდელები: `gemini-3.5-flash-lite` → (4 წამში პასუხი თუ არ მოვიდა ან ჩავარდა) `gemini-3.8-flash` → `gemini-3.5-flash`. ბრუნდება ის პასუხი, რომელიც პირველი მოვა. `GEMINI_MODEL` env-ით გადაფარვა შეიძლება.
- `thinkingLevel: LOW`, `responseMimeType: application/json`, `maxOutputTokens: 2048`.
- ერთი ცდის timeout `ATTEMPT_MS=12000`, `HEDGE_MS=4000`, საერთო `DEADLINE_MS=8000`.
- 429/500/503-ზე ერთი retry 700ms-ის შემდეგ. 400-ზე (thinking-ის ფორმა) ხელახლა იგზავნება thinking-ის გარეშე.
- prompt კატალოგს ასე გადასცემს: `id|name|$price|tags`. Gemini აბრუნებს `{"intro","gifts":[{"id","why"}|{"name","price","search","why"}]}`. სერვერი id-ებს ჩვენს მონაცემებზე ასახავს, დუბლიკატებს შლის, გარედან მხოლოდ 1 პროდუქტს უშვებს და ველებს whitelist-ით ფილტრავს.
- ბიუჯეტი: `budgetOf()` ამოიცნობს „$50“, „50 dollars“, „under 50“ ფორმებს. ×1.1-ზე ძვირი პროდუქტი prompt-დანაც და პასუხიდანაც ამოიღება. თუ 3-ზე ნაკლები დარჩა, `catalogPicks()`-ით ივსება.
- fallback (`fallback: true`, 200): `catalogPicks()` სიტყვებს tag-ებად ითარგმნის (`SYNONYMS`); ინტერესის tag ×3, ადრესატის ×1. სახელით hint-ები `HINTS` (whole-word) ×5. `kids` tag −2, თუ ბავშვი არ არის ნახსენები. თითო ინტერესზე ერთი პროდუქტი, ნაგულისხმევად `DEFAULT_IDS`. პასუხს აქვს `detail` (მხოლოდ მოდელი + სტატუსი, გასაღების გარეშე).
- პასუხის ჰედერი `X-Cache: HIT|MISS`. prompt-ის შეცვლისას cache-ის ვერსია უნდა გაიზარდოს (`/v5` → `/v6`).
- XSS: frontend ყველა AI ტექსტს `esc()`-ით ატარებს.

### კატალოგის ბილდი (`scripts/build_catalog.py`)
- შემავალი: `data/products.py` → `P = [(name, price, amazon_query, why, "tags…"), …]`.
  - ადრესატის tag-ები: `dad mom him her kids teens coworker couple`;
  - ინტერესის tag-ები: `coffee tea books cooking gaming travel fitness wellness garden tech art music pets home photo fashion drinks outdoors`;
  - შემთხვევის tag-ები: `anniversary housewarming`.
- `GUIDES`: (slug, ჯგუფი, label, selector-ფუნქცია, სათაური, intro). ბილდი ჩავარდება, თუ გიდს 6-ზე ნაკლები პროდუქტი აქვს.
- `EDITORIALS`: სექციებიანი, ხელით შედგენილი გიდები. პროდუქტები ზუსტი სახელით მიეთითება, უცნობი სახელი ბილდს აჩერებს.
- `HOMEPAGE_PICKS` homepage-ის grid-ს წერს `/* PROD:START */…/* PROD:END */` ბლოკში.
- `FOOTER_GUIDES`: footer-ის ბმულები გენერირებულ გვერდებზე. ხელით დაწერილი გვერდების footer-ი იგივე სია უნდა იყოს.
- `blog_meta()`: ყველა `public/blog-*.html`-ში `<!-- BLOGMETA:START/END -->` ბლოკს წერს. ახალი Journal პოსტი `blog-post-3.html`-ის კოპირებით კეთდება: მისი description **შეცვალე**, მეორე არ დაამატო.
- გამოსავალი: `public/gifts/*.html`, `public/data/products.json`, `lib/catalog.js`, `public/index.html`-ის grid ბლოკი, `public/sitemap.xml` (`lastmod` git-იდან) და Journal-ის meta.
- გიდების CSS მიიღება `public/blog.html`-ის `<style>`-დან + `EXTRA_CSS`.

### მონაცემები და რესურსები (ID-ები საიდუმლო არ არის)
| რესურსი | მნიშვნელობა |
|---|---|
| Cloudflare account | `a2f3243ab8273c87488051f7b57284ba` (მფლობელის ანგარიში, შესვლა Google-ით) |
| Pages project | `gifty` → `gifty-5r4.pages.dev`, custom domains `askgifty.com`, `www.askgifty.com` |
| Zone | `askgifty.com` = `b20d80f8e5802e9ce1cd4eb37c1f37df` (DNS: proxied CNAME @ და www → gifty-5r4.pages.dev; SPF; Google site verification TXT) |
| KV `RATE` | `giftly-rate-limit` · `cc81d5d72b7542edb1bda4afc10e3c60` |
| KV `MESSAGES` | `giftly-messages` · `2d0ee2b4ab954492b1f280a36ae4953e` (key `msg:<inverted-ts>:<id>`) |
| Worker | `gifty-mailer` (workers.dev გამორთულია; მხოლოდ service binding-ით მიიღწევა) |
| Pages secret | `GEMINI_KEY` (Gemini `AQ.`-ფორმატის გასაღები; მხოლოდ `x-goog-api-key` ჰედერში მუშაობს) |
| Amazon Associates | Store ID `nathan120e-20` |
| IndexNow key | `d4dd8172239bc26a91de9c8fa820713e` (საჯაროა განზრახ) |

### დიზაინის სისტემა: „Studio Loop“ (დაბლოკილია, არ შეცვალო)
| Token | Value | გამოყენება |
|---|---|---|
| `--cocoa` | `#2B1810` | ფონი |
| `--cocoa-soft` | `#3A2318` | ბარათები |
| `--blaze` | `#FF4A1C` | მთავარი აქცენტი, blob-ები, ღილაკები |
| `--cream` | `#F5F1E8` | ტექსტი, საძიებო ზოლი |
| `--lilac` | `#C4B5F0` | მეორადი აქცენტი |
| `--butter` | `#F5E960` | ფასები |

- შრიფტები: **Instrument Serif** (სათაურები, ხაზგასმული სიტყვები italic-ით და `--blaze` ფერით) და **Hanken Grotesk** (ტექსტი).
- დიდი მომრგვალებები (20–34px), pill ღილაკები, ნარინჯისფერი SVG blob-ები და film grain.
- ხატულები მხოლოდ outline SVG-ია.
- Hero: ცენტრირებული სათაური (მაქს. ~4.8rem), ცენტრში cream ფერის საძიებო ზოლი, ქვემოთ chips; შედეგები hero-ში ჩნდება. Reference: studioloop.com.
- დიზაინის ისტორია (უარყოფილი ვარიანტები) `docs/decisions.md`-შია.

### ინტეგრაციები
Google Gemini · Amazon Associates · Cloudflare (Pages, KV, Workers, Email Routing, Registrar, DNS) · IndexNow · Google Search Console (DNS-ით დადასტურებულია) · Kling AI (hero ვიდეო, ერთჯერადად).

---

## 5. რა დარჩა და ცნობილი პრობლემები

**მფლობელის მხარეს (👤):**
1. **Google Search Console-ში sitemap-ის გაგზავნა.** დომენის TXT ჩანაწერი არსებობს, მაგრამ `sitemap.xml` გაგზავნილია თუ არა, **უცნობია**.
2. **Cloudflare API ტოკენი ნაწილობრივ მუშაობს.** 2026-12-07-ის შემოწმებით: Zone read და Workers Scripts = OK; DNS records, Pages, KV = „Authentication error“. საჭიროა უფლებების დამატება: Pages Edit, KV Edit, DNS Edit, Email Routing; ზონა `askgifty.com`. სანამ არ გასწორდება, DNS-ის, Pages-ის, KV-ის და ფორმის შეტყობინებების API-ით კითხვა შეუძლებელია.
3. **Gemini-ს ბილინგი (სურვილისამებრ, ფასიანია).** 11-23/11-24-ს AI-ის დაახლოებით 40–50% ჩავარდა (503/429). 12-07-ის შემოწმებაზე 6/6 წარმატებული იყო. მუდმივი გამოსავალია ფასიანი tier aistudio.google.com-ზე. მფლობელს გადაწყვეტილება ჯერ არ მიუღია.
4. **Amazon Associates-ში `askgifty.com`-ის დამატება.** მფლობელმა თქვა, რომ გააკეთა; შემოწმება შეუძლებელია (წვდომა არ გვაქვს). ანგარიშის საბოლოო დადასტურებისთვის 180 დღეში 3 გაყიდვაა საჭირო.

**ტექნიკური (🤖):**
- `/blog`-ზე ფილტრის ღილაკები არ ფილტრავს.
- `blog-post-1..3` ძველი, ზოგადი სტატიებია (2025 წლის თარიღებით).
- პროდუქტების სურათები და ზუსტი ფასები არ არის. ისინი PA-API-ს სჭირდება (3 გაყიდვის შემდეგ).
- სტატისტიკა (Cloudflare Web Analytics, Amazon-ზე გადასვლების თვლა) არ არის, რადგან ტოკენი სჭირდება.
- `catalogPicks` ზოგჯერ სუსტ შედეგს იძლევა თხელ თემებზე (მაგ. „photographer“ → ბავშვის კამერაც).
- `/gifts/` hub-ზე seasonal ბლოკში მხოლოდ Christmas-ია. შემდეგი სეზონებისთვის (Valentine's, Mother's Day) EDITORIALS-ში ახალი გიდებია დასამატებელი.
- hero ვიდეოს 1080p master მხოლოდ მფლობელის კომპიუტერზეა (`.old-design/`); git-ში არ არის.
- `docs/plan.md` 100k-პროდუქტიან Supabase/pgvector არქიტექტურას აღწერს. ის ჯერ არ არის რეალიზებული და ახლანდელი მასშტაბისთვის საჭიროც არ არის.
- `seo/*` ბრანჩები შეიძლება წაიშალოს (merged).

**მფლობელის ღია კითხვები:** ცალსახად ჩამოყალიბებული არ არის. ბოლო მოთხოვნა იყო ზემოთ ჩამოთვლილი 1–3 ნაბიჯი step-by-step. პასუხი, შეასრულა თუ არა, **უცნობია**.

---

## 6. ტერმინები და ბიზნეს-ლოგიკა

| ტერმინი | მნიშვნელობა |
|---|---|
| **Gifty** | ბრენდი (ადრე „Giftly“). დომენი askgifty.com |
| **Affiliate tag / Store ID** | `nathan120e-20`. ლინკში `&tag=`-ით ემატება და Amazon საკომისიოს ამ ID-ზე ჩაწერს |
| **Qualifying purchase** | ყიდვა 24 საათში ჩვენი ლინკიდან. Associates-ის დასადასტურებლად 180 დღეში 3 ასეთი ყიდვაა საჭირო |
| **PA-API** | Amazon Product Advertising API: სურათები, ზუსტი ფასები, პროდუქტის ბმულები. 3 გაყიდვის შემდეგ ხელმისაწვდომია |
| **Catalogue / კატალოგი** | ჩვენი ხელით შერჩეული 189 რეალური პროდუქტი; AI-ის და გიდების წყარო |
| **Guide / გიდი** | `/gifts/<slug>` SEO გვერდი, კატალოგიდან tag-ით ან ფასით ფილტრირებული |
| **Editorial** | ხელით შედგენილი, სექციებიანი გიდი (მაგ. Christmas) |
| **Fallback** | კატალოგიდან სიტყვებით შერჩეული პასუხი, როცა Gemini ვერ პასუხობს. ვიზიტორი შეცდომას არ ხედავს; სათაურში „Hand-picked“ წერია |
| **Hedged request** | სათადარიგო მოდელი იწყება პირველის დასრულებამდე; იმარჯვებს ის, ვინც პირველი უპასუხებს |
| **Journal** | ბლოგი (`/blog`, `public/blog-*.html`), SEO ტრაფიკისთვის |
| **IndexNow** | Bing/Yandex-ისთვის ახალი URL-ების პირდაპირ შეტყობინება (Google არ იყენებს) |
| **Studio Loop** | დაბლოკილი ვიზუალური სტილი (studioloop.com-ის მიხედვით) |
| **Preview deploy** | ყოველი არა-main ბრანჩი Cloudflare Pages-ზე ცალკე URL-ს იღებს |

**ბიზნეს-ლოგიკა მოკლედ:** ვიზიტორი აღწერს ადამიანს → იღებს 4 იდეას (AI ან fallback) → დააჭერს „Find it“ → Amazon-ის ძიება ჩვენი tag-ით → ყიდვის შემთხვევაში ვიღებთ საკომისიოს. ტრაფიკის მთავარი წყაროა Google-ის ორგანული ძიება გიდებზე და Journal-ზე, ამიტომ SEO და სეზონური კონტენტი პრიორიტეტია. ჩვენი ხარჯები: დომენი (~$10–11/წელი), Gemini (უფასო tier ან რამდენიმე დოლარი თვეში); Cloudflare უფასოა.
