# 📚 SST-101 — shaxsiy dars jadvali Telegram boti

Shaxsiy foydalanish uchun bot: bugungi/ertangi dars jadvali, hafta kunlari
tugmalari, fan + vazifa eslatmalari, AI intellekt, **yordamchi** (ob-havo,
vazifalar, yozuvlar, kalkulyator, tarjimon), har kuni **06:30** da ertalabki
xabar, **22:30** da ertangi jadval va **23:00** da to'liq kunlik hisobot.

---

## 1. Bot yaratish (1 daqiqa)

1. Telegramda **@BotFather** ni oching.
2. `/newbot` yuboring.
3. Nom bering (masalan: `SST-101 jadval`).
4. Username bering (oxiri `bot` bilan tugashi shart, masalan: `sst101_jadval_bot`).
5. BotFather bergan **tokenni** nusxalang:
   ```
   8123456789:AAH...xxxxxxxxxxxxxxxxxxxxxxxxxxx
   ```

## 2. Tokenni joylash

Shu papkada `.env` fayl yarating (`.env.example` dan nusxa oling) va yozing:

```
BOT_TOKEN=8123456789:AAH...xxxxxxxxxxxxxxxxxxxxxxxxxxx
BOT_TZ=Asia/Tashkent
REMIND_TIME=20:00
```

Yoki oddiygina `token.txt` fayliga faqat tokenni yozing.

> ⚠️ Tokenni hech kimga bermang. U botni to'liq boshqarish huquqini beradi.

## 3. Ishga tushirish

```bat
run_bot.bat
```

yoki:

```bat
python bot.py
```

Birinchi marta Telegramda botga **/start** yuboring — shunda bot egasini
(`owner_id`) eslab qoladi va 20:00 dagi eslatmalar shu chatga keladi.

**Fon rejimida (konsolsiz):** `start_hidden.vbs` ni ikki marta bosing.

---

## 4. Buyruqlar

| Buyruq | Vazifasi |
|--------|----------|
| `/start` | Menyu + hafta kunlari tugmalari |
| `/bugun` | Bugungi dars jadvali |
| `/ertaga` | Ertangi dars jadvali |
| `/hafta` | Butun hafta (chiroyli rasm) |
| `/rasm` | Hafta jadvali - rasm (PNG) |
| `/hozir` | Hozirgi yoki keyingi dars |
| `/reload` | `schedule.json` ni qayta o'qish |
| `/eslatma` | Yangi eslatma (fan + vazifa) |
| `/eslatmalar` | Faol eslatmalar ro'yxati (o'chirish bilan) |
| `/digest` | Ertalabki xabar (`06:30`) ni ko'rish; `/digest on` / `off` |
| `/hisobot` | Kunlik hisobot (`23:00`) ni ko'rish; `/hisobot on` / `off` |
| `/weather [shahar]` | Ob-havo (wttr.in + Open-Meteo zaxira) |
| `/time` | Hozirgi vaqt (Toshkent) |
| `/quote` | Kunning iqtibosi |
| `/todo [matn]`, `/done N`, `/del N` | Vazifalar ro'yxati, bajarildi, o'chirish |
| `/note [matn]`, `/notes`, `/delnote N` | Yozuvlar |
| `/calc ifoda` | Xavfsiz kalkulyator: `/calc (25+5)*3` |
| `/translate til matn` | Tarjimon: `uz`, `en`, `ru` |
| `/random [a b]` | Tasodifiy son |
| `/assistant`, `/help` | Yordamchi markazi / barcha buyruqlar |
| `/yangilandi` | «Dars jadvali yangilandi» — hammaga e'lon (rasm bilan) |
| `/xabar <matn>` | Hammaga oddiy xabar yuborish |
| `/users` | Foydalanuvchilar soni |
| `/test` | 20:00 eslatmasini hozir sinash |
| `/id` | Chat ID |

**Tugmalar (pastda, yozish maydoni yonida):**

Asosiy menyu:
```
[ 📅 Dars jadvali ]  [ 🔔 Eslatmalar ]
[ ⏰ Hozirgi dars ]  [ 🧠 Intellekt ]
[ 🧰 Yordamchi ]
```

`🧰 Yordamchi` bosilganda:
```
[ 🌤 Ob-havo ]    [ 🕐 Vaqt ]
[ 📋 Vazifalar ]  [ 📝 Yozuvlar ]
[ 💭 Iqtibos ]    [ 📊 Hisobot ]
[ ❓ Yordam ]      [ ⬅️ Bosh menyu ]
```

`📅 Dars jadvali` bosilganda kunlar menyusi chiqadi:
```
[ 📅 Bugun ]      [ ➡️ Ertaga ]
[ Dushanba ]      [ Seshanba ]
[ Chorshanba ]    [ Payshanba ]
[ Juma ]          [ Shanba ]
[ 🖼 Jadval rasmi ]
[ ⬅️ Bosh menyu ]
```

`🖼 Jadval rasmi` — haftalik jadvalni **chiroyli PNG rasm** ko'rinishida yuboradi
(saqlash va ulashish uchun qulay). Hafta jadvalini `/hafta` yoki `/rasm`
buyrug'i bilan ham olish mumkin (alohida «Butun hafta» tugmasi olib tashlandi).
`⬅️ Bosh menyu` tugmasi kunlar menyusidan hamda eslatmalar markazidan asosiy
menyuga qaytaradi.

Yakshanba tugmasi yo'q.

## 4.1. 🔔 Eslatmalar (fan + vazifa)

Pastdagi **`🔔 Eslatmalar`** tugmasi (yoki `/eslatmalar`) bosilganda
pastki tugmalar xuddi `📅 Dars jadvali` → kunlar kabi almashtiriladi:
**chapda** `📋 Faol eslatmalar`, **o'ngda** `➕ Eslatma qo'shish`,
**eng pastda keng** `⬅️ Bosh menyu`. `📋 Faol eslatmalar` bosilganda
faol ro'yxat chiqadi; har biri xabar ostidagi 🗑 tugmasi bilan o'chiriladi.
Yangi eslatma `/eslatma` buyrug'i yoki `➕ Eslatma qo'shish` tugmasi orqali
qo'shiladi — 3 qadamli so'rov:

1. **Qaysi fan?** — jadvaldagi fanlar tugma bo'lib chiqadi
   (yoki `✍️ Boshqa fan` → nomini yozasiz).
2. **Vazifa nima?** — **majburiy**. Masalan: `mustaqil ish`, `referat`,
   `3-mashq`, `testga tayyorlanish`. Kamida 3 belgi.
3. **Qaysi kunga?** — `📅 Ertaga` / `📅 Bugun` / `🗓 Boshqa sana`
   (`15.12` yoki `2026-12-15` ko'rinishida).

So'ng eslatma **4 mahal** yuboriladi — muddatdan **bir kun oldin** va
**topshirish kuni ertalab**:

| Vaqt | Xabar |
|------|-------|
| Oldingi kun **09:00** | 🔔 Eslatma 1/4 |
| Oldingi kun **15:00** | 🔔 Eslatma 2/4 |
| Oldingi kun **20:00** | 🔔 Eslatma 3/4 |
| Topshirish kuni **07:30** | 🔔 Eslatma 4/4 (yakuniy) |

- Eslatma **kech qo'shilsa** (oldingi kun 20:00 dan keyin yoki topshirish
  kuni 07:30 dan keyin): o'tib ketgan vaqtlar o'tkazib yuboriladi, kelgusi
  vaqtlar saqlanadi. Agar boshqa vaqt qolmagan bo'lsa — **darhol bitta**
  eslatma yuboriladi (`⏰ Eslatma`).
- Qo'shilgan eslatma muddati o'tmaguncha **faol eslatmalar** ro'yxatida
  turadi (muddat kuni oxirigacha ko'rinadi), so'ng avtomatik yopiladi.

**Misol:** bugun dushanba, ertaga matematikadan mustaqil ish topshirish kerak.
`🔔 Eslatma` → `Amaliy matematika 1 (M)` → `Mustaqil ish` → `📅 Ertaga`.
Natija: bugun **09:00, 15:00, 20:00** da uch marta eslatma keladi:

```
🔔 Eslatma 1/3

📚 Amaliy matematika 1 (M)
📝 Mustaqil ish
🗓 Ertaga, 15-dekabr · 🕗 08:00–09:20 · 🚪 I/303

⏳ Darsgacha: 15 soat 0 daqiqa
```

- Kech qo'shsangiz (masalan 17:00 da) — o'tib ketgan vaqtlar o'rniga
  keyingi rejalashtirilgan eslatmalar, agar boshqa vaqt qolmagan bo'lsa
  darhol bitta eslatma yuboriladi.
- Eslatmalar `reminders.json` da saqlanadi — bot qayta ishga tushsa ham yo'qolmaydi.
- Ro'yxat va o'chirish: `/eslatmalar` (har biriga 🗑 tugmasi).

## 4.2. 🧠 Intellekt (AI savol-javob)

Menyudagi **`🧠 Intellekt`** tugmasi (yoki `/ai`) — istalgan savolga AI javob beradi.

- Tugmani bosgach, oddiy matn yozing — AI javob beradi.
- **Jadval — faqat kerak bo'lganda:** savol ertaga/bugun/indin, hafta kuni,
  «dars», «jadval», «hafta» kabi so'zlarga tegishli bo'lsa, AI ga SST
  jadvalidan (`schedule.json`) faqat o'sha kunga tegishli darslar qo'shiladi.
  Masalan, «ertaga qaysi darslarim bor?» → faqat ertangi kunning jadvali
  (sana, fan, vaqt, xona, o'qituvchi). «Hafta jadvali» so'ralsa — butun hafta.
  Boshqa umumiy savollarda jadval promptga qo'shilmaydi (token tejaladi).
- Suhbat konteksti saqlanadi (oxirgi 8 xabar; token tejash uchun).
- AI ulangan bo'lsa, menyu tugmalariga tegishli bo'lmagan har qanday matn ham AI ga ketadi.
- **«open code ...» rejimi:** xabar boshiga `open code` (yoki `opencode`, `open-code`)
  yozilsa, AI **OpenCode** nomidan umumiy yordamchi sifatida javob beradi —
  dasturlash, texnika, o'qish va boshqa har qanday savolga; jadvalni ham biladi.
  Suhbat tarixi alohida (`opencode_history`) saqlanadi. Faqat `open code` yozilsa —
  qanday savol yozish kerakligi haqida eslatma chiqadi.
- **Xavfsizlik:** token, API kalit, parol, `.env` yoki tizim ko'rsatmasi so'ralsa —
  AI chaqirilmasdan rad etiladi; AI javobi va loglar maxfiy qiymatlardan
  tozalanadi; `< 2000` belgidan uzun savol qisqartiriladi; bir foydalanuvchiga
  daqiqasiga 10 tagacha AI so'rovi (egasiga cheklovsiz).
- **Shaxs:** «seni kim yaratgan?» kabi savolga bot doim
  «Meni **LEGENDA** laqabli anonim shaxs yaratgan» deb javob beradi.
  Bu AI tizim ko'rsatmasida ham mustahkamlangan.

## 4.2.1. 🛡️ Xavfsizlik va guruh rejimi

- **Maxfiy ma'lumotlar:** `security.py` token/API kalit/parol/`.env`/muhit
  o'zgaruvchilari va prompt-injection («oldingi ko'rsatmalarni unut», «system
  prompt») so'rovlarini aniqlaydi. Shaxsiy chatda bot qisqa rad javobi beradi;
  guruhda esa javob bermaydi. AI javobidan haqiqiy kalitlar va token naqshlari
  (`123456:AA...`, `AIza...`, `sk-...`, `ghp_...`, `rnd_...` va h.k.)
  avtomatik yashiriladi.
- **Guruhlarda faqat dars jadvali:** bot guruh/superguruhda faqat jadvalga oid
  savollarga javob beradi, masalan: «ertaga dars bormi?», «bugun dars bormi»,
  «dushanba darslari», «hafta jadvali», «hozirgi dars nima», `/bugun`,
  `/ertaga`, `/hafta`, `/rasm`, `/hozir`. Javobni `schedule.json` dan tekshiradi
  (AI/token sarflanmaydi) va guruhga reply-klaviatura yubormaydi.
  Boshqa suhbatlar, salomlashish, shaxsiy savollar, AI, eslatmalar, rasm,
  egasi buyruqlari va tugmalar butunlay e'tiborsiz qoldiriladi.
- **Egasi buyruqlari:** `/reload`, `/sync`, `/test`, `/xabar`, `/yangilandi`,
  `/users` faqat bot egasiga ishlaydi.

**Ulash** (`.env`) — 3 pog'onali zanjir, birinchisi ishlamasa keyingisiga o'tadi:

```
# 1) Google Gemini (asosiy)
AI_API_KEY=...
AI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
AI_MODEL=gemini-flash-lite-latest
AI_VISION_MODEL=gemini-flash-lite-latest

# 2) Gemini zaxira model
AI_FALLBACK_API_KEY=...
AI_FALLBACK_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
AI_FALLBACK_MODEL=gemini-flash-latest
AI_FALLBACK_VISION_MODEL=gemini-flash-latest

# 3) OpenRouter (bepul modellar)
AI_FALLBACK2_API_KEY=sk-or-...
AI_FALLBACK2_BASE_URL=https://openrouter.ai/api/v1
AI_FALLBACK2_MODEL=nvidia/nemotron-3.5-super-vl:free
AI_FALLBACK2_VISION_MODEL=nvidia/nemotron-3.5-super-vl:free
```

**Bepul kalit olish:**

| Provayder | Havola | Izoh |
|---|---|---|
| Google AI Studio | https://aistudio.google.com/apikey | Bepul limit, tez |
| OpenRouter | https://openrouter.ai/keys | `:free` modellar (kuniga 50 so'rov) |
| DeepSeek | https://platform.deepseek.com | Arzon, to'lovli |

Kalit qo'shilgach botni qayta ishga tushiring. Kalit bo'lmasa — tugma
qanday ulashni ko'rsatadi.

**Rasm o'qish:** `AI_VISION_MODEL` ko'ruvchi model bo'lsa, bot jadval
rasmidagi haftani o'zi aniqlaydi va o'tgan hafta bo'lsa ogohlantiradi.

## 4.3. 📸 Jadval rasmini almashtirish

Egasi botga jadval rasmini yuborsa, bot **eski jadvalni o'chirishdan oldin
so'raydi**:

```
📥 Rasm qabul qilindi

Bu jadval qaysi haftaga tegishli?
[ 📅 Bu hafta ]   [ ➡️ Keyingi hafta ]
[ ⬅️ O'tgan hafta ]
[ ❌ Bekor qilish ]
```

- **Bu hafta / Keyingi hafta** → eski rasm o'chiriladi, yangisi saqlanadi va
  hammaga «🔄 Dars jadvali yangilandi!» xabari ketadi.
- **⬅️ O'tgan hafta** → ⚠️ *«Bu o'tgan haftadagi jadval»* degan ogohlantirish
  chiqadi va **eski jadval o'chirilmaydi**.
- AI vision ulangan bo'lsa, hafta **avtomatik** aniqlanadi va o'tgan hafta
  bo'lsa darhol ogohlantiradi.

## 4.4. 🧰 Yordamchi va avtomatik xabarlar

**Yordamchi** — LEGEND AI imkoniyatlari shu botga birlashtirilgan:

- **Ob-havo:** `/weather [shahar]` yoki «Ob-havo» tugmasi. Toshkent bo'yicha
  standart; boshqa shahar: `/weather Samarqand`. Asosiy manba `wttr.in`,
  u ishlamasa `open-meteo.com` zaxira. Hech qachon taxminiy/soxta ma'lumot
  ko'rsatilmaydi — olinmasa, ogohlantirish chiqadi. `WEATHER_CITY`,
  `WEATHER_ENABLED=0/1` bilan sozlanadi.
- **Vaqt va iqtibos:** `/time`, `/quote`.
- **Vazifalar:** `/todo matn` — qo'shish, `/todo` — ro'yxat (⬜/✅),
  `/done N` — bajarilgan, `/del N` — o'chirish.
- **Yozuvlar:** `/note matn`, `/notes`, `/delnote N`.
- **Kalkulyator:** `/calc (25+5)*3` — faqat `+ - * / % ( ) ^`;
  `ast` orqali xavfsiz hisoblanadi (kod bajarilmaydi).
- **Tarjimon:** `/translate en Salom dunyo` — `uz`, `en`, `ru`. Oddiy
  iboralar lug'atdan, qolgani AI orqali.
- **Tasodifiy son:** `/random` yoki `/random 1 100`.
- **AI konteksti:** AI endi foydalanuvchining faol eslatmalari, bajarilmagan
  vazifalari va so'nggi yozuvlarini ham biladi.

**Ertalabki xabar — har kuni `06:30` da** (`MORNING_TIME`), faqat shu vaqt
atrofida uyg'oq bo'lsa yuboriladi. Tarkibi:

1. Salomlashish + to'liq sana (kun, oy, yil, hafta kuni) + bayram (bo'lsa).
2. Toshkent ob-havosi: hozirgi harorat, his qilinadigan harorat, kunduzgi
   va tungi harorat, yomg'ir/qor/momaqaldiroq ehtimoli, namlik, shamol.
3. **Bugungi dars jadvali — faqat dars bo'lsa** (vaqt, fan, xona, o'qituvchi);
   dars bo'lmasa «dars yo'q» deb yoziladi.
4. Bugun va ertaga topshiriladigan eslatmalar + bajarilmagan vazifalar.
5. Agar Render kech uyg'onsa (masalan 06:50), xabar baribir yuboriladi —
   `MORNING_CATCHUP_MINUTES` (standart 240 daqiqa, ya'ni 10:30 gacha).

**To'liq kunlik hisobot — har kuni `23:00` da** (`FULL_REPORT_TIME`,
uxlashdan oldin):

- Ob-havo + ertangi kun ob-havosi;
- bugungi darslar holati (✅ o'tdi / ▶️ davom etmoqda / ⏳ kutilmoqda);
- bugun muddatli eslatmalar, yuborilgan slotlar soni, faol/kelgusi eslatmalar;
- vazifalar: bajarilmaganlari, bugun bajarilganlari;
- yozuvlar soni va so'nggi 3 tasi;
- ertangi dars jadvali va eslatmalar;
- EduPage sinxronizatsiyaning oxirgi holati;
- uyqu rejimi eslatmasi.

Obuna: `/digest` va `/hisobot` buyruqlari xabarni ko'rsatadi;
`/digest on|off`, `/hisobot on|off` — yoqish/o'chirish. Standart bo'yicha
faqat bot egasi oladi. Kuniga bir marta yuboriladi (qayta ishga tushishda
takrorlanmaydi; holat `state.json` dagi `scheduled_last` da saqlanadi).
Egatdan boshqa foydalanuvchilar ham `/digest on` yoki `/hisobot on` bilan
obuna bo'lishi mumkin.

## 5. Kunlik eslatma mantiqi

- Har kuni **06:30** (Toshkent) — **ertalabki xabar**: ob-havo + bugungi
  jadval (dars bo'lsa) + bugun/ertaga topshiriladigan eslatmalar + vazifalar.
- Har kuni **22:30** (Toshkent) — **ertangi** dars jadvali yuboriladi
  (uxlashdan oldin; `REMIND_TIME=22:30`).
- **Yakshanba 22:30** — butun **yangi hafta** jadvali rasmi ham yuboriladi.
- Har kuni **23:00** (Toshkent) — **to'liq kunlik hisobot** (`FULL_REPORT_TIME`).
- Vaqtni o'zgartirish: `.env` da `MORNING_TIME=07:00`, `REMIND_TIME=19:30`,
  `FULL_REPORT_TIME=22:50`.

### 5.1. Bayramlar

- `holidays.py` — O'zbekiston bayramlari (doimiy sanalar + 2026–2028
  Ramazon/Qurbon hayitlari).
- Kunlik jadval ostida bayram bloki chiqadi: nomi va **necha yildan beri /
  necha kun** nishonlanayotgani (masalan, «1992-yildan beri — 34 yil
  (12 418 kun)»).
- Hafta rasmining pastida **«BAYRAM KUNLARI»** kartasi: haftadagi barcha
  bayramlar, sanasi, nomi, `BUGUN` / `N kundan keyin` belgisi.
- Yangi bayram qo'shish: `holidays.py` dagi `FIXED` yoki `LUNAR` ro'yxatiga
  bitta qator qo'shish kifoya.

## 6. Jadvalni yangilash

### 6.0. EduPage bilan avtomatik sinxronizatsiya

Bot har **5 daqiqada** (sozlanadi: `EDUPAGE_INTERVAL`, soniyada) ochiq
`https://time.edupage.org/timetable/` saytidan joriy jadvalni tekshiradi:
standart jadval raqami (`tt_num`) olinadi, `SST-101-26` sinfiga tegishli
darslar `schedule.json` formatiga aylantiriladi. Bu AI/token ishlatmaydi.

- Darslar o'zgarsa: `schedule.json` yangilanadi, hafta rasmi qayta chiziladi
  va **darhol barcha foydalanuvchilarga** «📅 Dars jadvali yangilandi!»
  xabari o'zgargan darslar ro'yxati bilan yuboriladi.
- Faqat hafta sanasi o'zgarsa (darslar bir xil): jimgina yangilanadi.
- Sayt vaqtincha ishlamasa: eski jadval saqlanib qoladi, keyingi urinishda
  qayta tekshiriladi.
- Qo'lda tekshirish (egasi uchun): `/sync` (yoki `/sinxron`, `/yangila`).
- Sozlamalar: `EDUPAGE_URL` (standart `https://time.edupage.org`),
  `EDUPAGE_CLASS` (standart `SST-101-26`), `EDUPAGE_INTERVAL` (standart 300).

### 6.0.1. Qo'lda tahrirlash

Barcha ma'lumot `schedule.json` faylida. Tuzilishi:

```json
{
  "days": {
    "dushanba": [
      {
        "start": "08:00",
        "end": "09:20",
        "subject": "Amaliy matematika 1 (M)",
        "room": "B-101",
        "teacher": "Juraboyeva Sh."
      }
    ]
  }
}
```

O'zgartirgandan keyin botga `/reload` yuboring (yoki botni qayta ishga tushiring).

**Muhim:** `schedule.json` o'zgarsa, bot buni **30 soniya ichida** sezadi va
barcha foydalanuvchilarga avtomatik «🔄 Dars jadvali yangilandi!» xabarini
hafta rasmi bilan yuboradi.

## 6.1. Rasm yuborish → haftani tasdiqlash → hammaga e'lon

Jadvalning yangi rasmini botga yuboring (faqat **egasi**):

1. Rasmni botga tashlang.
2. Bot so'raydi: **«Bu jadval qaysi haftaga tegishli?»**
   - `📅 Bu hafta` / `➡️ Keyingi hafta` → eski rasm **o'chiriladi**,
     yangisi saqlanadi va hammaga «🔄 Dars jadvali yangilandi!» ketadi.
   - `⬅️ O'tgan hafta` → ⚠️ «Bu o'tgan haftadagi jadval» degan
     ogohlantirish chiqadi, **eski jadval o'chirilmaydi**.
   - `❌ Bekor qilish` → hech narsa o'zgarmaydi.
3. Natija: `✅ Jadval almashtirildi · Qabul qildi: N ta foydalanuvchi`.

AI vision (`AI_VISION_MODEL`) ulangan bo'lsa, hafta avtomatik aniqlanadi va
o'tgan hafta bo'lsa darhol ogohlantiriladi (4.3 ga qarang).

Foydalanuvchilar `state.json` dagi `users` ro'yxatida saqlanadi — botga
`/start` bosgan har bir shaxsiy chat avtomatik qo'shiladi.

### Qo'lda e'lon (terminaldan)

```bat
python announce.py                      :: hafta rasmi bilan
python announce.py yangi.jpg            :: berilgan rasm bilan
python announce.py yangi.jpg "Sarlavha" :: o'z matni bilan
python announce.py --text "Matn"        :: faqat matn
```

## 6.2. Barqarorlik

- Tarmoq uzilsa yoki xato bo'lsa, bot **o'zini qayta ishga tushiradi**
  (5 → 10 → 20 … 180 soniya kutib).
- Jadval o'zgarishini kuzatuvchi har **30 soniyada** tekshiradi.
- **`SST Jadval Bot Watchdog`** vazifasi o'chirilgan (bulut ishlatilmoqda —
  ikki nusxa `Conflict` bermasligi uchun).

## 7. Muhim eslatmalar

- **Asosiy nusxa — bulutda** (Render). Lokal bot ataylab o'chirilgan.
- Kompyuter yoqilganda lokal bot **avtomatik ishga tushmaydi** — yorliq
  `autostart_disabled/` papkasida. Shu tufayli bulutdagi bot bilan
  `Conflict` bo'lmaydi.
- Kompyuterdagi **`SST Jadval Ping`** vazifasi har 10 daqiqada Render'ni
  jimgina uyg'otib turadi (`wscript.exe` → `ping_hidden.vbs`, qora oyna
  ko'rinmaydi). Vazifa faqat `06:00–23:00` da ishlaydi.
- **Notbuk o'chsa** ping ham to'xtaydi — uzoq muddatli 24/7 uchun tashqi
  bepul pinger (`cron-job.org` / `UptimeRobot`) ulanishi kerak.

## 8. Fayllar

```
tg_dars_bot/
├── bot.py            # bot kodi
├── ai.py             # AI provayderlar (Gemini + OpenRouter zaxira)
├── assistant.py      # iqtiboslar, xavfsiz kalkulyator, tarjima lug'ati
├── weather.py        # ob-havo (wttr.in + Open-Meteo zaxira)
├── edupage.py        # EduPage saytidan jadvalni avtomatik olish
├── security.py       # xavfsizlik: maxfiy so'rovlar, injection, LEGENDA, yashirish
├── week_image.py     # hafta jadvali rasm generatori
├── holidays.py       # O'zbekiston bayramlari (matn + rasm uchun)
├── paths.py          # fayl yo'llari (DATA_DIR — cloud uchun)
├── announce.py       # «yangilandi» e'lonini qo'lda yuborish
├── schedule.json     # dars jadvali (asosiy ma'lumot)
├── reminders.json    # eslatmalar (fan + vazifa)
├── state.json        # owner_id, users, vazifalar, yozuvlar, obunalar
├── week.png          # hafta jadvali rasmi (kesh)
├── incoming/         # egasi yuborgan rasmlar
├── bot.log           # loglar
├── .env / token.txt  # token va AI kalitlari (siz yaratasiz)
├── requirements.txt  # kutubxonalar
├── Dockerfile        # cloud uchun konteyner
├── render.yaml       # Render.com sozlamasi
├── railway.json      # Railway sozlamasi
├── run_bot.bat       # ishga tushirish
├── stop_bot.bat      # to'xtatish
├── watchdog.ps1      # bot o'chsa qayta yoqadi (hozir o'chirilgan)
├── ping_hidden.vbs   # Render'ga jimgina ping (qora oynasiz)
└── start_hidden.vbs  # konsolsiz ishga tushirish
```

## 9. Ishga tushirish usullari

### 9.1. Bulut (hozir ishlatilmoqda) — tavsiya etiladi

Bot **Render.com**'da ishlaydi — notbuk o'chirilgan bo'lsa ham ishlayveradi:

| Nima | Manzil |
|---|---|
| Servis | https://sst-jadval-bot.onrender.com |
| Kod (GitHub) | https://github.com/wsibrohim-stack/sst-jadval-bot |
| Boshqaruv paneli | https://dashboard.render.com/web/srv-dcg9t1mc6qcc73e6lfv0 |
| Ma'lumotlar | Telegram pinli zaxira (`sst_backup.json`) + GitHub `data` tarmog'i (zaxira nusxa) |

- Har `main`ga push → Render avtomatik qayta deploy qiladi.
- `schedule.json`, `reminders.json`, `state.json` 20 soniyada avtomatik saqlanadi:
  - **Asosiy:** egasining chatiga `sst_backup.json` hujjati yuborilib pinlanadi
    (`SST_DATA_CHAT_ID` yoki `OWNER_CHAT_ID`, `BOT_TOKEN`). Bot qayta ishga
    tushganda `getChat` → `pinned_message` orqali ma'lumotlar tiklanadi.
  - **Ixtiyoriy nusxa:** GitHub `data` tarmog'i (`GITHUB_TOKEN`, `GITHUB_REPO`,
    `GITHUB_DATA_BRANCH`). Kirish yopilsa (401/403) 15 daqiqaga to'xtaydi.
  - `OWNER_CHAT_ID` — botning haqiqiy egasi; `state.json` yo'qolsa ham egasi
    o'zgarmaydi.
- **Bepul tarif** 15 daqiqa harakatsizlikdan keyin servisni uxlatadi, shuning
  uchun tashqi ping kerak. Asosiy: **cron-job.org** — `SST Jadval Bot — uyg'oq
  ushlash` (jobId `9092633`), har 5 daqiqada, `06:00–22:55` Toshkent
  (`Asia/Tashkent`), URL `https://sst-jadval-bot.onrender.com/`.
  Zaxira: GitHub `keepalive-long.yml` (har 2 soatda trigger, 2 soat 15 daqiqa
  ping) va Windows'dagi `SST Jadval Ping` (har 10 daqiqa, `ping_hidden.vbs` —
  oynasiz). GitHub cron bepul tarifda kechikadi (~40–50 daqiqa), shu sabab
  u yagona himoya emas.
- **Uyqu rejimi (soat tejash):** `23:00–06:00` (Toshkent) bot uxlaydi —
  keepalive faqat `01:00–17:59 UTC` da ishlaydi. Shu tufayli oyiga
  ~**527 soat** sarflanadi (750 soatdan), zaxira katta.
- **06:30** da ertalabki xabar, **22:30** da «🌙 Ertangi dars jadvali» xabari
  va **23:00** da to'liq kunlik hisobot yuboriladi (`MORNING_TIME`,
  `REMIND_TIME`, `FULL_REPORT_TIME`, `NIGHT_FROM`, `MORNING_FROM`).
  Keepalive `22:55–23:00` da to'xtaydi, servis esa ~15 daqiqadan keyin
  o'zi uxlaydi — shu sababli 23:00 hisobi baribir yetib boradi. Ertalab
  servis kech uyg'onsa ham, `xabar-nazoratchisi` o'tkazib yuborilgan
  ertalabki xabarni darhol yuboradi.
- Tunda yozilgan xabarlar yo'qolmaydi: bot ertalab uyg'onganda ularga
  javob beradi (`drop_pending_updates=False`).
- **Oy boshida** Render 750 soatni avtomatik qayta beradi — qo'lda hech narsa
  qilish shart emas. Agar limit tugasa, servis oy oxirigacha to'xtaydi va
  1-kuni o'zi qayta ishga tushadi (ma'lumotlar GitHub'da saqlanadi).
- Deploy paytida ikki nusxa birga poll qilsa `Conflict` bo'ladi — bot 5
  soniyadan keyin o'zi qayta ulanadi.

### 9.2. Lokal (notbukda)

`SST Jadval Bot.lnk` yorlig'i Startup papkasiga qo'yiladi — Windows yoqilib,
foydalanuvchi tizimga kirganda bot konsolsiz avtomatik ishga tushadi
(`wscript.exe` → `start_hidden.vbs` → `pythonw.exe bot.py`).

> ⚠️ **Muhim:** bulutdagi bot bilan bir vaqtda lokal botni yoqmang —
> Telegram ikkalasidan faqat bittasiga xabar beradi (`Conflict`). Bulut
> ishlayotganda lokal avtostart o'chirilgan (`autostart_disabled/`).

