"""tools/build.py — ตัวสร้างของเว็บ FINNIX FILM (v6.x)

รันจาก root ของโปรเจกต์:
    python tools/build.py           เขียนไฟล์
    python tools/build.py --check   ตรวจอย่างเดียว ไม่เขียน (ถ้ามีไฟล์ที่ยังไม่ตรง exit 1)

สคริปต์นี้ทำ 4 อย่าง:
  1. content.js              ← data/films.json + dealers.json (ข้อมูลที่ app.js ใช้ตอนรัน)
  2. films/<id>.html ×9       ← data/films.json (หนึ่งหน้าต่อรุ่น · สร้างทั้งไฟล์ — ห้ามแก้ HTML ของหน้ารุ่นตรง ๆ)
  3. บล็อกที่ใช้ซ้ำทุกหน้า    ← ใส่ระหว่างเครื่องหมายในหน้า HTML
        <!-- @assets -->  … <!-- @end assets -->    ลิงก์ CSS / JS ใน <head>
        <!-- @header -->  … <!-- @end header -->    แถบเมนูบน (ใส่ aria-current ให้เองตาม URL)
        <!-- @footer -->  … <!-- @end footer -->    ท้ายเว็บ 4 คอลัมน์ (ไม่มีปุ่มติดต่อลอยแล้ว v8.1)
        <!-- @find-family --> … <!-- @end find-family -->   หาร้าน + เพื่อนร่วมทาง ท้าย <main> (v10.0 แทนแถบ "ตอนต่อไป" · ยกเว้นหน้าใน NO_FIND_FAMILY)
  4. บล็อกที่สร้างจากข้อมูล   ← <!-- @gen:ชื่อ --> … <!-- @end gen:ชื่อ -->  (ดูรายชื่อที่ GEN ท้ายไฟล์)

ทุกอย่างระหว่างเครื่องหมายถูกเขียนทับทุกครั้งที่ build — แก้ที่ไฟล์นี้ ไม่ใช่ในหน้า
สุดท้าย href="/…" src="/…" ทั้งหน้าถูกแปลงเป็น relative (relativize · v8.6) เพื่อให้เว็บอยู่ใต้ path ย่อยของ GitHub Pages ได้
ไฟล์ผลลัพธ์เป็น static ล้วน ลบโฟลเดอร์ tools/ ทิ้งเว็บก็ยังทำงานเหมือนเดิม
"""
import html
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHECK = '--check' in sys.argv


# ============================================================================
#  ค่าที่แก้บ่อย — แก้ตรงนี้แล้วรัน python tools/build.py
#  ค่าที่ยังไม่มีให้ใส่ None — หน้าเว็บจะขึ้น "รอข้อมูล" (v8.8 · ชื่อตัวแปรอยู่ใน data-var) ห้ามเดา
# ============================================================================
SITE = {
    'company': 'บริษัท ฟินนิกซ์ ฟิล์ม จำกัด',
    'copyright_year': 2026,
    'hotline': '0922760563',              # ใช้ใน tel: (ตัวเลขล้วน)
    'hotline_display': '092-276-0563',    # ใช้แสดงบนหน้า
    'line_url': 'https://line.me/R/ti/p/%40finnix-film',   # v11.12 ลิงก์เพิ่มเพื่อน (%40 = @) — None = ไอคอน LINE ท้ายเว็บจาง กดไม่ได้
    'line_id': '@finnix-film',            # v11.12 · เปลี่ยนแล้วแก้ line_url ให้ตรงกันด้วย
    'facebook_url': 'https://www.facebook.com/FinnixFilmCenterThailand',   # v11.13
    'facebook_name': 'FinnixFilmCenterThailand',   # ชื่อที่แสดงที่ /dealers.html
    # v11.14 ช่องสำนักงานใหญ่ที่ /dealers.html#contact
    'instagram_url': 'https://www.instagram.com/finnix.film/',
    'instagram_name': '@finnix.film',
    'tiktok_url': 'https://www.tiktok.com/@finnix_film',
    'tiktok_name': '@finnix_film',
    'address': '1177 ซอย 2 แขวงบางแคเหนือ เขตบางแค กรุงเทพฯ 10160',   # ตามหมุด Google Maps "Finnix wrap Center TH @Bangkhae"
    'map_url': 'https://www.google.com/maps?cid=15060098493955965540',   # หมุดร้านตรง ๆ (ลิงก์แชร์ที่ได้มาเป็นลิงก์นำทางที่มีจุดเริ่มต้นฝังอยู่)
    'email': 'finnixfilm@gmail.com',
    'office_hours': '09:00–18:00 น.',
}

# เมนูบน — (URL, ชื่อที่แสดง) · ปุ่ม "หาร้านใกล้คุณ" อยู่แยกทางขวาเสมอ
NAV = [
    ('/', 'หน้าแรก'),
    ('/films.html', 'ฟิล์ม'),           # ฟิล์มทุกซีรีส์ · v10.0 ส่วนราคาท้ายหน้าเอาออก (ราคาอยู่ที่หน้ารุ่น)
    ('/works.html', 'ผลงาน'),           # v8.3 ย้ายมาแทนตำแหน่ง "เทคโนโลยี"
    ('/about.html', 'เกี่ยวกับเรา'),     # v8.3 หน้าเทคโนโลยีเดิม เปลี่ยนเป็นหน้าเกี่ยวกับเรา · v8.8 ลบ "ลองของจริง" (/experience.html)
]

# ท้ายเว็บ (v7.1 · โครงตามรูปตัวอย่าง messageImage_1791443930138.jpg) — v8.1 ใช้แบบเดียวกันทุกหน้า (เดิมหน้าอื่นใช้ FOOT แถบลิงก์สีอ่อน)
# คอลัมน์ "บริการและการติดต่อ" กับไอคอน Facebook / LINE / โทร สร้างจาก SITE ใน home_footer_block()
HOME_FOOT = [
    ('รู้จัก FINNIX', [('/about.html', 'เกี่ยวกับเรา'), ('/works.html', 'ผลงานที่ติดตั้ง')]),   # v8.4 ลบ /faq.html
    ('ผลิตภัณฑ์', [('/films.html', 'ฟิล์มรถยนต์ทุกซีรีส์')]),   # v8.8 ลบ /experience.html · v10.0 ลบ "ราคา" (/films.html#price เอาออกแล้ว)
]
HOME_FOOT_LOGO = '/assets/logo-finnix-white.png'   # ครอบจาก LOGO FINNIX-01.png (ตัวอักษรขาว · นกและ FILM แดง) — ต้นฉบับอยู่ในคลัง top secret/Finnix/ไฟล์ต้นฉบับ/

# v8.4 meta ความปลอดภัยทุกหน้า (ใส่ใน @assets ก่อน CSS/JS)
#   CSP — สคริปต์ได้เฉพาะไฟล์ของเว็บเอง (ไม่มี <script> inline) · ฟอนต์ Google Fonts · iframe แผนที่ Google เท่านั้น
#         style-src ต้องมี 'unsafe-inline' เพราะมี style="" ในหน้า (ตำแหน่งภาพ ฯลฯ) · เพิ่มบริการภายนอกใหม่ต้องเพิ่มที่นี่ ไม่งั้นถูกบล็อก
#   robots noindex — ไม่ให้ Google เก็บเข้าระบบค้นหา ระหว่างที่ข้อมูลยังไม่ครบ · **เอาออกตอนขึ้นเว็บจริง**
#   v9.5 img-src เพิ่ม blob: — รถ 3D (vendor/model-viewer.min.js) แตกภาพที่ฝังในไฟล์ .glb เป็น blob: URL
#   v11.17 img-src เพิ่ม tile.openstreetmap.org — ภาพแผนที่ที่ /dealers.html (Leaflet)
HEAD_META = [
    '<meta http-equiv="Content-Security-Policy" content="default-src \'self\'; script-src \'self\'; style-src \'self\' \'unsafe-inline\' https://fonts.googleapis.com; font-src \'self\' https://fonts.gstatic.com; img-src \'self\' data: blob: https://tile.openstreetmap.org; frame-src https://maps.google.com https://www.google.com; connect-src \'self\'; object-src \'none\'; base-uri \'self\'; form-action \'self\'">',
    '<meta name="referrer" content="strict-origin-when-cross-origin">',
    '<meta name="robots" content="noindex, nofollow">',
    '<link rel="icon" type="image/png" href="/assets/favicon.png">',   # v8.8 นกแดงครอบจาก logo-finnix-web.png
]

# ไฟล์ CSS / JS ที่ทุกหน้าโหลด (ลำดับมีผล — style → journey → merge)
ASSETS = [
    '<link rel="stylesheet" href="/style.css">',
    '<link rel="stylesheet" href="/journey.css">',
    '<link rel="stylesheet" href="/merge.css">',
    '<script src="/content.js" defer></script>',
    '<script src="/app.js" defer></script>',
]

# ไฟล์ที่โหลดเฉพาะบางหน้า — แทรกก่อน ASSETS (merge.css ทับสไตล์ได้ · app.js ใช้ไลบรารีได้)
PAGE_ASSETS = {
    '/dealers.html': [   # v11.17 แผนที่ร้าน (app.js ส่วนที่ 7)
        '<link rel="stylesheet" href="/vendor/leaflet.css">',
        '<script src="/vendor/leaflet.js" defer></script>',
    ],
}

# ซีรีส์ที่โชว์ที่ /films.html เมื่อไม่ได้เลือกความต้องการ + การ์ดซีรีส์เด่นในส่วน 05 ของหน้าแรก (@gen:featured)
HERO_FILM = 'ceramic'

# v9.5 หน้าแรกส่วน 04 — รถ 3D หมุนดูรอบคัน แทนภาพเมือง (@gen:try-scene · app.js ส่วนที่ 3 · CSS หมวด 5)
#   ใช้ได้เมื่อมีไฟล์โมเดล + ภาพนิ่งครบทุกระดับ — ไม่ครบ = ภาพเมืองเดิม (ไม่มีปุ่มที่กดแล้วเสีย)
#   ภาพนิ่ง car-<n>.jpg = รถมุมเดียวกับ 3D ที่ความเข้มระดับ n สร้างด้วย python tools/car_posters.py (เปลี่ยนโมเดล/มุม/ความเข้ม แล้วสร้างใหม่)
#   ปุ่ม Clear/40/60/80 สลับภาพนิ่งได้ทันที · ไลบรารี (vendor/ ~1 MB) กับโมเดลโหลดเองเมื่อเลื่อนใกล้ถึงส่วน 04 (v9.8 · เดิมกดปุ่ม)
#   ปุ่ม "หมุนดูรถ 3D" ใน HTML ซ่อนไว้ — JS เปิดเมื่อโหลดพลาด (เป็น "ลองใหม่") หรือเบราว์เซอร์เปิดโหมดประหยัดเน็ต
#   glass = ความทึบของกระจกในภาพจำลองตามปุ่ม Clear 40 60 80 ใน index.html (None = กระจกเดิมของโมเดล) — ไม่ใช่ค่า VLT
#     v10.0 Clear 0.35 (เดิม None = กระจกเดิมของโมเดล สีฟ้าอ่อนทึบ 0.25 ใสจนดูเหมือนไม่มีกระจก) — ผู้สั่งงานสั่งให้เข้มขึ้นแต่ไม่ถึงระดับ 40
#     v11.12 ผู้สั่งงานสั่งให้เข้มขึ้นหนึ่งขั้น: 40 = 60 เดิม (0.55 → 0.75) · 60 = 80 เดิม (0.75 → 0.9) · 80 เข้มกว่าเดิม (0.9 → 0.97)
#   credit = เครดิตตามสัญญาอนุญาตของโมเดล (HTML · แสดงใต้ภาพ) — โมเดล CC BY ต้องมี ไม่งั้น build exit 1
#   v9.6 โมเดล "Tesla M3 model" โดย wintrez (Sketchfab · CC BY 4.0) — ต้นฉบับอยู่ในคลัง ต้นฉบับรูปบนเว็บ · ไฟล์ในเว็บดัดแปลงแล้ว 2 อย่าง:
#   เลนส์ไฟหน้า/ท้ายใช้วัสดุ glass ร่วมกับหน้าต่าง (ฟิล์มทาไฟดำไปด้วย) จึงแยกเป็นวัสดุ lampLens ด้วย car-glb-split.py ในคลังเดียวกัน
#   สีตัวรถ (วัสดุ carpaint) เปลี่ยนจากแดงเป็นขาวมุกตามที่ผู้สั่งงานสั่ง ด้วย car-glb-paint.py ในคลังเดียวกัน
#   orbit 80% = ใกล้กว่าระยะอัตโนมัติ (รถเล็กเกินกรอบ) · 65% ล้อหลุดกรอบ · มุมข้างตอนหมุนยังพอดีที่ 80%
CAR_3D = {
    'src': '/assets/3d/car.glb',
    'poster': '/assets/3d/car-{n}.jpg',
    'orbit': '-35deg 75deg 80%',
    'glass': [0.35, 0.75, 0.9, 0.97],
    'alt': 'รถจำลอง 3 มิติ ลากเพื่อหมุนดูรอบคัน',
    'credit': ('โมเดล 3D "<a href="https://sketchfab.com/3d-models/tesla-m3-model-3a602469d7874d1397efa67182198705">Tesla M3 model</a>" '
               'โดย <a href="https://sketchfab.com/wintrez">wintrez</a> · '
               '<a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> · ดัดแปลง: <span class="nb">สีขาว</span> · แยกเลนส์ไฟ · '
               'ไม่เกี่ยวข้องกับผู้ผลิตรถ'),   # "ภาพจำลอง ไม่ใช่ค่า VLT" มีใน .try-foot ใต้ตัวเลื่อนแล้ว
}

# /films.html การ์ดซีรีส์ (v8.0 ตามไฟล์ต้นแบบ C:/Claude/films.html) — ภาพประกอบบรรยากาศ ไม่ใช่สีฟิล์มจริง · (ภาพ, object-position)
# sedan.jpg มาจากไฟล์ต้นแบบนั้น (ผู้สั่งงานอนุมัติ 10 ต.ค. 2569) · ได้ภาพจริงรายซีรีส์เมื่อไรเปลี่ยนที่นี่ที่เดียว
#   (v9.9 เคยย้ายเป็น assets/Page/1.jpg ชั่วคราว — ผู้สั่งงานเปลี่ยนรูป 1 ของ /films.html เป็นภาพครอบครัว จึงคืน sedan.jpg ให้หน้ารุ่นใช้ภาพเดิม)
SERIES_PHOTO = {
    'titanium': ('/assets/sedan.jpg', '72% center'),
    'ceramic': ('/assets/car.jpg', '80% center'),
    'ceramic-plus': ('/assets/hero.jpg', '88% center'),   # v9.1 ฝั่งหน้าต่างของภาพเดียวกับ uv-guard (ใบ 06 ใช้ฝั่งคน) — คนละแถวบนการ์ด 3+3
    'crystalize': ('/assets/sedan.jpg', '100% center'),
    'extra-clear': ('/assets/glass.jpg', '70% center'),
    'uv-guard': ('/assets/hero.jpg', '30% center'),     # ต้นแบบใช้ glass.png ซ้ำกับใบ 04 — เปลี่ยนให้ 5 ใบไม่ซ้ำกัน
    # v11.0 ซีรีส์ PRIME — ภาพใหญ่หัวหน้ารุ่น + การ์ดทางเลือก · การ์ด /films.html ใช้ SERIES_CARD ข้างล่าง (ครบทุกรุ่นตั้งแต่ v11.11)
    'ceramic-black': ('/assets/car.jpg', '20% center'),
    'shield': ('/assets/glass.jpg', '15% center'),
    'supreme': ('/assets/sedan.jpg', '40% center'),   # v11.3
}
# v9.2 ภาพการ์ดที่ /films.html — ภาพรถรายซีรีส์ที่ผู้สั่งงานส่งมา (โฟลเดอร์ PICWeb · ย่อเป็น 880px · ต้นฉบับอยู่ในคลัง) · ภาพจัตุรัสบนการ์ดแนวนอน → เลื่อนกรอบลงให้เห็นตัวรถ
#   ภาพใหญ่หัวหน้ารุ่นกับการ์ดทางเลือกในหน้ารุ่นยังใช้ SERIES_PHOTO · ซีรีส์ที่ไม่อยู่ในนี้ใช้ SERIES_PHOTO แทน
SERIES_CARD = {sid: (f'/assets/series/card-{sid}.jpg', 'center 75%')
               for sid in ('titanium', 'ceramic', 'ceramic-plus', 'crystalize', 'extra-clear', 'uv-guard', 'ceramic-black', 'shield', 'supreme')}   # v11.6 เพิ่ม PRIME 2 รุ่น · v11.11 SUPREME (ครบ 9)

# ความต้องการ → ซีรีส์ ยังเป็นร่างที่คำนวณจากตัวเลข (ดู need_rank ข้างล่าง)
# บริษัทยืนยันแล้วเปลี่ยนเป็น True — ข้อความ "ยังรอบริษัทยืนยัน" บนหน้าเว็บจะหายไป
NEED_MAPPING_CONFIRMED = False
# v11.1 รุ่นอันดับ 1 ของแต่ละความต้องการ — ล็อกตามข้อความภาพใหญ่ ("feature") ที่ผู้สั่งงานเขียนให้ 4 รุ่นนี้ (v11.0)
#   ตัวเลขจาก Spec.png ทำให้ "เป็นส่วนตัว" คำนวณได้ EXTRA CLEAR (ไม่มีข้อความภาพใหญ่) → ผู้สั่งงานเลือกล็อกรุ่นเดิม 7 ธ.ค. 2569
#   รองลงมา 2 รุ่นยังคำนวณจากตัวเลข · ลบความต้องการออกจากที่นี่ = กลับไปคำนวณทั้งหมด
NEED_PINNED = {'heat': 'titanium', 'clarity': 'crystalize', 'privacy': 'ceramic', 'balance': 'uv-guard'}
NEEDS = [('heat', 'กันร้อน'), ('clarity', 'มองชัด'), ('privacy', 'เป็นส่วนตัว'), ('balance', 'สมดุล')]
# v11.13 หน้าแรกส่วน 05 "FIND YOUR FILM" — รุ่นที่ขึ้นในหน้าต่างของการ์ดแต่ละใบ ตามลำดับที่ผู้สั่งงานสั่ง (17 ธ.ค. 2569)
#   คีย์ = data-films ของปุ่มใน index.html · ค่า = id รุ่นใน films.json (พิมพ์ผิด build ล้ม) · คนละชุดกับ NEED_PINNED / need_rank ที่ใช้ใน /films.html
HOME_FILMS = {
    'city': ['uv-guard', 'ceramic', 'ceramic-plus', 'extra-clear', 'titanium', 'crystalize', 'shield', 'supreme'],
    'road': ['uv-guard', 'ceramic-plus', 'extra-clear', 'titanium', 'crystalize', 'shield', 'supreme'],
    'family': ['uv-guard', 'ceramic-plus', 'extra-clear', 'titanium', 'crystalize', 'shield', 'supreme'],
    'privacy': ['ceramic-black', 'uv-guard', 'ceramic', 'ceramic-plus', 'extra-clear', 'shield', 'supreme'],
    'balanced': ['ceramic-plus', 'extra-clear', 'titanium', 'supreme'],
}
# v9.9 ภาพใหญ่ที่ /films.html (#film-hero) เปลี่ยนตามปุ่มความต้องการ — ภาพที่ผู้สั่งงานส่งมา assets/Page/ รูป 1–4 ตามลำดับปุ่ม (ต้นฉบับ PNG อยู่ในคลัง)
#   (ภาพ, alt, ตำแหน่งแนวนอนบนมือถือ ≤760 — จอแคบเห็นแค่ราวหนึ่งในสามของภาพ) · ภาพประกอบบรรยากาศ ไม่ใช่ผลงานติดตั้งจริง
#   ไม่ได้เลือกความต้องการ = ภาพที่เขียนไว้ใน films.html (รูป 1) · app.js ส่วนที่ 4 สลับ
NEED_PHOTO = {
    'heat': ('/assets/Page/1.jpg', 'ครอบครัวนั่งในรถยามแดดเย็น คนขับใส่แว่นกันแดด ลูกหลับสบายอยู่เบาะหลัง', '62%'),   # รูปใหม่ (ผู้สั่งงานเปลี่ยน 22 ต.ค.)
    'clarity': ('/assets/Page/2.jpg', 'มุมมองคนขับผ่านกระจกหน้ารถ เห็นถนนและตึกในเมืองชัดเจนตอนแดดเย็น', '50%'),
    'privacy': ('/assets/Page/3.jpg', 'กระจกข้างรถสีเข้มสะท้อนตึกยามเย็น เห็นผู้โดยสารด้านในเพียงรางๆ', '68%'),   # รูปใหม่ (ผู้สั่งงานเปลี่ยน 22 ต.ค.) มีหน้าคนหลังกระจกที่ ~60–77% ของความกว้าง
    'balance': ('/assets/Page/4.jpg', 'รถ SUV สีดำจอดริมแม่น้ำเจ้าพระยา ฉากหลังวัดอรุณฯ ยามพระอาทิตย์ตก', '70%'),
}

# โลโก้ — logo-finnix-web.png คือโลโก้บริษัท (817x96 พื้นใส) · โลโก้ซีรีส์ครอบจาก finnix-*.png (ต้นฉบับอยู่ในคลัง) ให้ชิดตัวอักษร
#   ซีรีส์ที่ยังไม่มีไฟล์โลโก้ขึ้นชื่อเป็นตัวหนังสือแทน — วางไฟล์ตามชื่อนี้แล้ว build ใหม่ โลโก้ขึ้นเอง (v11.11 มีครบ 9 รุ่นแล้ว)
LOGO_SERIES = '/assets/series/logo-{id}.png'
# v9.4 ฉบับพื้นมืด (ดำ → ขาว · สีแบรนด์คงเดิม) สำหรับกระจกดำบนการ์ด /films.html — สร้างจากไฟล์ข้างบนด้วย python tools/logo_white.py
#   เปลี่ยนโลโก้ซีรีส์แล้วต้องรันสคริปต์นั้นใหม่ก่อน build · ไม่มีไฟล์ = ชื่อตัวหนังสือสีขาว
LOGO_SERIES_WHITE = '/assets/series/logo-{id}-white.png'
TECH_TH = {'ceramic': 'เซรามิค',   # v10.7 เดิม 'เซรามิก ไม่มีชั้นโลหะ' — ช่องถัดไป (ชั้นโลหะ) บอกอยู่แล้ว · สะกดตามชื่อซีรีส์
            'metalize-sputtering': 'เคลือบโลหะหลายชั้น (sputtering)'}
SPEC_FIELDS = [
    ('heatReject', 'ลดความร้อนจากแสงแดด<span class="nb">โดยรวม</span>'),
    ('vlt', 'แสงส่องผ่าน'),
    ('darkness', 'ความเข้ม'),
    ('reflect', 'สะท้อนแสง'),
    ('uv', 'ป้องกันรังสี UV'),
    ('ir', 'ป้องกันรังสี IR'),
]


# ============================================================================
#  ตัวช่วย
# ============================================================================
e = html.escape
changed = []


def load(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def write(path, text):
    """เขียนเฉพาะไฟล์ที่เนื้อหาเปลี่ยน · โหมด --check แค่จดว่าไฟล์ไหนจะเปลี่ยน"""
    full = ROOT / path
    old = full.read_text(encoding='utf-8') if full.exists() else None
    if old == text:
        return
    changed.append(path)
    if not CHECK:
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_text(text, encoding='utf-8', newline='\n')


def pending(var_name):
    """ช่องที่ยังรอข้อมูล — v8.8 ผู้เข้าชมเห็น "รอข้อมูล" · ชื่อตัวแปรอยู่ใน data-var (ค้นด้วย grep -rn data-var)"""
    return f'<span class="var" data-var="{var_name}">รอข้อมูล</span>'


def var(text):
    """แทน {{VAR}} ในข้อความด้วย pending() ให้เห็นชัดบนหน้าว่ายังรอข้อมูล"""
    return re.sub(r'\{\{([A-Z_0-9]+)\}\}', lambda m: pending(m.group(1)), text)


def value_or_var(value, var_name):
    return e(value) if value else pending(var_name)


def rng(values, unit='%'):
    """ช่วงค่า เช่น 81–96% (ข้ามค่า None) · ไม่มีค่าเลยคืน None (v9.1 ซีรีส์ที่ยังไม่มีโบรชัวร์)"""
    values = [v for v in values if v is not None]
    if not values:
        return None
    lo, hi = min(values), max(values)
    return f'{lo:g}{unit}' if lo == hi else f'{lo:g}–{hi:g}{unit}'


def png_size(url):
    data = (ROOT / url.lstrip('/')).read_bytes()[16:24]
    return struct.unpack('>II', data)


def series_logo(series_id, name, lazy=True, white=False):
    """<img> โลโก้ซีรีส์ พร้อม width/height จริง (กัน layout กระโดดตอนโหลด) · ยังไม่มีไฟล์ = ชื่อตัวหนังสือ (v9.1)
    white=True ฉบับพื้นมืด (v9.4 กระจกดำบนการ์ด /films.html)"""
    url = (LOGO_SERIES_WHITE if white else LOGO_SERIES).format(id=series_id)
    if not (ROOT / url.lstrip('/')).exists():
        return f'<span class="sp-logo-text"><small>FINNIX FILM</small>{e(name)}</span>'
    w, h = png_size(url)
    lazy_attr = ' loading="lazy"' if lazy else ''
    return f'<img src="{url}" alt="{e(name)}" width="{w}" height="{h}"{lazy_attr}>'


def company_logo(alt='FINNIX FILM หน้าแรก'):
    return f'<img src="/assets/logo-finnix-web.png" alt="{alt}" width="817" height="96">'


def indent(block, prefix):
    return '\n'.join(prefix + line if line else line for line in block.split('\n'))


# ============================================================================
#  ข้อมูล
# ============================================================================
films = load('data/films.json')
dealers = load('data/dealers.json')
gallery = load('data/gallery.json')
meta = films['meta']
SERIES = films['series']
# v10.9 ซีรีส์ = กลุ่มของรุ่น (films.json "groups") — ในโค้ด "series" ยังหมายถึงรุ่น (ชื่อเดิม) · บนหน้าเว็บเรียกว่า "รุ่น"
#   เรียงรุ่นตามลำดับในกลุ่ม → การ์ด /films.html · เลขหน้ารุ่น · ปุ่มกรองผลงาน · content.js ใช้ลำดับเดียวกัน
GROUPS = films['groups']
_listed = [m for g in GROUPS for m in g['models']]
if sorted(_listed) != sorted(s['id'] for s in SERIES):
    raise ValueError(f'films.json: groups ต้องมีทุกรุ่นใน series กลุ่มละครั้ง — groups {_listed} · series {[s["id"] for s in SERIES]}')
SERIES = sorted(SERIES, key=lambda s: _listed.index(s['id']))
GROUP_OF = {m: g for g in GROUPS for m in g['models']}


def tech_label(s):
    return TECH_TH.get(s['tech'], s['tech'])


def maximum(values):
    """ค่ามากสุด ข้าม None · ไม่มีค่าเลยคืน None"""
    values = [x for x in values if x is not None]
    return max(values) if values else None


def start_price(price):
    """ราคาเริ่มต้นที่ใช้แสดงนอกหน้ารุ่น = รถเก๋งที่ถูกที่สุด (v11.12 ผู้สั่งงานสั่ง — ราคากระบะเห็นเฉพาะในหน้ารุ่น) · ไม่มีราคาเก๋ง = ถูกที่สุดของทุกประเภท"""
    sedan = [p['full'] for k, p in price.items() if k.startswith('sedan')]
    return min(sedan or [p['full'] for p in price.values()])


def series_summary(s):
    """สรุปซีรีส์สำหรับ content.js และการ์ด · v9.1 ซีรีส์ที่ยังไม่มีตัวเลข (CERAMIC PLUS) ได้ None ในช่องตัวเลข"""
    v = s['variants']
    return {
        'id': s['id'],
        'group': GROUP_OF[s['id']]['name'],   # v10.9 ชื่อซีรีส์ (กลุ่ม) — app.js ใช้ในป้าย "FEATURED · CERAMIC SERIES"
        'code': s['codePrefix'],
        'name': s['name']['en'],
        'th': s['name']['th'],
        'badge': s.get('badge') or f"{s['name']['en']} SERIES",   # v11.3 ป้าย "RECOMMENDED · …" บนภาพใหญ่ /films.html — TITANIUM ใช้ "badge" ใน films.json เพราะซีรีส์ชื่อ METALIZE แล้ว
        'tag': s['tagline'],
        'feature': s.get('feature'),   # v11.0 ข้อความบนภาพใหญ่ /films.html ตอนรุ่นนี้ถูกแนะนำ ({title: [บรรทัด], text}) · ไม่มี = None
        'tech': tech_label(s),
        'metalFree': s['metalFree'],
        'heat': rng([x['heatReject'] for x in v]),
        'heatMax': maximum(x['heatReject'] for x in v),
        'vlt': rng([x['vlt'] for x in v]),
        'vltMax': maximum(x['vlt'] for x in v),
        'uv': rng([x['uv'] for x in v]),
        'variants': [{'code': x['code'], 'darkness': x['darkness'], 'heat': x['heatReject'], 'vlt': x['vlt']} for x in v],
        'price': s.get('price'),
        'priceOnCard': bool(s.get('priceOnCard')),   # v11.3 การ์ด /films.html ขึ้นราคาเต็มคันเฉพาะรุ่นที่ผู้สั่งงานยืนยันราคา
        'logo': LOGO_SERIES.format(id=s['id']).lstrip('/'),   # v8.6 ไม่มี / นำหน้า — JS ต้องต่อ ROOT (app.js) ข้างหน้าเอง
    }


summary = [series_summary(s) for s in SERIES]
by_id = {s['id']: s for s in summary}


# ความต้องการ → ซีรีส์ (ร่าง · คำนวณจากตัวเลขใน films.json · รอ {{NEED_TO_FILM_MAPPING}})
#   heat    = ซีรีส์ที่ลดความร้อนสูงสุด
#   clarity = ซีรีส์ที่แสงส่องผ่านสูงสุด
#   privacy = ซีรีส์ที่รหัสเข้มสุด (VLT ต่ำสุด) ยังลดความร้อนได้มากที่สุด
#   balance = ซีรีส์เซรามิกไม่มีโลหะที่ราคาเริ่มต้น (รถเก๋ง · start_price) ต่ำสุด
#   v9.1 ซีรีส์ที่ยังไม่มีตัวเลข (CERAMIC PLUS) ไม่ถูกแนะนำ — จัดอันดับไม่ได้
rated = [s for s in summary if s['heatMax'] is not None and s['vltMax'] is not None]


def ranked(key):
    return [s['id'] for s in sorted(rated, key=key, reverse=True)]


def privacy_key(s):
    darkest = min(s['variants'], key=lambda x: x['vlt'])
    return (-darkest['vlt'], darkest['heat'])


priced_ceramic = [s for s in rated if s['price'] and s['metalFree']]
need_rank = {
    'heat': ranked(lambda s: s['heatMax']),
    'clarity': ranked(lambda s: s['vltMax']),
    'privacy': ranked(privacy_key),
    'balance': [s['id'] for s in sorted(priced_ceramic, key=lambda s: start_price(s['price']))]
               + [s['id'] for s in rated if s not in priced_ceramic],
}
for need, pin in NEED_PINNED.items():   # v11.1 รุ่นที่ล็อกขึ้นก่อน ที่เหลือตามลำดับที่คำนวณ
    if pin not in need_rank[need]:
        raise ValueError(f'NEED_PINNED[{need!r}] = {pin!r} ไม่มีตัวเลข/ไม่อยู่ในรายการแนะนำ')
    need_rank[need] = [pin] + [x for x in need_rank[need] if x != pin]
need_to_film = {need: ids[0] for need, ids in need_rank.items()}
need_alternatives = {need: ids[1:3] for need, ids in need_rank.items()}


# ============================================================================
#  1. content.js
# ============================================================================
content = {
    'series': summary,   # v10.0 เลิกส่ง carTypes — ใช้แค่เครื่องคำนวณราคาที่ /films.html#price ซึ่งเอาออกแล้ว (หน้ารุ่นสร้างตัวเลือกใน HTML เอง)
    'dealers': [
        # v11.15 เฉพาะร้านจริง · สำนักงานใหญ่ (hq) ใช้ที่อยู่ เบอร์ เวลา ลิงก์แผนที่จาก SITE ที่เดียว
        {k: ({**d, 'address': SITE['address'], 'phone': SITE['hotline'], 'hours': SITE['office_hours'],
              'mapUrl': SITE['map_url']} if d.get('hq') else d).get(k)
         for k in ('id', 'name', 'address', 'province', 'phone', 'lat', 'lng', 'hours', 'mapUrl', 'partner')}   # v11.20 partner = ร้านพันธมิตร
        for d in dealers['dealers']
    ],
}
for card, ids in HOME_FILMS.items():
    unknown = [x for x in ids if x not in by_id]
    if unknown:
        raise ValueError(f'HOME_FILMS[{card!r}] มีรุ่นที่ไม่มีใน films.json: {unknown}')
journey = {
    'homeFilms': HOME_FILMS,
    'heroFilm': HERO_FILM,
    'needToFilm': need_to_film,
    'needAlternatives': need_alternatives,
    'needMappingConfirmed': NEED_MAPPING_CONFIRMED,
    'needPhoto': {need: {'src': src.lstrip('/'), 'alt': alt, 'x': x} for need, (src, alt, x) in NEED_PHOTO.items()},
}
write('content.js',
      '/* สร้างโดย tools/build.py จาก data/*.json — ห้ามแก้ไฟล์นี้ตรง ๆ แก้ที่ data/ หรือ build.py แล้วรัน python tools/build.py */\n'
      'window.FINNIX = ' + json.dumps(content, ensure_ascii=False, indent=1) + ';\n'
      'window.FINNIX_JOURNEY = ' + json.dumps(journey, ensure_ascii=False, indent=1) + ';\n')


# ============================================================================
#  2. หน้ารุ่น films/<id>.html — สร้างทั้งไฟล์
# ============================================================================
def spec_table(variants, var_prefix):
    """ตารางสเปก — ปุ่มเลือกรหัสไฮไลต์คอลัมน์ได้ (app.js ส่วนที่ 11) · แถวลดความร้อนตัวใหญ่ (v8.2 ตามต้นแบบ ceramic.html)"""
    if not variants:   # v11.0 รุ่นที่ยังไม่รู้รหัสความเข้ม — ไม่มีตาราง บรรทัดที่มาใต้ตารางบอกว่ารอข้อมูลอยู่แล้ว
        return '<!-- ตารางสเปก: ยังไม่มีรหัสความเข้มของรุ่นนี้ -->'
    head = ''.join(f'<th scope="col">{e(v["code"])}</th>' for v in variants)
    rows = []
    for key, label in SPEC_FIELDS:
        values = [v[key] for v in variants]
        if all(x is None for x in values):
            continue
        cls = ' class="heat"' if key == 'heatReject' else ''
        cells = ''.join(f'<td>{"—" if x is None else f"{x:g}%"}</td>' for x in values)
        rows.append(f'      <tr{cls}><th scope="row">{label}</th>{cells}</tr>')
    if not rows:   # v9.1 ซีรีส์ที่ยังไม่มีโบรชัวร์ — แถวเดียวบอกว่ารอข้อมูล (ไม่ปล่อยตารางมีแต่หัว)
        rows.append(f'      <tr><th scope="row">ค่าสเปก</th><td colspan="{len(variants)}">{pending(var_prefix + "_SPEC")}</td></tr>')
    return ('<div class="table-wrap" tabindex="0" role="region" aria-label="ตารางสเปก — เลื่อนแนวนอนได้บนมือถือ">\n'
            '  <table class="spec-table sp-table" id="spec-table">\n'
            f'    <thead><tr><th scope="col">ค่า</th>{head}</tr></thead>\n'
            '    <tbody>\n' + '\n'.join(rows) + '\n    </tbody>\n'
            '  </table>\n'
            '</div>')


def shade_picker(variants, var_prefix):
    """ปุ่มเลือกรหัส (v8.2 แทนบันไดความเข้ม v7.8) · กดแล้วไฮไลต์คอลัมน์ในตาราง
    v9.1 ภาพมองผ่านกระจก — ภาพเมืองจากในรถ (glass.jpg) ทับสีฟิล์มของรหัสนั้น (tint ใน films.json วัดจากภาพถ่ายแผ่นตัวอย่าง)
    เฉพาะช่องกระจก (หน้ากาก assets/glass-window.svg) ขอบประตูกับเสาไม่ทับ ไว้เทียบกับของจริง · CSS .sp-shade-scene ใน merge.css หมวด 7"""
    if not variants:   # v11.0 รุ่นที่ยังไม่รู้รหัสความเข้ม (PRIME)
        return '<!-- ปุ่มเลือกรหัส: ยังไม่มีรหัสความเข้มของรุ่นนี้ -->'
    if any(not v.get('tint') for v in variants):
        return '<!-- ปุ่มเลือกรหัส: บางรหัสยังไม่มีสีฟิล์ม (tint) จึงไม่แสดง -->'

    def light(v):
        return f'{v["vlt"]:g}%' if v['vlt'] is not None else pending(var_prefix + '_SPEC')

    def label(v):
        return f'เลือกรหัส {e(v["code"])}' + ('' if v['vlt'] is None else f' แสงผ่าน {v["vlt"]:g}%')
    buttons = '\n'.join(
        f'  <button type="button" class="sp-shade" data-col="{i}" aria-pressed="false" aria-label="{label(v)}">'
        f'<span class="sp-shade-scene" style="--tint:{v["tint"]}"><img src="/assets/glass.jpg" alt="" loading="lazy">'
        f'<span class="sp-shade-mark" aria-hidden="true">✓</span></span>'
        f'<b>{e(v["code"])}</b><small>แสงผ่าน {light(v)}</small></button>'
        for i, v in enumerate(variants, 1))
    return f'<div class="sp-shades" role="group" aria-label="เลือกรหัสเพื่อไฮไลต์ในตาราง">\n{buttons}\n</div>'


def price_section(s):
    """หน้ารุ่น — ราคา (v8.2 ตามต้นแบบ ceramic.html): กล่องคำนวณพื้นมืดซ้าย + ตารางราคาเต็มขวา
    กล่องคำนวณต้องใช้ JS → ใส่ hidden แล้ว app.js ส่วนที่ 11 เปิด (ไม่มี JS เห็นแค่ตาราง)"""
    year = meta['priceYear']
    if not s.get('price'):
        missing = pending(series_var(s) + "_PRICE")   # v10.7 หัวส่วนเขียน "ราคา" อยู่แล้ว
        return ('<section class="sp-price" id="price">\n'
                '  <div class="sp-inner">\n'
                '    <div class="eyebrow"><span></span> PRICE</div>\n'
                '    <h2>ราคา</h2>\n'
                f'    <p class="note">{missing} สอบถามได้ที่ร้านติดตั้ง</p>\n'
                '    <a class="pill" href="/dealers.html">หาร้านใกล้คุณ</a>\n'
                '  </div>\n'
                '</section>')
    name = e(s['name']['en'])
    # v11.3 ราคาที่มีแต่เต็มคัน (v11.7 ทุกรุ่น) — ไม่มีช่องบานหน้า ไม่มีปุ่มเลือกตำแหน่ง และไม่อ้างโบรชัวร์
    has_front = all('front' in p for p in s['price'].values())
    full = 'รอบคัน' if has_front else 'เต็มคัน'
    td = lambda p: (f'<td>{p["front"]:,}</td>' if has_front else '') + f'<td>{p["full"]:,}</td>'
    rows = '\n'.join(
        f'          <tr data-car="{k}"><th scope="row">{e(meta["carTypes"][k])}</th>{td(p)}</tr>'
        for k, p in s['price'].items())
    default_car = next((k for k in s['price'] if k.startswith('sedan')), next(iter(s['price'])))   # v11.7 รุ่นที่แยกขนาดเริ่มที่เก๋งเล็ก (sedanS)
    options = ''.join(
        f'<option value="{k}"{" selected" if k == default_car else ""}>{e(meta["carTypes"][k])}</option>' for k in s['price'])
    amount = f'{s["price"][default_car]["full"]:,}'
    eyebrow = f'PRICE {year}' if has_front else 'PRICE'
    title = 'ราคาตามเอกสารผลิตภัณฑ์' if has_front else 'ราคาเต็มคัน'
    note = f'ราคาจากโบรชัวร์ปี {year} · ราคาจริงยืนยันที่ร้าน' if has_front else 'ราคาเต็มคันตามประเภทรถ · ราคาจริงยืนยันที่ร้าน'
    positions = ('        <fieldset>\n'
                 '          <legend>ตำแหน่งกระจก</legend>\n'
                 '          <div class="sp-positions">'
                 '<label><input type="radio" name="sp-position" value="front">บานหน้า</label>'
                 '<label><input type="radio" name="sp-position" value="full" checked>รอบคัน</label></div>\n'
                 '        </fieldset>\n') if has_front else ''
    head = ('<th scope="col">บานหน้า (บาท)</th>' if has_front else '') + f'<th scope="col">{full} (บาท)</th>'
    return (f'<section class="sp-price" id="price">\n'
            f'  <div class="sp-inner">\n'
            f'    <div class="sp-price-head">\n'
            f'      <div>\n'
            f'        <div class="eyebrow"><span></span> {eyebrow}</div>\n'
            f'        <h2>{title}</h2>\n'
            f'      </div>\n'
            f'      <p>{note}</p>\n'
            f'    </div>\n'
            f'    <div class="sp-price-layout">\n'
            f'      <div class="sp-estimate" data-name="{name}" data-full="{full}" hidden>\n'
            f'        <div class="eyebrow">{name}</div>\n'
            f'        <label for="sp-car">ประเภทรถ</label>\n'
            f'        <select id="sp-car">{options}</select>\n'
            + positions +
            f'        <div class="sp-result" aria-live="polite">\n'
            f'          <small>ราคา</small>\n'
            f'          <p class="sp-amount"><strong id="sp-amount">{amount}</strong> <span>บาท</span></p>\n'
            f'          <p class="sp-caption" id="sp-caption">{e(meta["carTypes"][default_car])} · {full} · {name}</p>\n'
            f'          <a class="pill" href="/dealers.html">หาร้านใกล้คุณ</a>\n'
            f'        </div>\n'
            f'      </div>\n'
            f'      <div class="table-wrap" tabindex="0" role="region" aria-label="ตารางราคา — เลื่อนแนวนอนได้บนมือถือ">\n'
            f'        <table class="spec-table sp-price-table" id="sp-price-table">\n'
            f'          <thead><tr><th scope="col">ประเภทรถ</th>{head}</tr></thead>\n'
            f'          <tbody>\n{rows}\n          </tbody>\n'
            f'        </table>\n'
            f'      </div>\n'
            f'    </div>\n'
            f'  </div>\n'
            f'</section>')


def series_var(s):
    """คำนำหน้าชื่อตัวแปรรอข้อมูลของซีรีส์ เช่น ceramic-plus → CERAMIC_PLUS (CERAMIC_PLUS_SPEC · _PRICE · _WARRANTY · _BROCHURE)"""
    return s['id'].upper().replace('-', '_')


def code_number(v):
    """เลขในรหัส (CM35 → 35) — ใช้เรียงรหัสแทนแสงส่องผ่านเมื่อยังไม่มีค่า (v9.1)"""
    return int(re.sub(r'\D', '', v['code']) or 0)


def series_page(s, number):
    """หน้ารุ่น (v8.2 ดีไซน์ตามไฟล์ต้นแบบ C:/Claude/ceramic.html · เนื้อหาเดิมทั้งหมดจาก films.json)
    ภาพใหญ่พื้นมืด → ภาพรวม (โลโก้ ค่าหลัก 6 ช่อง · v11.13 ไม่มีปกโบรชัวร์แล้ว) → ความเข้มและสเปก → ราคา → รถที่ติดซีรีส์นี้ (v10.6 · ไม่มีผลงานไม่ขึ้น) → ทางเลือกอื่น
    v9.1 ซีรีส์ที่ยังไม่มีโบรชัวร์ (CERAMIC PLUS) — ช่องที่ไม่มีค่าขึ้น "รอข้อมูล" · ไม่มี tagline ก็ไม่มีหัวรอง"""
    sm = by_id[s['id']]
    vp = series_var(s)
    # เข้มสุดก่อน — เรียงตามแสงส่องผ่าน · ยังไม่มีค่าใช้เลขในรหัสแทน (ตัวเลขน้อย = เข้ม)
    variants = sorted(s['variants'], key=lambda x: code_number(x) if x['vlt'] is None else x['vlt'])
    metal_head, metal_note = {
        True: ('ไม่มีชั้นโลหะ', 'ไม่รบกวนสัญญาณ 5G · GPS · บัตรทางด่วน'),
        False: ('มีชั้นโลหะ', 'แจ้งช่างก่อนถ้าเรื่องสัญญาณสำคัญกับคุณ'),
        None: ('ยังไม่ระบุ', 'เอกสารยังไม่ระบุว่ามีชั้นโลหะหรือไม่'),
    }[s['metalFree']]
    claim = f'\n      <p class="sp-hero-claim">{e(s["claim"])}</p>' if s.get('claim') else ''
    tagline = f'\n      <h2>{e(s["tagline"])}</h2>' if s.get('tagline') else ''
    # ทางเลือกอื่น 2 ใบ — ลดความร้อนใกล้เคียงที่สุด · ซีรีส์ที่ยังไม่มีตัวเลขไม่ถูกเสนอ และถ้าหน้านี้เองไม่มีตัวเลข ใช้ซีรีส์ที่อยู่ติดกันในรายการแทน
    order = [x['id'] for x in summary]
    if sm['heatMax'] is None:
        distance = lambda x: abs(order.index(x['id']) - order.index(s['id']))
    else:
        distance = lambda x: abs(x['heatMax'] - sm['heatMax'])
    others = sorted((x for x in rated if x['id'] != s['id']), key=distance)[:2]
    # ภาพการ์ดทางเลือก — ใช้ SERIES_PHOTO ของซีรีส์นั้น แต่ถ้าซ้ำกับภาพที่ใช้ในหน้านี้แล้ว (ภาพใหญ่ / การ์ดก่อนหน้า) เลือกภาพอื่นแทน
    used = {SERIES_PHOTO[s['id']][0]}
    alt_photos = []
    for a in others:
        photo_src, photo_pos = SERIES_PHOTO[a['id']]
        if photo_src in used:
            photo_src = next(p for p in ('/assets/glass.jpg', '/assets/hero.jpg', '/assets/car.jpg', '/assets/sedan.jpg') if p not in used)
            photo_pos = 'center'
        used.add(photo_src)
        alt_photos.append((photo_src, photo_pos))
    alternatives = '\n'.join(
        f'      <a class="sp-alt" href="/films/{a["id"]}.html">\n'
        f'        <span class="sp-alt-photo"><img src="{src}" style="object-position:{pos}" alt="" loading="lazy"></span>\n'
        f'        <span class="sp-alt-copy"><span><strong>{e(a["name"])}</strong><small>ลดความร้อน {a["heat"]} · แสงส่องผ่าน {a["vlt"]}</small></span><i aria-hidden="true">↗</i></span>\n'
        f'      </a>' for a, (src, pos) in zip(others, alt_photos))
    name_en, name_th = s['name']['en'], s['name']['th'] or s['name']['en']
    hero_th = e(s['name']['th']) if s['name']['th'] else f'ชื่อไทย{pending(vp + "_NAME_TH")}'   # v11.3 SUPREME ยังไม่มีชื่อไทย
    # v11.0 รุ่นที่ยังไม่รู้รหัสความเข้ม (PRIME · variants ว่าง · codePrefix null) — ป้ายไม่มีจำนวนรหัส · แถวรหัสขึ้น "รอข้อมูล"
    #   (ห้ามใส่ pending() ในป้ายหัวข้อ — span ใน .eyebrow ถูกวาดเป็นเส้นขีด)
    codes = ' · '.join(e(v['code']) for v in variants) or pending(vp + '_CODES')
    code_label = f'{e(s["codePrefix"])} · {len(variants)} รหัสความเข้ม' if variants else 'รหัสความเข้ม'
    code_class = 'eyebrow' if variants else 'eyebrow th'   # ป้ายภาษาไทยล้วนต้องมี .th
    spec_title = f'ค่าสเปกทั้ง {len(variants)} รหัส' if variants else 'ค่าสเปก'
    photo, pos = SERIES_PHOTO[s['id']]
    description = f'{name_th} — {s["tagline"]}' if s.get('tagline') else f'{name_th} — ฟิล์มกรองแสงรถยนต์ FINNIX FILM'
    # v11.1 ตัวเลขทุกรุ่นมาจากตารางสเปกรวม (Spec.png) ไม่ใช่โบรชัวร์แล้ว · รุ่นที่ยังไม่มีตัวเลข = "รอข้อมูล"
    if any(v['heatReject'] is not None for v in variants):
        source = 'ค่าสเปกจากตารางสเปกของบริษัท'
    else:
        source = f'ยังไม่มีโบรชัวร์ของรุ่นนี้ ค่าสเปก{pending(vp + "_SPEC")}'
    warranty = s.get('warrantyYears', meta['warrantyYears'])
    warranty = f'{warranty} <small>ปี</small>' if warranty else pending(vp + '_WARRANTY')
    fact = lambda value: value if value else pending(vp + '_SPEC')
    works = series_works(s)
    works = f'\n  <!-- v10.6 ผลงานที่ติดซีรีส์นี้ — data/gallery.json (series_works · ไม่มีผลงาน = ไม่มีส่วนนี้) -->\n{indent(works, "  ")}\n' if works else ''

    return f'''<!-- JOB: CONSIDER | USER FEELS: รุ่นนี้เหมาะกับเราไหม | NEXT: /dealers.html
     สร้างโดย tools/build.py จาก data/films.json — ห้ามแก้ไฟล์นี้ตรง ๆ แก้ที่ series_page() ใน build.py
     v8.2 ดีไซน์ตามไฟล์ต้นแบบ C:/Claude/ceramic.html (เนื้อหาเดิม) · CSS หมวด 7 ของ merge.css · JS ส่วนที่ 11 ของ app.js -->
<!doctype html>
<html lang="th">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>{e(name_en)} | FINNIX FILM</title>
  <meta name="description" content="{e(description)}">
  <!-- @assets --><!-- @end assets -->
</head>
<body class="inner-page series-page">
<a class="skip" href="#main">ข้ามไปเนื้อหา</a>
<!-- @header --><!-- @end header -->

<main id="main">

  <nav class="sp-crumb" aria-label="เส้นทางหน้าเว็บ"><a href="/">หน้าแรก</a><span aria-hidden="true">/</span><a href="/films.html">ฟิล์มทุกซีรีส์</a><span aria-hidden="true">/</span><span aria-current="page">{e(name_en)}</span></nav>

  <!-- ภาพใหญ่พื้นมืด — ภาพประกอบจาก SERIES_PHOTO ใน build.py (ไม่ใช่ผลงานติดตั้งจริง · v10.9 ผู้สั่งงานสั่งเอาป้าย "ภาพประกอบบรรยากาศ" ออก) -->
  <section class="sp-hero" id="film-hero">
    <img class="sp-hero-photo" src="{photo}" style="object-position:{pos}" alt="" fetchpriority="high">
    <div class="sp-hero-copy">
      <div class="eyebrow">{number:02d} <span></span> {e(GROUP_OF[s["id"]]["name"])} SERIES · FINNIX FILM</div>
      <h1>{e(name_en)}</h1>
      <p class="sp-hero-th">{hero_th}</p>
      <span class="red-line" aria-hidden="true"></span>{tagline}{claim}
      <div class="sp-hero-actions">
        <a class="pill sp-white" href="#price">ดูราคา</a>
        <a class="pill light" href="#spec">ดูค่าสเปก</a>
      </div>
    </div>
  </section>

  <!-- ภาพรวม — โลโก้ + รหัสซ้าย · ค่าหลัก 6 ช่องขวา (ช่วงค่าจาก films.json) -->
  <section class="sp-overview" id="overview">
    <div class="sp-overview-brand">
      <div class="{code_class}"><span></span> {code_label}</div>
      <p class="sp-logo">{series_logo(s["id"], name_en)}</p>
      <p class="sp-codes">{codes}</p>
    </div>
    <dl class="sp-facts">
      <div><dt>เทคโนโลยี</dt><dd>{var(e(tech_label(s)))}</dd></div>
      <div><dt>ชั้นโลหะ</dt><dd>{metal_head}<small>{metal_note}</small></dd></div>
      <div><dt>ลดความร้อน</dt><dd class="num">{fact(sm["heat"])}</dd></div>
      <div><dt>แสงส่องผ่าน</dt><dd class="num">{fact(sm["vlt"])}</dd></div>
      <div><dt>กัน UV</dt><dd class="num">{fact(sm["uv"])}</dd></div>
      <div><dt>รับประกัน</dt><dd class="num">{warranty}</dd></div>
    </dl>
  </section>

  <!-- ความเข้มและสเปก — ปุ่มเลือกรหัสไฮไลต์คอลัมน์ในตาราง (app.js ส่วนที่ 11) -->
  <section class="sp-spec" id="spec">
    <div class="sp-spec-intro">
      <div class="eyebrow"><span></span> SPEC</div>
      <h2>{spec_title}</h2>
      <p class="sp-selection" id="sp-selection" aria-live="polite" hidden><strong id="sp-selected-code"></strong><span id="sp-selected-light"></span></p>
    </div>
{indent(shade_picker(variants, vp), "    ")}
    <div class="sp-spec-table">
{indent(spec_table(variants, vp), "      ")}
      <p class="sp-source">{source} · ทุกค่าต้องอ่านคู่กับมาตรฐานที่ใช้วัด ซึ่งยัง{pending("TEST_STANDARD")}</p>
    </div>
  </section>

{indent(price_section(s), "  ")}
{works}
  <section class="sp-alts">
    <div class="sp-alts-head">
      <h2>ทางเลือกอื่นที่อยาก<span class="nb">ให้ลอง</span></h2>
      <a class="sp-text-link" href="/films.html">ดูฟิล์มทุกซีรีส์</a>
    </div>
    <div class="sp-alt-grid">
{alternatives}
    </div>
  </section>

  <!-- @find-family --><!-- @end find-family -->

</main>

<!-- @footer --><!-- @end footer -->
</body>
</html>
'''


# ============================================================================
#  3. บล็อกที่ใช้ซ้ำทุกหน้า
# ============================================================================
def assets_block(url):
    return '\n'.join(HEAD_META + PAGE_ASSETS.get(url, []) + ASSETS)


def header_block(url):
    def current(href):
        here = url == href.split('#')[0]   # ลิงก์ที่มี #ส่วน ไฮไลต์ที่หน้านั้น
        return ' aria-current="page"' if here else ''
    links = '\n'.join(f'    <a href="{href}"{current(href)}>{label}</a>' for href, label in NAV)
    # ปุ่ม "หาร้านใกล้คุณ" ทางขวาถูกซ่อนบนมือถือ → ใส่ซ้ำในเมนูพับ (.nav-extra โชว์เฉพาะ ≤1050)
    links += f'\n    <a class="nav-extra" href="/dealers.html"{current("/dealers.html")}>หาร้านใกล้คุณ</a>'
    return (f'<header>\n'
            f'  <a href="/" class="logo">{company_logo()}</a>\n'
            f'  <nav id="nav" aria-label="เมนูหลัก">\n{links}\n  </nav>\n'
            f'  <a class="pill nav-dealer" href="/dealers.html"{current("/dealers.html")}>หาร้านใกล้คุณ</a>\n'
            f'  <button id="menu" aria-label="เปิดเมนู" aria-controls="nav" aria-expanded="false"><span></span><span></span></button>\n'
            f'</header>')


ICONS = {
    'facebook': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M13.5 21v-7.5H16l.4-3h-2.9V8.6c0-.9.3-1.5 1.5-1.5h1.5V4.4c-.3 0-1.2-.1-2.2-.1-2.2 0-3.7 1.3-3.7 3.8v2.4H8.1v3h2.5V21z"/></svg>',
    'line': ('<svg class="ico-line" viewBox="0 0 24 24" aria-hidden="true">'
             '<path d="M12 2.5C6.2 2.5 1.5 6.3 1.5 11c0 4.2 3.7 7.7 8.8 8.4.3.1.8.2.9.6.1.3.1.8 0 1.1l-.1.9c0 .3-.2 1 .9.6 1.1-.5 6.1-3.6 8.3-6.2 1.5-1.7 2.3-3.4 2.3-5.4 0-4.7-4.7-8.5-10.5-8.5z"/>'
             '<text x="12" y="13.3" text-anchor="middle">LINE</text></svg>'),
    'phone': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.6 10.8a15 15 0 0 0 6.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 1.1.4 2.3.6 3.6.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1A17 17 0 0 1 3 4c0-.6.4-1 1-1h3.5c.6 0 1 .4 1 1 0 1.3.2 2.5.6 3.6.1.3 0 .7-.2 1z"/></svg>',
}


def foot_icon(name, label, href, var_name=None):
    """ไอคอนช่องทางติดต่อ — มีลิงก์เป็น <a> · ยังไม่มีเป็น <span> จาง ๆ กดไม่ได้ (ไม่ใช่ปุ่มที่กดแล้วไม่ทำอะไร)"""
    if href:
        external = ' target="_blank" rel="noopener noreferrer"' if href.startswith('http') else ''
        return f'<a class="foot-icon" href="{e(href)}" aria-label="{label}"{external}>{ICONS[name]}</a>'
    return f'<span class="foot-icon is-pending" role="img" aria-label="{label} — ยังไม่มีลิงก์" title="{label} · รอ {{{{{var_name}}}}}">{ICONS[name]}</span>'


def home_footer_block():
    """ท้ายเว็บ — 4 คอลัมน์ + แถวล่าง (v7.1 หน้าแรก · v8.1 ทุกหน้า) · ไม่มีปุ่มโทรลอย · พื้นดำมาจาก .home-footer ใน merge.css"""
    tel = f'tel:{SITE["hotline"]}'
    icons = ''.join([
        foot_icon('facebook', 'Facebook', SITE['facebook_url'], 'FACEBOOK_URL'),
        foot_icon('line', 'LINE', SITE['line_url'], 'LINE_OA_ID'),
        foot_icon('phone', f'โทร {SITE["hotline_display"]}', tel),
    ])
    cols = ''.join(
        f'  <nav aria-label="{title}">\n    <h2>{title}</h2>\n'
        + ''.join(f'    <a href="{href}">{label}</a>\n' for href, label in links)
        + '  </nav>\n'
        for title, links in HOME_FOOT)
    # LINE ในคอลัมน์ติดต่อ (v7.2 แทนที่ Hotline) — มีลิงก์เป็น <a> · ยังไม่มีเป็น <span> จาง กดไม่ได้
    if SITE['line_url']:
        line_link = (f'<a class="foot-line" href="{e(SITE["line_url"])}" target="_blank" rel="noopener noreferrer">'
                     f'{ICONS["line"]}LINE FINNIX</a>')
    else:
        line_link = (f'<span class="foot-line is-pending" title="LINE · รอ {{{{LINE_OA_ID}}}}">'
                     f'{ICONS["line"]}LINE FINNIX <small>(เร็ว ๆ นี้)</small></span>')
    w, h = png_size(HOME_FOOT_LOGO)
    return (f'<footer class="home-footer">\n'
            f'<div class="home-footer-grid">\n'
            f'  <div class="home-footer-brand">\n'
            f'    <a class="home-footer-logo" href="/"><img src="{HOME_FOOT_LOGO}" alt="FINNIX FILM หน้าแรก" width="{w}" height="{h}" loading="lazy"></a>\n'
            f'    <p>ฟิล์มกรองแสงสำหรับรถยนต์<br>ความสบายที่อยู่กับคุณในทุกการเดินทาง</p>\n'
            f'    <p class="home-footer-company">{SITE["company"]}</p>\n'
            f'    <div class="home-footer-social">{icons}</div>\n'
            f'  </div>\n'
            f'{cols}'
            f'  <div class="home-footer-contact">\n'
            f'    <h2>บริการและการติดต่อ</h2>\n'
            f'    <a href="/dealers.html">ค้นหาร้าน FINNIX</a>\n'
            f'    <a href="/dealers.html#contact">ติดต่อสำนักงานใหญ่</a>\n'
            f'    {line_link}\n'
            f'    <p>ให้ร้านช่วยแนะนำรุ่นและเฉด<br>ที่เหมาะกับรถของคุณ</p>\n'
            f'  </div>\n'
            f'</div>\n'
            f'<div class="home-footer-bottom">\n'
            f'  <span>© {SITE["copyright_year"]} {SITE["company"]}</span>\n'
            f'  <span>BEAUTIFULLY REAL.</span>\n'
            f'  <span>CLEARER PEOPLE. BRIGHTER TOMORROW.</span>\n'
            f'</div>\n'
            f'</footer>')


def footer_block(url):
    """v8.1 ทุกหน้าใช้ท้ายเว็บแบบหน้าแรก (4 คอลัมน์ พื้นดำ) · ไม่มีปุ่มลอยโทร Hotline แล้ว (ผู้สั่งงานสั่งเอาออกทุกหน้า)
    เบอร์โทร / LINE / Facebook กดได้จากไอคอนในท้ายเว็บ"""
    return home_footer_block()


# ภาพแผนที่ประกอบ (แบบเดียวกับ /dealers.html) ระหว่างที่ยังไม่โหลด Google Maps — id ลายพื้นต้องไม่ซ้ำกับ dl-blocks ของ /dealers.html
FF_MAP_ART = (
    '<svg class="dl-map-art" viewBox="0 0 680 620" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><defs>'
    '<pattern id="ff-blocks" width="125" height="90" patternTransform="rotate(-23)" patternUnits="userSpaceOnUse">'
    '<rect width="125" height="90" fill="#e7ebe3"/><rect x="8" y="8" width="46" height="30" rx="3" fill="#d8e0d2"/>'
    '<rect x="64" y="8" width="53" height="30" rx="3" fill="#dce3d6"/><rect x="8" y="48" width="109" height="34" rx="3" fill="#dbe2d5"/>'
    '</pattern></defs><rect width="680" height="620" fill="url(#ff-blocks)"/>'
    '<path d="M490 -40C220 160 680 210 440 380S340 590 520 680" stroke="#bdcfc7" stroke-width="40" fill="none"/>'
    '<path d="M-80 160L710 500M90-60L460 660M-80 480L730 130" stroke="#cbd3c3" stroke-width="25" fill="none"/>'
    '<path d="M-80 160L710 500M90-60L460 660M-80 480L730 130" stroke="#f7f8f2" stroke-width="17" fill="none"/>'
    '<path d="M-80 480L730 130" stroke="#e6d9b8" stroke-width="3" stroke-dasharray="9 6" fill="none"/></svg>')
PIN_ICON = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">'
            '<path d="M19 10c0 5-7 11-7 11S5 15 5 10a7 7 0 1 1 14 0Z"/><circle cx="12" cy="10" r="2.5"/></svg>')


# หน้าที่ไม่มีส่วนท้าย หาร้าน + เพื่อนร่วมทาง และต้องไม่มีเครื่องหมาย @find-family (build นับให้)
# /dealers.html มีช่องค้นหาร้านของตัวเองอยู่แล้ว — สองช่องทำให้สับสน (v10.0 ผู้สั่งงานสั่งเอาออก · ค้างข้อ 49)
NO_FIND_FAMILY = {'/dealers.html'}


def find_family_block(url):
    """ท้าย <main> ทุกหน้า ยกเว้น NO_FIND_FAMILY — หาร้าน + เพื่อนร่วมทาง (v6.5 หน้าแรกส่วน 06 · v10.0 ผู้สั่งงานสั่งให้ทุกหน้าจบแบบนี้ แทนแถบ "ตอนต่อไป")
    ซ้ายคอลลาจภาพบรรยากาศแบรนด์ (AI) · ขวาค้นหาบน Google Maps (รายชื่อร้านเต็มอยู่ที่ /dealers.html) · CSS หมวด 5 .find-family · app.js ส่วนที่ 5
    id ขึ้นต้น ff- ทุกตัว — /dealers.html มี #dealer #dealer-form #locate #map-link ของตัวเอง (ตอนนี้ไม่ใส่ส่วนนี้ แต่กันไว้เผื่อใส่กลับ)
    แผนที่ Google โหลดเมื่อกด "เปิดแผนที่" หรือค้นหาเท่านั้น (v8.8) · ไม่มี JS = ปุ่มซ่อน (hidden) ใช้ลิงก์ "เปิด Google Maps" แทน
    เลข 06 เฉพาะหน้าแรก (หัวข้อหน้าแรกเรียงเป็นบท 01–06)"""
    number = '06 ' if url == '/' else ''
    return f'''<section class="dealer find-family" id="find-family">
  <div class="eyebrow find-family-head">{number}<span></span> FIND FINNIX · FRIENDS &amp; FAMILY <em class="eyebrow-th">หาร้าน · เพื่อนร่วมทาง</em></div>
  <div class="find-family-col reveal">
    <h2>มากกว่าฟิล์ม<br>คือ<span class="nb">เพื่อนร่วมทาง</span></h2>
    <p>คน รถ และเรื่องราวระหว่างทาง<br>โลกของ FINNIX เริ่มต้นที่คุณ</p>
    <a class="pill" href="/dealers.html">พบ FINNIX ใกล้คุณ</a>
    <div class="collage">
      <figure><img src="/assets/car.jpg" alt="การเดินทางบนถนน" loading="lazy"><figcaption>On the road.</figcaption></figure>
      <figure><img src="/assets/hero.jpg" alt="ความสงบระหว่างการเดินทาง" loading="lazy"><figcaption>A moment together.</figcaption></figure>
      <figure><img src="/assets/glass.jpg" alt="เมืองผ่านกระจกรถ" loading="lazy"><figcaption>A different view.</figcaption></figure>
      <span class="handwritten">Same Sun.<br>Different Stories.</span>
    </div>
  </div>
  <div class="find-family-col dealer-copy">
    <h2>FINNIX ใกล้คุณ</h2>
    <p>เริ่มจากพื้นที่ที่สะดวก<br>แล้วไปดู ลอง และเลือกด้วยตัวเอง</p>
    <form id="ff-form">
      <label for="ff-query">จังหวัด เขต หรือพื้นที่</label>
      <div class="search-wrap">
        <input id="ff-query" name="location" placeholder="เช่น บางแค กรุงเทพฯ" required>
        <button type="submit" aria-label="ค้นหาร้าน FINNIX">⌕</button>
      </div>
    </form>
    <button class="text-button location" id="ff-locate">◎ ใช้ตำแหน่งปัจจุบัน</button>
    <p id="ff-status" class="small" role="status"></p>
    <div class="map-panel" id="ff-map">
      {FF_MAP_ART}
      <div class="map-cover">
        <div class="dl-pin" aria-hidden="true">{PIN_ICON}</div>
        <p>ค้นหาพื้นที่ หรือเปิดแผนที่เพื่อดูบริเวณที่<span class="nb">คุณสะดวก</span></p>
        <button class="pill" id="ff-load-map" type="button" hidden>เปิดแผนที่ <span aria-hidden="true">↗</span></button>
      </div>
      <a id="ff-map-link" href="https://www.google.com/maps/search/?api=1&amp;query=Thailand" target="_blank" rel="noopener noreferrer" class="pill">เปิด Google Maps</a>
    </div>
    <p class="small">ติดต่อร้านเพื่อยืนยันสินค้าและเวลาบริการก่อนเดินทาง</p>
  </div>
</section>'''


# ============================================================================
#  4. บล็อกที่สร้างจากข้อมูล — ใส่ <!-- @gen:ชื่อ --><!-- @end gen:ชื่อ --> ในหน้าไหนก็ได้
# ============================================================================
# gen_facts / gen_needs — v6.4 ถอดออกจากหน้าแรกแล้ว (ต้นแบบไม่มี) · ยังไม่มีหน้าที่ใช้ เก็บไว้ย้ายไปใส่หน้าอื่น
def gen_facts():
    """ตัวเลขเด่น 4 ช่อง (เดิมอยู่หน้าแรก)"""
    top = max(rated, key=lambda x: x['heatMax'])
    uv_min = min(v['uv'] for s in SERIES for v in s['variants'] if v['uv'] is not None)
    metal_free = [x for x in summary if x['metalFree'] is True]
    facts = [
        (f'{meta["warrantyYears"]}<small>ปี</small>', 'รับประกันทุกรุ่น', 'ระยะเท่ากันทุกรุ่น ไม่ลดหลั่นตามราคา'),
        (f'{top["heatMax"]}<small>%</small>', 'ลดความร้อนสูงสุด', f'รหัสเข้มสุดของ {e(top["name"])}'),
        (f'{uv_min}<small>%</small>', 'กันยูวีอย่างต่ำ', 'ทุกรหัสในทุกรุ่น ไม่มีข้อยกเว้น'),
        (f'{len(metal_free)}<small>รุ่น</small>', 'ไม่มีชั้นโลหะ', ' · '.join(e(x['name']) for x in metal_free)),
    ]
    items = '\n'.join(f'  <div class="fact"><b>{num}</b><h3>{title}</h3><p>{text}</p></div>' for num, title, text in facts)
    return f'<div class="facts-grid">\n{items}\n</div>'


def gen_needs():
    """กล่องเลือกตามความต้องการ 4 กล่อง พร้อมซีรีส์ที่แนะนำ (เดิมอยู่หน้าแรก)"""
    tiles = []
    for key, label in NEEDS:
        s = by_id[need_to_film[key]]
        tiles.append(f'  <a class="need quiz-choice" href="/films.html?need={key}">\n'
                     f'    <span class="need-copy"><strong>{label}</strong><small>แนะนำ<br><span class="nb">{e(s["name"])} →</span></small></span>\n'
                     f'  </a>')
    return '<div class="need-track">\n' + '\n'.join(tiles) + '\n</div>'


def gen_need_links():
    """/films.html — ปุ่มความต้องการ 4 ปุ่ม เข้าระบบแนะนำ ?need= (v7.6 · ชื่อจาก NEEDS · v7.9 ถอดจากหน้าแรก · v8.0 ลูกศรแยก span ชิดขวา)"""
    return ('<div class="need-links-row">\n'
            + '\n'.join(f'  <a class="pill" href="/films.html?need={key}">{label} <span aria-hidden="true">→</span></a>' for key, label in NEEDS)
            + '\n</div>')


def gen_featured():
    """หน้าแรก ส่วน 05 — ซีรีส์เด่น (HERO_FILM) ในการ์ดภาพรถ · v7.9 แทน "CERAMIC PLUS" ของต้นแบบ (ตอนนั้นไม่มีในโบรชัวร์ ·
    v9.1 ผู้สั่งงานเพิ่ม CERAMIC PLUS เป็นซีรีส์ที่ 6 แล้ว แต่ยังไม่มีตัวเลข จึงยังเป็นซีรีส์เด่นไม่ได้)"""
    s = by_id[HERO_FILM]
    return (f'<p class="product-name">FINNIX<br><strong>{e(s["name"])}</strong></p>\n'
            f'<p>{e(s["th"])} · {e(s["tag"])}</p>\n'
            f'<a class="pill filled" href="/films/{s["id"]}.html">สำรวจ {e(s["name"])}</a>\n'
            f'<a class="text-button" href="/films.html">ดูฟิล์มทุกซีรีส์</a>')


CAR_POSTERS = [CAR_3D['poster'].format(n=n) for n in range(len(CAR_3D['glass']))]
CAR_READY = all((ROOT / p.lstrip('/')).exists() for p in [CAR_3D['src'], *CAR_POSTERS])
TINT_NAMES = ['ไม่ติดฟิล์ม', 'ติดฟิล์มความเข้ม 40', 'ติดฟิล์มความเข้ม 60', 'ติดฟิล์มความเข้ม 80']


def gen_try_scene():
    """หน้าแรกส่วน 04 ภาพทดลองความเข้ม — v9.5 รถ 3D (CAR_3D) เมื่อไฟล์ครบ · ไม่ครบ = ภาพเมือง + ม่านเข้ม (v7.9)
    เริ่มที่ระดับ 60 (ลำดับ 2) ตรงกับ app.js · path ใน data-* ไม่มี / นำหน้า (relativize แปลงแค่ href/src) — app.js ต่อ ROOT เอง"""
    caption = ('<div class="tint-caption"><span>YOUR VIEW. YOUR CHOICE.</span>'
               '<output id="tint-output" for="tint-range">60</output></div>')
    if not CAR_READY:
        return ('<div class="tint-scene">\n'
                '  <img src="/assets/glass.jpg" alt="ภาพเมืองเดียวกันสำหรับทดลองความเข้ม" loading="lazy">\n'
                '  <div id="tint-overlay"></div>\n'
                f'  {caption}\n'
                '</div>')
    glass = ' '.join('none' if g is None else f'{g:g}' for g in CAR_3D['glass'])
    posters = ' '.join(p.lstrip('/') for p in CAR_POSTERS)
    credit = f'\n<p class="car3d-credit">{CAR_3D["credit"]}</p>' if CAR_3D['credit'] else ''
    return (f'<div class="tint-scene car3d" data-src="{CAR_3D["src"].lstrip("/")}" data-posters="{posters}" '
            f'data-glass="{glass}" data-orbit="{CAR_3D["orbit"]}" data-alt="{e(CAR_3D["alt"])}">\n'
            f'  <img class="car3d-poster" src="{CAR_POSTERS[2]}" alt="รถจำลอง{TINT_NAMES[2]}" loading="lazy">\n'
            '  <div class="car3d-bar">\n'
            '    <p class="car3d-status" role="status"></p>\n'
            '    <button type="button" class="pill light car3d-load" hidden><span aria-hidden="true">⟲</span> หมุนดูรถ 3D รอบคัน</button>\n'
            '  </div>\n'
            f'  {caption}\n'
            f'</div>{credit}')


def gen_series_cards():
    """/films.html — การ์ดรุ่น (v8.0 ตามไฟล์ต้นแบบ) · ภาพ + เลข + ชื่อ
    v8.5 ไม่มีหน้าต่างคั่นแล้ว — กดภาพ/ชื่อไปหน้ารุ่นทันที · ค่าหลักขึ้นบนการ์ด · ปุ่ม "ดูสเปก" / "ดูราคา" ไปส่วนนั้นของหน้ารุ่นตรง ๆ
    v9.2 ภาพจาก SERIES_CARD · ชี้ภาพแล้วโลโก้รุ่นขึ้น (.card-logo · ชื่อซ้ำกับใต้ภาพจึงซ่อนจากโปรแกรมอ่านจอ)
    v9.4 โลโก้อยู่บนกระจกดำ (ฟิล์มเข้ม) ที่เลื่อนขึ้นจากขอบล่าง → ใช้โลโก้ฉบับพื้นมืด LOGO_SERIES_WHITE
    v10.9 แยกตามซีรีส์ (films.json "groups" · เดิมหกใบ 3+3) — หัวซีรีส์ + การ์ดรุ่นในซีรีส์ · เลขบนการ์ดนับต่อกันทั้งหน้า (ตรงกับเลขหน้ารุ่น)
    --n / data-n = จำนวนรุ่นในซีรีส์ (v11.3): จอ ≥1251 ตาราง 5 ช่อง — CERAMIC 4 เต็มแถว · METALIZE 2 + PRIME 3 แถวเดียวกัน · CSS หมวด 6"""
    number = {x['id']: i for i, x in enumerate(summary, 1)}
    groups = []
    for g in GROUPS:
        cards = [series_card(by_id[m], number[m]) for m in g['models']]
        groups.append(
            f'<section class="series-group" data-n="{len(cards)}" style="--n:{len(cards)}" aria-labelledby="group-{g["id"]}">\n'
            f'  <h3 class="series-group-head" id="group-{g["id"]}">{e(g["name"])} <em>SERIES</em> <small>{len(cards)} รุ่น</small></h3>\n'
            '  <div class="series-grid">\n' + '\n'.join(cards) + '\n  </div>\n'
            '</section>')
    return '<div class="series-groups">\n' + '\n'.join(groups) + '\n</div>'


def series_card(x, i):
    """การ์ดรุ่นหนึ่งใบใน gen_series_cards · i = เลขบนการ์ด"""
    src, pos = SERIES_CARD.get(x['id'], SERIES_PHOTO[x['id']])
    logo = f'<span class="card-logo" aria-hidden="true">{series_logo(x["id"], x["name"], white=True)}</span>'
    missing = pending(series_var(x) + '_SPEC')   # v9.1 รุ่นที่ยังไม่มีตัวเลข
    # v11.3 ผู้สั่งงานสั่ง: ทุกใบใช้ "ราคาเต็มคัน เริ่มต้นที่ X บาท" · v11.12 X = ราคารถเก๋ง (start_price) จึงเขียนว่า "รถเก๋ง" กำกับ เพราะในหน้ารุ่นมีกระบะที่ถูกกว่า · ยังไม่ยืนยันราคา = รอข้อมูล (data-var PRICE_<รุ่น>)
    if x['price'] and x['priceOnCard']:
        amount = f'<b>{start_price(x["price"]):,}</b> บาท'
    else:
        amount = pending('PRICE_' + series_var(x))
    price = f'<span class="nb">ราคาเต็มคันรถเก๋ง</span> <span class="nb">เริ่มต้นที่ {amount}</span>'
    name_th = e(x['th']) if x['th'] else f'ชื่อไทย{pending(series_var(x) + "_NAME_TH")}'   # v11.3 SUPREME
    return (f'    <article class="series-card" data-id="{x["id"]}">\n'
            f'      <a class="card-button" href="/films/{x["id"]}.html">\n'
            f'        <span class="card-photo"><img src="{src}" style="object-position:{pos}" alt="" loading="lazy">{logo}<span class="card-number">{i:02d}</span></span>\n'
            f'        <span class="card-line"><span><strong>{e(x["name"])}</strong><small>{name_th}</small></span></span>\n'
            f'      </a>\n'
            f'      <p class="card-facts"><span class="nb">ลดความร้อน <b>{x["heat"] or missing}</b></span> · <span class="nb">แสงส่องผ่าน <b>{x["vlt"] or missing}</b></span><br>{price}</p>\n'
            f'      <p class="card-links"><a class="pill" href="/films/{x["id"]}.html#spec">ดูสเปก <span aria-hidden="true">→</span></a>'
            f'<a class="pill" href="/films/{x["id"]}.html#price">ดูราคา <span aria-hidden="true">→</span></a></p>\n'
            f'    </article>')


def contact_link(href, text, var_name):
    """ลิงก์ช่องทางติดต่อ (v11.14) · ไม่มีลิงก์ = ข้อความ · ไม่มีทั้งสอง = รอข้อมูล"""
    if not (href and text):
        return value_or_var(text, var_name)
    external = ' target="_blank" rel="noopener noreferrer"' if href.startswith('http') else ''
    return f'<a href="{e(href)}"{external}>{e(text)}</a>'


def gen_hq():
    """/dealers.html — ข้อมูลสำนักงานใหญ่ (ค่ามาจาก SITE ด้านบน) · v8.3 Hotline ตัวใหญ่ตามต้นแบบ dealers.html แล้วตามด้วยรายการเดิม"""
    rows = [
        ('ที่อยู่', contact_link(SITE['map_url'], SITE['address'], 'COMPANY_ADDRESS')),
        ('เวลาทำการ', value_or_var(SITE['office_hours'], 'OFFICE_HOURS')),
        ('อีเมล', contact_link(SITE['email'] and f'mailto:{SITE["email"]}', SITE['email'], 'COMPANY_EMAIL')),
        ('LINE', contact_link(SITE['line_url'], SITE['line_id'], 'LINE_OA_ID')),
        ('Facebook', contact_link(SITE['facebook_url'], SITE['facebook_name'], 'FACEBOOK_URL')),
        ('Instagram', contact_link(SITE['instagram_url'], SITE['instagram_name'], 'INSTAGRAM_URL')),
        ('TikTok', contact_link(SITE['tiktok_url'], SITE['tiktok_name'], 'TIKTOK_URL')),   # v11.14 แทนเลขทะเบียนนิติบุคคล
    ]
    items = '\n'.join(f'  <dt>{k}</dt><dd>{v}</dd>' for k, v in rows)
    return (f'<div class="dl-hotline">\n'
            f'  <small>HEAD OFFICE / HOTLINE</small>\n'
            f'  <a href="tel:{SITE["hotline"]}">{SITE["hotline_display"]} <span aria-hidden="true">↗</span></a>\n'
            f'</div>\n'
            f'<dl>\n{items}\n</dl>')


def gen_company():
    """/about.html — ข้อมูลบริษัท 3 แถว (v8.3 ตามต้นแบบ about) · ชื่อบริษัทกับเบอร์มาจาก SITE"""
    return ('<dl class="ab-details">\n'
            f'  <div><dt>บริษัท</dt><dd>{SITE["company"]}</dd></div>\n'
            '  <div><dt>ผลิตภัณฑ์</dt><dd>ฟิล์มกรองแสงและฟิล์มใสกันรอยรถยนต์</dd></div>\n'
            f'  <div><dt>สำนักงานใหญ่</dt><dd><a class="ab-phone" href="tel:{SITE["hotline"]}">{SITE["hotline_display"]}</a></dd></div>\n'
            '</dl>')


ID_BY_NAME = {x['name']: x['id'] for x in summary}   # v8.5 การ์ดผลงานลิงก์ไปหน้ารุ่นของฟิล์มที่ใช้
WORK_COUNT = {x['name']: sum(1 for item in gallery['items'] if item['series'] == x['name']) for x in summary}
WORK_PHOTO_ICON = ('<svg viewBox="0 0 32 32" aria-hidden="true"><rect x="3" y="5" width="26" height="22" rx="2"/>'
                   '<circle cx="11" cy="12" r="2.5"/><path d="m4 23 7-6 5 4 5-8 8 10"/></svg>')
WORK_WORD = 'รายการตัวอย่าง' if gallery.get('placeholder') else 'ผลงาน'   # v10.4 ผลงานจริงแล้ว (placeholder: false)


def work_photos(item):
    """v10.4 ภาพของผลงานคันนี้ assets/works/<photo>-<n>.jpg เรียงตามเลข (tools/work_photos.py ทำให้)
    เทียบชื่อเต็ม — "avatr" ต้องไม่ไปเก็บภาพของ "avatr-07" """
    if not item.get('photo'):
        return []
    found = []
    for p in (ROOT / 'assets' / 'works').glob(f'{item["photo"]}-*.jpg'):
        m = re.fullmatch(re.escape(item['photo']) + r'-(\d+)', p.stem)
        if m:
            found.append((int(m.group(1)), p.name))
    return [name for _, name in sorted(found)]


WORK_PHOTOS = [work_photos(item) for item in gallery['items']]
WORK_MISSING = [f'data/gallery.json: {item["car"]} มี "photo": "{item["photo"]}" แต่ไม่พบ assets/works/{item["photo"]}-1.jpg'
                ' — รัน python tools/work_photos.py ก่อน'
                for item, photos in zip(gallery['items'], WORK_PHOTOS) if item.get('photo') and not photos]


def gen_works_meta():
    """/works.html — ตัวเลขใต้หัวหน้า (v8.2 ตามต้นแบบ works.html) · นับจาก gallery.json"""
    series = sum(1 for n in WORK_COUNT.values() if n)
    return (f'<p class="works-meta"><span><b>{len(gallery["items"])}</b> {WORK_WORD}</span>'
            f'<span><b>{series:02d}</b> รุ่นฟิล์ม</span></p>')


def work_slides(item, photos):
    """v10.4 ภาพจริงทั้งชุดของคันนี้ — แถบเลื่อนแนวนอน (scroll-snap ใน merge.css หมวด 12 · ปัดนิ้วได้แม้ไม่มี JS)
    ปุ่ม ‹ › กับตัวนับซ่อนอยู่ (hidden) จน app.js ส่วนที่ 8 เปิด — ไม่มีปุ่มที่กดแล้วไม่ทำอะไร"""
    car, series, total = e(item['car']), e(item['series']), len(photos)
    imgs = ''.join(f'<img src="/assets/works/{name}" alt="{car} ติดฟิล์ม {series} — ภาพที่ {n} จาก {total}" '
                   'width="800" height="800" loading="lazy" decoding="async">'
                   for n, name in enumerate(photos, 1))
    slides = f'<div class="work-slides" role="group" tabindex="0" aria-label="ภาพผลงาน {car} {total} ภาพ">{imgs}</div>'
    if total < 2:
        return slides
    return (slides + '<div class="work-nav" hidden>'
            f'<button type="button" class="work-prev" aria-label="ภาพก่อนหน้า — {car}"><span aria-hidden="true">‹</span></button>'
            f'<span class="work-counter" aria-live="polite">1 / {total}</span>'
            f'<button type="button" class="work-next" aria-label="ภาพถัดไป — {car}"><span aria-hidden="true">›</span></button></div>')


def work_card(item, index, on_series=False):
    """การ์ดผลงานหนึ่งคัน — ใช้ทั้ง /works.html (gen_gallery) และหน้ารุ่น (series_works · v10.6)
    on_series=True บนหน้ารุ่น — ไม่มีป้ายซีรีส์ (หัวส่วนบอกแล้ว) และไม่มีลิงก์ "ดูฟิล์ม <ซีรีส์>" (จะพากลับมาหน้าเดิม)
    v10.7 เลิกเขียน "7 ภาพ" ใต้การ์ด — ตัวนับ "1 / 7" บนภาพบอกอยู่แล้ว
    คันที่ยังไม่มีภาพขึ้นกรอบ "รอภาพผลงานจริง" (ห้ามใช้ภาพ AI) · รหัส 4 ช่อง (แยกบานข้างคู่หน้า/คู่หลัง) → .work-spec.is-four เรียง 2×2"""
    roof = ' class="roof"'
    specs = ''.join(
        f'<div{roof if f["position"] == "หลังคาแก้ว" else ""}><dt>{e(f["position"])}</dt><dd>{e(f["code"])}</dd></div>'
        for f in item['fit'])
    four = ' is-four' if sum(1 for f in item['fit'] if f['position'] != 'หลังคาแก้ว') == 4 else ''
    photos = WORK_PHOTOS[gallery['items'].index(item)]
    if photos:
        photo = f'    <div class="work-photo">{work_slides(item, photos)}</div>\n'
        note = ''
    else:
        photo = (f'    <div class="work-photo"><div class="work-placeholder">{WORK_PHOTO_ICON}<p>รอภาพผลงานจริง</p><small>FINNIX FILM</small></div>'
                 f'<span class="work-index">{index:02d}</span><span class="work-photo-label">ภาพผลงานกำลังอัปเดต</span></div>\n')
        note = f'<small>{WORK_WORD}</small>'
    link = ('' if on_series else
            f'<a class="work-film-link" href="/films/{ID_BY_NAME.get(item["series"], "")}.html">ดูฟิล์ม {e(item["series"])} <span aria-hidden="true">→</span></a>')
    label = '' if on_series else f'      <p class="work-series">{e(item["series"])}</p>\n'
    bottom = f'      <div class="work-bottom">{note}{link}</div>\n' if note or link else ''
    return (f'  <article class="work-card" data-series="{e(item["series"])}">\n'
            + photo +
            '    <div class="work-content">\n'
            + label +
            f'      <h3>{e(item["car"])}</h3>\n'
            f'      <dl class="work-spec{four}">{specs}</dl>\n'
            + bottom +
            '    </div>\n'
            '  </article>')


def series_works(s):
    """v10.6 หน้ารุ่น — "รถที่ติด <ซีรีส์>" การ์ดผลงานทุกคันของซีรีส์นี้ (ผู้สั่งงานสั่ง · วางหลังราคา ก่อนทางเลือกอื่น)
    ซีรีส์ที่ยังไม่มีผลงานใน gallery.json → ไม่มีส่วนนี้ (คืน '') · จับคู่ด้วยชื่ออังกฤษตรงตัว เหมือนปุ่มกรองของ /works.html
    แสดงทีละแถว + ปุ่มดูเพิ่ม (app.js ส่วนที่ 8 · ไม่มี JS = เห็นครบทุกคัน ปุ่มซ่อนอยู่) · id ขึ้นต้น sp-work- ไม่ชนกับ /works.html"""
    items = [item for item in gallery['items'] if item['series'] == s['name']['en']]
    if not items:
        return ''
    name = e(s['name']['en'])
    counts = {len(WORK_PHOTOS[gallery['items'].index(item)]) for item in items}
    each = f' ปัดดูได้คันละ {counts.pop()} ภาพ' if len(counts) == 1 and 0 not in counts else ''
    cards = '\n'.join(work_card(item, i, on_series=True) for i, item in enumerate(items, 1))
    return ('<section class="sp-works" id="works">\n'
            '  <div class="sp-works-head">\n'
            '    <div>\n'
            '      <div class="eyebrow"><span></span> INSTALLED <em class="eyebrow-th">ผลงานติดตั้งจริง</em></div>\n'
            f'      <h2>รถที่ติด {name}</h2>\n'
            f'      <p>{len(items)} คัน · ภาพจริงจากงานติดตั้ง{each}</p>\n'
            '    </div>\n'
            '    <a class="sp-text-link" href="/works.html">ดูผลงานทุกซีรีส์</a>\n'
            '  </div>\n'
            '  <div class="work-grid" id="sp-work-grid">\n'
            + indent(cards, '  ') + '\n'
            '  </div>\n'
            '  <div class="works-more">\n'
            '    <button type="button" class="pill" id="sp-work-more" hidden>ดูผลงานเพิ่มเติม <span aria-hidden="true">+</span></button>\n'
            '    <p id="sp-work-shown" aria-live="polite"></p>\n'
            '  </div>\n'
            '</section>')


def gen_gallery():
    """/works.html — ปุ่มกรอง + การ์ดผลงาน (data/gallery.json) · v8.2 ดีไซน์ตามไฟล์ต้นแบบ C:/Claude/works.html
    ปุ่มแสดงเพิ่มใช้ JS → hidden แล้ว app.js ส่วนที่ 8 เปิด
    v8.5 ปุ่ม "ดูรายละเอียด" (หน้าต่างที่ข้อมูลซ้ำกับการ์ด) → ลิงก์ "ดูฟิล์ม <ซีรีส์> →" ไปหน้ารุ่นตรง ๆ
    v10.4 ภาพจริงจาก assets/works/ ทั้งชุดต่อคัน (work_slides) · v10.6 markup การ์ดย้ายไป work_card() ใช้ร่วมกับหน้ารุ่น"""
    total = len(gallery['items'])
    # v7.7 จำนวนคันต่อซีรีส์บนปุ่ม (ซีรีส์ที่ยังไม่มีผลงานไม่ขึ้นปุ่ม — กดแล้วจะว่างเปล่า)
    chips = [f'  <button class="work-filter" data-filter="all" aria-pressed="true">ทั้งหมด <small>{total}</small></button>']
    chips += [f'  <button class="work-filter" data-filter="{e(x["name"])}" aria-pressed="false">{e(x["name"])} <small>{WORK_COUNT[x["name"]]}</small></button>'
              for x in summary if WORK_COUNT[x['name']]]
    # เรียงสลับซีรีส์ (รอบละคันต่อซีรีส์ ตามต้นแบบ) — แสดงทีละ 12 คัน (มือถือ 6) จะได้เห็นหลายซีรีส์ตั้งแต่แรก · ข้อมูลใน gallery.json ไม่เปลี่ยน
    queues = [[item for item in gallery['items'] if item['series'] == x['name']] for x in summary]
    ordered = [q[r] for r in range(max(map(len, queues))) for q in queues if r < len(q)]
    ordered += [item for item in gallery['items'] if item not in ordered]   # ซีรีส์สะกดไม่ตรง films.json ก็ยังขึ้น
    cards = [work_card(item, i) for i, item in enumerate(ordered, 1)]
    return ('<div class="works-toolbar">\n'
            '  <h2>เลือกดูตามรุ่นฟิล์ม</h2>\n'
            '</div>\n'
            '<div class="works-filters" role="group" aria-label="กรองผลงานตามรุ่นฟิล์ม">\n' + '\n'.join(chips) + '\n</div>\n'
            '<div class="work-grid" id="work-grid">\n' + '\n'.join(cards) + '\n</div>\n'
            '<div class="works-more">\n'
            f'  <button type="button" class="pill" id="work-more" hidden>ดู{WORK_WORD}เพิ่มเติม <span aria-hidden="true">+</span></button>\n'
            '  <p id="work-shown" aria-live="polite"></p>\n'
            '</div>')


GEN = {
    'facts': gen_facts,
    'needs': gen_needs,
    'need-links': gen_need_links,
    'featured': gen_featured,
    'try-scene': gen_try_scene,
    'series-cards': gen_series_cards,
    'hq': gen_hq,
    'gallery': gen_gallery,
    'works-meta': gen_works_meta,
    'company': gen_company,
}
SHARED = {'assets': assets_block, 'header': header_block, 'footer': footer_block, 'find-family': find_family_block}


def fill(src, name, block):
    """แทนเนื้อหาระหว่าง <!-- @name --> กับ <!-- @end name --> โดยย่อหน้าตามบรรทัดของเครื่องหมายเปิด"""
    pattern = re.compile(rf'^([ \t]*)<!-- @{re.escape(name)} -->.*?<!-- @end {re.escape(name)} -->', re.S | re.M)

    def replace(m):
        pad = m.group(1)
        return f'{pad}<!-- @{name} -->\n{indent(block, pad)}\n{pad}<!-- @end {name} -->'
    return pattern.subn(replace, src)


# v8.6 เว็บขึ้น GitHub Pages ที่ path ย่อย (kuyla2555.github.io/PJ-Finnix-Film/) — ลิงก์ที่ขึ้นต้นด้วย / จะไปหาที่ root ของโดเมนแล้ว 404
# จึงแปลง href="/…" src="/…" ทั้งหน้า (รวมส่วนที่เขียนมือนอกเครื่องหมาย) เป็น relative ตามความลึกของหน้า — ในโค้ดยังเขียนแบบ /films.html ได้เหมือนเดิม
ROOT_LINK = re.compile(r'(?<=\s)(href|src)="/(?!/)([^"]*)"')


def relativize(src, rel):
    up = '../' * rel.count('/')

    def replace(m):
        target = up + m.group(2)
        if not target or target[0] in '#?':   # หน้าแรก "/" "/#ส่วน" → "./" "./#ส่วน" (ถ้าเหลือแค่ "#ส่วน" จะกลายเป็นส่วนของหน้าเดิม)
            target = './' + target
        return f'{m.group(1)}="{target}"'
    return ROOT_LINK.sub(replace, src)


# ============================================================================
#  เขียนทุกหน้า
# ============================================================================
# v7.4 หน้าละไฟล์ชื่อตามหน้า: index.html (หน้าแรก) · <หน้า>.html ที่ root · films/<id>.html (หน้ารุ่น สร้างทั้งไฟล์)
pages = set(ROOT.glob('*.html')) | set((ROOT / 'films').glob('*.html'))
pages |= {ROOT / 'films' / f'{s["id"]}.html' for s in SERIES}
problems = list(WORK_MISSING)   # v10.4 ผลงานที่ระบุภาพไว้แต่ยังไม่มีไฟล์
if CAR_READY and not CAR_3D['credit']:
    problems.append(f'มีโมเดล {CAR_3D["src"]} แต่ CAR_3D["credit"] ว่าง — ใส่เครดิตตามสัญญาอนุญาตของโมเดลก่อน')
for page in sorted(pages):
    rel = page.relative_to(ROOT).as_posix()
    url = '/' if rel == 'index.html' else '/' + rel
    if rel.startswith('films/'):
        series_id = rel[len('films/'):-len('.html')]
        number = [s['id'] for s in SERIES].index(series_id) + 1
        src = series_page(next(s for s in SERIES if s['id'] == series_id), number)
    else:
        src = page.read_text(encoding='utf-8')
    for name, make in SHARED.items():
        src, count = fill(src, name, make(url))
        need = 0 if name == 'find-family' and url in NO_FIND_FAMILY else 1
        if count != need:
            problems.append(f'{rel}: เครื่องหมาย @{name} มี {count} คู่ (ต้องมี {need})')
    if '<!-- @next -->' in src:   # v10.0 แถบ "ตอนต่อไป" เลิกใช้ — แทนด้วย @find-family
        problems.append(f'{rel}: ยังมีเครื่องหมาย @next ที่เลิกใช้แล้ว — เปลี่ยนเป็น <!-- @find-family --><!-- @end find-family -->')
    for name, make in GEN.items():
        src, _ = fill(src, f'gen:{name}', make())
    write(rel, relativize(src, rel))

print(f'หน้า {len(pages)} · ซีรีส์ {len(GROUPS)} · รุ่น {len(SERIES)} · ร้าน {len(dealers["dealers"])} · ผลงาน {len(gallery["items"])} · '
      f'need→film {need_to_film} | {"ต่าง" if CHECK else "เขียน"} {len(changed)} ไฟล์')
for path in changed:
    print('  ', path)
for p in problems:
    print('***', p)
if problems or (CHECK and changed):
    sys.exit(1)
