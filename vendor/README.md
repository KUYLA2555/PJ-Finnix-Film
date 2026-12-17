# vendor/ — ไลบรารีภายนอกที่วางไว้ในเว็บเอง

CSP ของเว็บ (`HEAD_META` ใน `tools/build.py`) ให้โหลดสคริปต์ได้เฉพาะไฟล์ของเว็บเอง จึงต้องวางไฟล์ไว้ที่นี่แทนการลิงก์ CDN · **ห้ามแก้ไฟล์ในโฟลเดอร์นี้ด้วยมือ**

| ไฟล์ | คืออะไร |
|---|---|
| `model-viewer.min.js` | **`@google/model-viewer` 4.3.1** (npm · ไฟล์ `dist/model-viewer.min.js` รวม three.js r183 ไว้ในตัว · ES module 1.07 MB) · sha256 `283b0672384614b4847636c306fc93fe4b1fcadc76d668b4e47f0ca76bcf033b` · ใช้ที่หน้าแรกส่วน 04 (รถ 3D) — `app.js` ส่วนที่ 3 โหลดด้วย `import()` **เมื่อเลื่อนใกล้ถึงส่วน 04** ไม่โหลดตอนเปิดหน้า (v9.8 · v9.5 เมื่อกดปุ่ม · โหมดประหยัดเน็ตยังต้องกด) · ตัวถอดไฟล์บีบอัด meshopt ที่ฝังในไฟล์เริ่มทำงานเองตอน import แล้วถูก CSP บล็อก → คอนโซลขึ้น error WebAssembly (ไม่กระทบโมเดลที่ไม่บีบอัด · ข้อ 43 ใน `docs/CHANGELOG.md` — ตัดสินแล้ว 22 ต.ค. 2569 ว่าไม่ผ่อน CSP) |
| `LICENSE-model-viewer.txt` | สัญญาอนุญาต Apache-2.0 ของ model-viewer (ไฟล์ `LICENSE` จากแพ็กเกจเดียวกัน) — ต้องอยู่คู่กับไฟล์ข้างบนเสมอ |
| `leaflet.js` · `leaflet.css` | **Leaflet 1.9.4** (npm `leaflet` · ไฟล์ `dist/` · ตรวจ integrity ของแพ็กเกจตรงแล้ว) · sha256 ของ js `db49d009c841f5ca34a888c96511ae936fd9f5533e90d8b2c4d57596f4e5641a` · css แปลงบรรทัดเป็น LF อย่างเดียว · ใช้ที่ `/dealers.html` หน้าเดียว (`PAGE_ASSETS` ใน `build.py` · `app.js` ส่วนที่ 7 · v11.17) · ภาพแผนที่มาจาก `tile.openstreetmap.org` (เปิดใน CSP `img-src`) — ต้องมีเครดิต © OpenStreetMap บนแผนที่เสมอ · ไม่ได้เอาโฟลเดอร์ `images/` มา เพราะหมุดวาดเองเป็น SVG |
| `LICENSE-leaflet.txt` | สัญญาอนุญาต BSD-2-Clause ของ Leaflet — ต้องอยู่คู่กับไฟล์ข้างบนเสมอ |

**อัปเดตเวอร์ชัน**: `npm pack @google/model-viewer@<เวอร์ชัน>` ในโฟลเดอร์ชั่วคราว (ไม่ต้อง install) → แตกไฟล์ → คัดลอก `package/dist/model-viewer.min.js` กับ `package/LICENSE` มาทับ → แก้เวอร์ชันกับ sha256 ในตารางนี้ → ตรวจ `grep -c "eval(\|new Function" model-viewer.min.js` ต้องได้ 0 (CSP บล็อก) → เปิดหน้าแรกกดหมุนดูรถ

`model-viewer.min.js` มี URL ของตัวถอดรหัส Draco / KTX2 บน gstatic ซึ่งจะถูกเรียกเฉพาะเมื่อโมเดลถูกบีบอัดแบบนั้น — CSP บล็อกอยู่ **โมเดลที่ใช้ต้องเป็น GLB ธรรมดา ไม่บีบอัด Draco/KTX2**
