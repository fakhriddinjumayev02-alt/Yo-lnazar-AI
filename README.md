# 🛣️ Yoʻlnazar AI

**Yoʻl xavfsizligini yulduzcha reyting (1★–5★) bilan baholash dasturi.** Yoʻl 100 metrlik boʻlaklarga boʻlinadi, har bir boʻlak atributlari kodlanadi, xavf darajasi hisoblanadi, yoʻl belgilari va chiziqlari meʼyorlarga koʻra tekshiriladi, natija xarita, PDF va Excel hisobotda chiqadi.

**Road safety star rating tool for Uzbekistan.** Splits a road into 100 m sections, codes each section, scores risk with an iRAP-based method, checks traffic signs and markings against national standards, and produces map, PDF and Excel reports. Interface in Uzbek, English and Russian.

![Python](https://img.shields.io/badge/python-3.10%2B-blue) ![Streamlit](https://img.shields.io/badge/streamlit-1.68-FF4B4B) ![Tillar](https://img.shields.io/badge/UI-uz%20%7C%20en%20%7C%20ru-2ea44f) ![Tests](https://img.shields.io/badge/tests-16%20passed-brightgreen)

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://yolnazar-ai.streamlit.app)

**🌐 Onlayn sinab koʻring / Live demo:** https://yolnazar-ai.streamlit.app

> Onlayn versiyada kiritilgan maʼlumotlar server qayta ishga tushganda oʻchadi. / Data entered in the demo is reset when the server restarts.

> ⚠️ Baho **iRAP yulduzcha reyting metodikasi asosida** hisoblanadi, bu **rasmiy iRAP bahosi emas**. Avariya turlari koeffitsiyentlari hozircha **vaqtinchalik** (4-boʻlimga qarang), shuning uchun natijalar faqat sinov uchun.
>
> Scores follow the iRAP Star Rating methodology but are **not an official iRAP rating**. Crash-type coefficients are **provisional placeholders** for now.

## Imkoniyatlar

- 🗺️ **Yoʻl qoʻshish:** OpenStreetMap’dan koʻcha nomi boʻyicha, GeoJSON/GPX fayldan yoki namuna yoʻl.
- ✏️ **Kodlash:** har bir 100 m boʻlak uchun yoʻl atributlari (tezlik, chiziqlar soni, piyoda oʻtish joyi, yoʻl cheti va h.k.).
- ⭐ **Tahlil:** avtomobil, mototsikl, velosiped va piyoda uchun yulduzcha reyting, xavfni kamaytiruvchi choralar taklifi.
- 🚸 **Belgilar va chiziqlar:** 295 ta belgi, 40 ta yotiq chiziq, 94 ta meʼyor (YHQ 2022, SHNQ, GOST). Notoʻgʻri oʻrnatilgan, koʻrinmaydigan, eskirgan va yetishmayotgan belgilarni topadi.
- 📄 **Hisobot:** tanlangan tilda PDF va Excel.
- 📱 Kompyuterda ham, telefonda ham ishlaydi.

## Tezkor ishga tushirish

```
git clone https://github.com/fakhriddinjumayev02-alt/Yo-lnazar-AI.git
cd Yo-lnazar-AI
pip install -r requirements.txt
streamlit run app.py
```

Dastur `http://localhost:8501` da ochiladi. Batafsil yoʻriqnoma (Anaconda, Spyder, telefon) quyida.

## 1. Oʻrnatish (bir marta)

1. **Anaconda Prompt** ni oching (Windows Start menyusidan).
2. Arxivni ochgan papkaga oʻting, masalan:
   ```
   cd C:\Users\Siz\Desktop\yolnazar_ai
   ```
3. Kutubxonalarni oʻrnating:
   ```
   pip install -r requirements.txt
   ```

Python 3.10 yoki undan yangi versiya kerak (Anaconda'da odatda bor).

## 2. Ishga tushirish

Uch yoʻldan birini tanlang. Dastur brauzerda `http://localhost:8501` manzilida ochiladi.

- **Anaconda Prompt orqali:**
  ```
  streamlit run app.py
  ```
- **Spyder orqali:** `run.py` faylini oching va **F5** (Run) bosing. Toʻxtatish uchun konsoldagi qizil Stop tugmasi.
- **Ikki marta bosish orqali:** `ishga_tushirish.bat` (Python PATH'da boʻlsa ishlaydi, boʻlmasa Anaconda Prompt usulini ishlating).

### Telefondan ochish

Kompyuter va telefon bitta Wi-Fi tarmogʻida boʻlsa, dastur ishga tushganda terminalda chiqadigan **Network URL** (masalan `http://192.168.1.15:8501`) manzilini telefon brauzerida oching. Windows himoya devori (firewall) ruxsat soʻrasa, “Private network” ga ruxsat bering.

## 3. Birinchi qadamlar

1. **Yoʻl qoʻshish** sahifasida yoʻl qoʻshing:
   - *OpenStreetMap*: koʻcha nomi va shaharni yozing, dastur koʻcha chizigʻini oladi (internet kerak);
   - *Fayl*: GeoJSON yoki GPX trek;
   - *Namuna*: sinash uchun toʻqima yoʻl (haqiqiy koʻcha emas).
2. Yoʻl avtomatik ravishda 100 m boʻlaklarga boʻlinadi. **Kodlash** sahifasida har bir boʻlak atributlarini kiriting.
3. **Belgilar va chiziqlar** sahifasida boʻlakdagi belgi va chiziqlarni yozing.
4. **Xarita**, **Boʻlak tahlili** va **Hisobot** sahifalarida natijalarni koʻring. PDF hisobot tanlangan tilda tuziladi.

Chap paneldagi **Rol**: “Muhandis” maʼlumot kiritadi, “Rahbar” faqat koʻradi.

## 4. Muhim: vaqtinchalik qiymatlar

| Nima | Holat |
|---|---|
| Yulduz chegaralari (5★…1★) | iRAP Methodology Fact Sheet #7 (2015) dan olingan |
| 18 ta avariya turi koeffitsiyentlari | **Vaqtinchalik.** iRAP risk factor jadvallari topilmadi, iRAP hujjatlaridan olib almashtirish kerak |
| Chora narxlari | Kiritilmagan. Sozlamalar sahifasida kiritiladi |
| AI aniqlash (video/rasm) | Keyingi bosqich, faqat ulanish nuqtasi bor |

Shuning uchun hozirgi natijalar faqat dasturni sinash uchun. Koeffitsiyentlar `config/irap_factors.json` faylida. Har bir avariya turi uchun qiymatlarni almashtirgach, `status` ni `"irap"` ga va `manba` ga hujjat nomi va sahifasini yozing. Keyin Sozlamalar sahifasida “Sozlama fayllarini qayta yuklash” ni bosing.

## 4a. Yoʻl belgilari va yotiq chiziqlar

**Belgilar va chiziqlar** sahifasi yoʻl belgilari va chiziqlarining notoʻgʻri oʻrnatilganini, holati yomonlashganini va haydovchiga yetarli masofadan koʻrinmasligini meʼyorlarga koʻra aniqlaydi.

- **Katalog:** 295 ta belgi va 40 ta yotiq chiziq. Raqam va nomlar Yoʻl harakati qoidalari (2022) ilovalaridan. Rasmlar litsenziya aniq boʻlmagani uchun berilmagan, faqat raqam va nom.
- **Meʼyorlar:** 94 ta. Har biri hujjat va band bilan `config/traffic_devices.json` faylida. Yoddan olingan qiymat yoʻq.
- **Boʻlak boʻyicha:** muhandis boʻlakdagi har bir belgi va chiziqni oʻlchovlari bilan yozadi (balandlik, chetdan masofa, xavfli joygacha masofa, koʻrinish masofasi, toʻsilganligi, holati, nur qaytarishi, chiziqning yeyilganligi, shtrix va oraliq). Oʻlchanmagan maydon boʻsh qoldiriladi va tekshirilmaydi. Kerak boʻlgan, lekin yoʻq narsani «Yoʻq (kerak edi)» deb yozish mumkin.
- **Tekshiruv** besh turdagi kamchilikni topadi: notoʻgʻri oʻrnatilgan, koʻrinish, holati yomonlashgan, yetishmaydi (boʻlak atributlariga koʻra: piyodalar oʻtish joyi, maktab, svetofor, bekat, burilish va boshqalar) va joyga mos emas (masalan, oʻtish joyi yoʻq joyda «zebra», belgidagi tezlik boʻlak cheklovidan farqli). Koʻrinish masofasi kamida 100 m va boʻlakdagi tezlikka mos toʻxtash masofasidan (SHNQ 2.07.06-24, 13-ilova) kam boʻlmasligi kerak.
- Hech narsa yozilmagan boʻlak koʻrikdan oʻtmagan hisoblanadi va unda «yetishmaydi» chiqarilmaydi.
- Natijalar PDF hisobotda alohida boʻlim va Excel faylida ikki varaq boʻlib chiqadi.
- Namuna yoʻlda bir nechta boʻlakka ataylab xato kiritilgan belgilar qoʻyilgan (1, 6, 10, 15, 20–22-boʻlaklar).

**Manbalar** (sahifadagi «Manbalar» varagʻida havolalari bilan):

| Qisqa nomi | Hujjat |
|---|---|
| YHQ 2022 | Yoʻl harakati qoidalari, VMQ 12.04.2022 yildagi 172-son, 1 va 2-ilovalar |
| SHNQ 2.07.06-24 (1 va 3-qism) | Shahar koʻcha-yoʻllari: loyihalash (koʻrish masofalari) va harakat xavfsizligi (2025) |
| SHNQ 2.05.02-23 | Avtomobil yoʻllari. Loyihalash talablari |
| VMQ 784 (2017) | Yoʻl belgilari oʻlchamlari |
| GOST 23457-86 | Texnik vositalarni qoʻllash qoidalari. SHNQ 2.05.02-23 va SHNQ 2.07.06-24 shu hujjatga havola qiladi |
| GOST R 52289-2004, GOST R 51256-99, GOST R 50597-93 | 23457-86 da yoʻq qiymatlar uchun |
| Vena konvensiyasi 1968 | Oʻzbekiston uchun 1995 yildan amalda, raqamli qiymat bermaydi |
| GOST R 50597-2017 | Faqat maʼlumot uchun (Rossiya standarti) |

**Qaysi hujjat ustun:** 1) YHQ 2022; 2) GOST 23457-86; 3) GOST R 52289-2004 va 51256-99. Ular farq qilsa (masalan, aholi punktidan tashqarida belgi balandligi 2,2 m va 3,0 m), dastur 23457-86 ni asos qiladi va 52289 ni koʻrsatib kichik izoh beradi.

**Raqamlash:** YHQ 2022 dagi raqamlar GOST R 52289-2004 dagidan farq qiladi. Katalogda har bir belgi uchun GOST dagi mos raqam (`gost_ref`) maʼnosiga qarab qoʻyilgan. GOST 23457-86 eski raqamlashda (masalan, undagi 1.14.1 va 1.14.2 oʻtish joyi kengligi bilan farqlanadi).

**Hali manbasi topilmagan** (qiymatlari dasturga kiritilmagan):

- Oʻz DSt 3283:2017 «Yoʻl belgilari. Texnik shartlar»: yuborilgan faylda faqat muqova sahifasi bor edi;
- Oʻz DSt 3419:2019 «Yoʻl chiziqlari. Texnik shartlar»;
- GOST R 52289-2004 ning 7 va 9-jadvallari (chiziq kengliklari): matni buzilgan; asosiy kenglik 0,1 m GOST R 52289 (6.2.31) va GOST 23457-86 dan olingan;
- GOST 32945-2014, 32953-2014, 33220-2015: Oʻzbekiston ularni qabul qilganini koʻrsatadigan manba topilmadi;
- Oʻz DSt 3196:2017 (avtobus bekatlari) va SHNQ 2.07.01-23 ning transport boʻlimi: toʻliq matn ochiq emas;
- YHQ ga 2023–2025 yillardagi oʻzgartirishlar tekshirilmagan;
- Belgilarning rasmiy oʻzbekcha va inglizcha nomlari: hozirgilari ruschadan tarjima.

Hujjat topilganda qiymatni `config/traffic_devices.json` ga manba va bandi bilan yozing, keyin Sozlamalar sahifasida “Sozlama fayllarini qayta yuklash” ni bosing.

## 4b. Telefon ilovasidan dala maʼlumoti (Yoʻlnazar Dala)

Android ilova **Yoʻlnazar Dala** yoʻlda rasm (GPS, vaqt, yoʻnalish bilan), nuqson belgilari, geometrik oʻlchovlar
va GPS izini yigʻadi va hammasini bitta ZIP qilib beradi. Veb-ilovada **📱 Dala maʼlumoti (telefon)** sahifasida
shu ZIPni yuklang: xarita, nuqtalar, oʻlchovlar, rasmlar va iRAP takliflari chiqadi. **Yoʻl sifatida saqlash**
tugmasi izni 100 m boʻlaklarga boʻladi, takliflarni boʻlaklarga yozadi (boʻlaklar «kodlanmagan» boʻlib qoladi,
muhandis tasdiqlaydi). Rasmlar `data/field_photos/` papkasiga yoziladi va GitHub'ga yuklanmaydi (`.gitignore`).

- Oʻlchovdan atributga: boʻlak kengligi → `lane_width`, boʻlaklar soni → `lanes`, yoʻl yoqasi → `shoulder_paved`,
  xavfli obyektgacha masofa → `roadside_distance_*`, GPS izidagi egri radiusi → `curvature`, chuqur/yoriq
  jiddiyligi → `road_condition`.
- Egri chegaralari (R < 200 m juda keskin, 200–400 m keskin) **vaqtinchalik**.
- Namuna fayl: `tests/data/yolnazar_dala_namuna.zip`.

## 5. Papkalar

```
app.py                  dastur kirish nuqtasi
run.py                  Spyder uchun ishga tushirgich
pages/                  sahifalar
yolnazar/               hisoblash, baza, xarita, hisobot modullari
yolnazar/ai/detector.py AI moduli uchun ulanish nuqtasi
config/                 atributlar, koeffitsiyentlar, yulduz chegaralari, choralar,
                        traffic_devices.json (belgilar, chiziqlar, meʼyorlar, manbalar)
locales/                interfeys matnlari: uz.json, en.json, ru.json
data/                   maʼlumotlar bazasi (yolnazar.db, birinchi ishga tushganda yaratiladi)
tests/                  testlar (pytest)
```

Interfeys matnini oʻzgartirish yoki tuzatish uchun `locales/` dagi fayllarni tahrirlang. Atribut va chora nomlari `config/` dagi fayllarda `label_uz`, `label_en`, `label_ru` maydonlarida.

## 6. Serverga koʻchirish

Dastur oʻzgarishsiz serverda ham ishlaydi (`streamlit run app.py --server.address 0.0.0.0`). Yoʻllarni muhit oʻzgaruvchilari bilan berish mumkin:

- `YOLNAZAR_DB` — maʼlumotlar bazasi fayli;
- `YOLNAZAR_CONFIG` — sozlamalar papkasi;
- `YOLNAZAR_OVERPASS` — OpenStreetMap Overpass API manzili.

Koʻp foydalanuvchi boʻlsa, SQLite oʻrniga PostgreSQL'ga oʻtish uchun faqat `yolnazar/db.py` ni moslash kifoya.

## 7. Testlar

```
pip install -r requirements-dev.txt
pytest -q
```

## 8. Internetga joylash (Streamlit Community Cloud)

1. Kodni GitHub omboriga joylang.
2. share.streamlit.io da GitHub orqali kiring, «Create app» ni bosing.
3. Omborni, `main` tarmogʻini va `app.py` faylini tanlang, «Advanced settings» da Python 3.12 ni tanlang, «Deploy» ni bosing.
4. Ombor maxfiy boʻlsa, dastur avval faqat sizga koʻrinadi: «Share» → «Make this app public».

Eslatma: serverdagi disk vaqtinchalik. Dastur qayta ishga tushganda (yangilanish, uzoq turib qolish) bazaga kiritilgan maʼlumotlar oʻchadi.
Doimiy saqlash uchun tashqi baza (masalan, PostgreSQL) kerak boʻladi.

## Manbalar va litsenziyalar

- Xarita: © OpenStreetMap hissachilari, ODbL litsenziyasi.
- Yulduz chegaralari: iRAP Methodology Fact Sheet #7, Star Rating bands, 18.11.2015.
- PDF shrifti: DejaVu Sans (`assets/fonts/DejaVu_LICENSE.txt`).

## In English

Yoʻlnazar AI (“road watcher”) is a Streamlit app for assessing road safety in Uzbekistan with an iRAP-based star rating.

- Add a road from OpenStreetMap (street + city), a GeoJSON/GPX file, or a built-in sample road; it is split into 100 m sections.
- Code road attributes per section; the app scores each section for vehicle occupants, motorcyclists, cyclists and pedestrians and suggests countermeasures.
- Record traffic signs and road markings per section; 94 rules from Uzbek traffic rules (2022), SHNQ and GOST standards flag wrong placement, poor visibility, wear and missing devices.
- Export PDF and Excel reports in Uzbek, English or Russian.

Run locally: `pip install -r requirements.txt` then `streamlit run app.py`. Tests: `pip install -r requirements-dev.txt` then `pytest -q`.

Not an official iRAP rating. Crash-type coefficients in `config/irap_factors.json` are provisional placeholders until replaced with values from iRAP documentation. Map data © OpenStreetMap contributors (ODbL). Fonts: DejaVu (see `assets/fonts/DejaVu_LICENSE.txt`).
