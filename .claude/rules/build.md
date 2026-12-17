---
paths:
  - "tools/**"
  - "data/**"
  - "films/**"
  - "content.js"
---

# ตัวสร้าง `tools/build.py` และทางเดินของข้อมูล

`data/*.json` + ค่าตั้งบนสุดของ `tools/build.py` → `build.py` เขียน:

1. **`content.js`** (`window.FINNIX` · `window.FINNIX_JOURNEY`) ที่ `app.js` อ่านตอนรัน — ห้ามแก้มือ
2. **หน้ารุ่น `films/<id>.html`** ทั้งไฟล์จากเทมเพลต `series_page()` หนึ่งหน้าต่อรุ่นใน `films.json` — ห้ามแก้มือ
3. **บล็อกร่วม** ระหว่างเครื่องหมายคู่ `<!-- @ชื่อ -->`…`<!-- @end ชื่อ -->` ทุกหน้าต้องมีอย่างละ 1 คู่ ไม่งั้น build exit 1 (เจอเครื่องหมาย `@next` ที่เลิกใช้แล้วก็ exit 1):
   `<!-- @assets -->` meta ความปลอดภัย + CSS/JS (`HEAD_META` `ASSETS`) · `<!-- @header -->` เมนู (`NAV` · ใส่ `aria-current` เอง) · `<!-- @find-family -->` ท้าย `<main>` (`find_family_block()` — หาร้าน + เพื่อนร่วมทาง แบบเดียวกันทุกหน้า มีเลข 06 เฉพาะหน้าแรก · **หน้าใน `NO_FIND_FAMILY` (ตอนนี้ `/dealers.html` — มีช่องค้นหาร้านของตัวเอง) ต้องไม่มีเครื่องหมายนี้**) · `<!-- @footer -->` (`home_footer_block()` · ลิงก์ที่ `HOME_FOOT`)
4. **บล็อกจากข้อมูล** `<!-- @gen:ชื่อ -->` — ฟังก์ชัน `gen_<ชื่อ>()` ลงทะเบียนใน `GEN` · **ไม่ถูกนับ — ลืมตัวปิด พิมพ์ชื่อผิด หรือชื่อไม่อยู่ใน `GEN` build ก็เงียบ** เพิ่มบล็อกแล้วต้องเปิดหน้าดูว่าเนื้อหาขึ้นจริง
5. **`relativize()`** ขั้นสุดท้าย แปลง `href="/…"` `src="/…"` ทั้งหน้า (รวมส่วนเขียนมือ) เป็น relative ตามความลึก — เว็บเคยอยู่ใต้ path ย่อย `/PJ-Finnix-Film/` (ลิงก์ที่ขึ้นต้นด้วย `/` จะ 404) · ตั้งแต่ 23 พ.ย. 2569 อยู่ที่ root ของ `finnix-film.com` แล้ว แต่ยังคงลิงก์ relative ไว้ ให้ใช้ได้ทั้งสองแบบ และ server ทดสอบแบบ path ย่อยใน skill `browser-verify` ยังใช้ได้

กฎที่ตามมา:

- เนื้อหาระหว่างเครื่องหมายถูกเขียนทับทุก build — แก้ที่ `build.py` ไม่ใช่ในหน้า
- **ไฟล์ `.html` ทุกไฟล์ที่ root คือหน้าเว็บ** ต้องมีเครื่องหมายร่วมครบ 4 คู่ · เพิ่มหน้า = คัดลอก `about.html` → `NAV` / `HOME_FOOT` → หมวดใหม่ใน `merge.css` → build (ขั้นละเอียดใน `docs/HOW-TO-EDIT.md` "เพิ่มหน้าใหม่") · ไฟล์ใน `films/` ที่ชื่อไม่ตรง id ซีรีส์ทำ build ล้ม (`ValueError`) — ลบซีรีส์ต้องลบไฟล์หน้ารุ่นเอง
- ในโค้ดเขียนลิงก์ `/films.html` ได้ แต่ attribute อื่นที่เป็น path (`poster` · `srcset` · `data-*` · `url()` ใน `style=""`) ไม่ถูกแปลง ต้องเขียน relative เอง · path ใน `content.js` ไม่มี `/` นำหน้า · **ลิงก์ที่ JS สร้างต้องต่อจาก `ROOT` ใน `app.js`**
- ลิงก์ใน `NAV` `HOME_FOOT` ลงท้าย `.html` (ต่อ `#ส่วน` ได้) — เมนูไฮไลต์ด้วยการเทียบ URL ตรงตัว
- **ซีรีส์ ≠ รุ่น (v10.9)** — บนหน้าเว็บ "ซีรีส์" คือกลุ่ม (`films.json` `"groups"`: CERAMIC = EXTRA CLEAR · CERAMIC PLUS · CERAMIC · UV GUARD · METALIZE (v11.3 เดิม TITANIUM) = TITANIUM · CRYSTALIZE · PRIME = CERAMIC BLACK · SHIELD · SUPREME) ส่วน 9 ตัวข้างในเรียกว่า **"รุ่น"** · ในโค้ดคีย์ `series` / `SERIES` / `series_page()` ยังหมายถึงรุ่น (ชื่อเดิม ไม่ได้เปลี่ยน) · ลำดับใน `groups` = ลำดับการ์ดและเลขหน้ารุ่น · รุ่นที่ไม่อยู่ในกลุ่มเดียว build ล้ม (`ValueError`)
- **ตัวเลขและราคาทุกตัวบนเว็บมาจาก `data/films.json`** · เบอร์ · LINE · Facebook · ข้อมูลบริษัทอยู่ที่ `SITE` ที่เดียว (`None` = "รอข้อมูล" · ใส่ `line_url` / `facebook_url` แล้วไอคอนท้ายเว็บกดได้เอง · LINE ใส่แล้ว v11.12 — เปลี่ยน `line_id` ต้องแก้ `line_url` ด้วย)
- **ค่าตั้งไหนอยู่ที่ไหน** (`SITE` `NAV` `HOME_FOOT` `ASSETS` `SERIES_CARD` `SERIES_PHOTO` `NEED_PHOTO` `HOME_FILMS` `CAR_3D` …) ดูตาราง "แก้อะไร แล้วทำอะไร" ใน `tools/README.md` — เพิ่มค่าตั้งใหม่ใน `build.py` ต้องเพิ่มแถวที่นั่นด้วย

## รันคำสั่ง

- `python tools/build.py` (ไม่มี `--check`) **เขียนไฟล์** — รันหลังแก้ `data/*.json` · ค่าตั้งใน `build.py` · เพิ่มหน้า · สร้างทั้งเว็บทุกครั้ง (รู้จักแค่ `--check` · ไม่มีสร้างทีละหน้า) · เครื่องหมายร่วมไม่ครบ = **เขียนไฟล์ทุกหน้าไปก่อน** แล้วค่อยพิมพ์บรรทัด `***` + exit 1 — exit 1 ไม่ได้แปลว่าไม่มีไฟล์ถูกแก้ แก้แล้วรันใหม่จนไม่เหลือ `***`
- exit 1 อีกสองกรณี: ผลงานใน `gallery.json` มี `"photo"` แต่ไม่พบ `assets/works/<photo>-1.jpg` (ต้องรัน `work_photos.py` ก่อน) · มีโมเดลรถ 3D แต่ `CAR_3D["credit"]` ว่าง
- `python tools/car_posters.py` — ภาพนิ่งรถ 3D `assets/3d/car-<n>.jpg` (Chrome headless + SwiftShader) · รันก่อน build เมื่อเปลี่ยนโมเดล / `CAR_3D['orbit']` / `CAR_3D['glass']`
- `python tools/logo_white.py` — โลโก้ซีรีส์ฉบับพื้นมืด `assets/series/logo-<id>-white.png` (ffmpeg) · รันก่อน build เมื่อเปลี่ยนโลโก้ซีรีส์ · ข้ามรุ่นใน `HAND_MADE` (v11.5 ผู้สั่งงานส่งฉบับพื้นมืดมาเอง)
- `python tools/work_photos.py` — ภาพผลงาน `assets/works/<photo>-<n>.jpg` จากคลังต้นฉบับ (ffmpeg · เบลอป้ายทะเบียนตาม `blur` ใน `gallery.json` · 800×800 · ลบ EXIF/GPS) · รันก่อน build เมื่อเพิ่ม/แก้ผลงาน · **ต้นฉบับยังไม่เบลอป้าย อยู่นอก repo เท่านั้น**
- `python tools/format_css.py <ไฟล์>` (ไม่มี `--check`) เขียนทับไฟล์ — **อย่ารันกับ `merge.css`** จะจัดบรรทัดใหม่ทั้งไฟล์ (diff หลายร้อยบรรทัด)
