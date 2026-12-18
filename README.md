# fastapi-lab

โปรเจกต์เดียว สองเวอร์ชันของแลบ **FastAPI + POST + ทำนายราคาตั๋ว + แชทกับ AI** (วิชา IIT67-261 AI Application) แต่ละเวอร์ชันอยู่คนละ branch

| branch | เหมาะกับ | โมเดลราคา | Python (ล็อกด้วย uv) |
|---|---|---|---|
| `version/full` | ห้องที่อยากได้โจทย์เต็ม 5 ช่อง | Random Forest (scikit-learn), 5 ช่อง | 3.11.14 |
| `version/simple` | ห้องที่อยากเริ่มเบา ติดตั้งเร็ว | ค่ามัธยฐานตามสายการบิน + จุดพัก (ไม่มี scikit-learn) | 3.12.12 |

```sh
git switch version/full      # หรือ version/simple
cp .env.example .env         # ใส่ LLM_API_KEY ที่ผู้สอนแจก
uv sync --locked
```

แต่ละ branch มี `README.md` ของตัวเอง (อ่านหลัง switch) branch `main` เก็บเฉพาะของที่ใช้ร่วมกัน **ไม่มีตัวแอปหรือ `pyproject.toml` จึงรันแอปจาก `main` ไม่ได้** ให้ clone หรือ switch ไปยังเวอร์ชันที่จะใช้ก่อน

## เครื่องใหม่: clone แล้วสร้าง venv พร้อมรัน

ติดตั้ง Git และ [uv](https://docs.astral.sh/uv/getting-started/installation/) ก่อน (Windows: `winget install --id=astral-sh.uv -e` แล้วเปิด PowerShell ใหม่)

**Windows PowerShell — เวอร์ชันเต็ม:**

```powershell
git clone --branch version/full https://github.com/siwapanD/fastapi-lab.git
cd fastapi-lab
powershell -File .\setup.ps1
uv run --locked python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

**Windows PowerShell — เวอร์ชันเบา:**

```powershell
git clone --branch version/simple https://github.com/siwapanD/fastapi-lab.git
cd fastapi-lab
powershell -File .\setup.ps1
uv run --locked python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

macOS/Linux ใช้คำสั่ง clone และรันเดียวกัน แต่เปลี่ยนบรรทัด setup เป็น `sh setup.sh` หาก PowerShell ไม่อนุญาตสคริปต์ ใช้ `uv sync --locked` โดยตรงแทน แล้วคัดลอก `.env.example` เป็น `.env` เฉพาะเมื่อยังไม่มีไฟล์นี้

เปิด http://127.0.0.1:8000/docs และทดสอบด้วย `uv run --locked python -m unittest -v`

- สคริปต์ setup อยู่ในทั้ง `version/full` และ `version/simple` โดยใช้ Python/แพ็กเกจตาม `.python-version` และ `uv.lock` ไม่ต้อง activate venv
- สคริปต์สร้าง `.env` จากตัวอย่างเฉพาะเมื่อยังไม่มีไฟล์ ไม่ทับ key เดิม แก้ `LLM_API_KEY` เองหากต้องการ AI; ไม่ใส่ key ก็ใช้ API และแชทตามกติกาได้
- `.env` และ `.venv/` ถูก ignore ไม่ถูกส่งขึ้น GitHub

## ทำไมไม่ push `.venv` ไปใช้เครื่องอื่น

ไม่ควร push หรือคัดลอก `.venv` ข้ามเครื่อง: ข้างในมี path ของ Python บนเครื่องที่สร้าง และบางแพ็กเกจมีไฟล์ที่คอมไพล์เฉพาะระบบ (Windows/macOS/Linux, x86/ARM) ย้ายแล้วอาจรันไม่ขึ้น ให้ส่งโค้ด, `pyproject.toml`, `uv.lock`, `.python-version` และสคริปต์ setup ผ่าน Git แล้วสร้าง `.venv` ใหม่บนเครื่องปลายทางด้วย `uv sync --locked` แทน

ไฟล์ล็อกช่วยให้ติดตั้ง dependency ตามเวอร์ชันที่กำหนด แต่ไฟล์แพ็กเกจและ dependency บางตัวอาจต่างกันตามระบบปฏิบัติการ ต้องมี Python และแพ็กเกจที่รองรับเครื่องปลายทาง ไม่ได้รับประกันทุก OS/สถาปัตยกรรม การทดสอบรอบนี้ครอบคลุม Windows x64 เท่านั้น

หาก clone ไว้แล้ว ให้เข้าโฟลเดอร์โปรเจกต์และเลือก branch ก่อน เช่น `git switch version/simple` แล้วทำขั้นตอน setup และรันของเวอร์ชันนั้น ไม่ต้อง clone ซ้ำ

หลังติดตั้งแล้ว เปิดใช้งานครั้งต่อไปจากโฟลเดอร์โปรเจกต์ได้เลย:

```powershell
# version/full
uv run --locked python -m uvicorn main:app --host 127.0.0.1 --port 8000

# version/simple (เลือกใช้บรรทัดเดียวตาม branch)
uv run --locked python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

หยุดแอปด้วย `Ctrl+C` ไม่ต้อง activate venv และอย่าใช้ `.venv` เดิมที่คัดลอกมาจากเครื่องอื่น

## สอนทั้งห้อง: ลดปัญหาโหลดไลบรารีพร้อมกัน

- ให้นักศึกษาทำขั้นตอน "เครื่องใหม่" ข้างบน **ก่อนวันเรียน** (เป็นการบ้าน) ไม่ใช่โหลดพร้อมกันทั้งห้องตอนเริ่มคาบ
- uv เก็บ cache ไว้ในเครื่อง การติดตั้งซ้ำจึงใช้ไฟล์เดิมได้ถ้า cache ยังอยู่และเวอร์ชันไม่เปลี่ยน แต่เครื่องใหม่ยังต้องดาวน์โหลดครั้งแรก วิธีนี้ไม่ได้ป้องกันการถูกจำกัดการดาวน์โหลดเมื่อทั้งห้องติดตั้งพร้อมกัน
- ถ้าเลือกได้ ให้ใช้ `version/simple` สำหรับห้องที่เน็ตช้า (ไม่มี scikit-learn โหลดน้อยกว่ามาก)
- เช็กว่าพร้อมแล้ว: `uv run --locked python -m unittest -v` ต้องขึ้น `OK`

## ตั้งค่า LLM (ใช้ร่วมกันทั้งสอง branch)

| ตัวแปรใน `.env` | ค่า |
|---|---|
| `LLM_BASE_URL` | `https://llm.wu.ac.th/v1` (รูปแบบเดียวกับ OpenAI) |
| `LLM_API_KEY` | key ที่ผู้สอนแจก **ห้าม commit** (`.env` ถูก ignore แล้ว) |
| `LLM_MODEL` | `qwen4-35b` (ใช้ตัวเดียว ไม่มีตัวสำรอง) |

ลองด้วย curl:

```sh
curl https://llm.wu.ac.th/v1/chat/completions \
  -H "Authorization: Bearer $LLM_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model": "qwen4-35b", "messages": [{"role": "user", "content": "สวัสดี"}]}'
```

ลองผ่านโค้ด: `uv run --locked python llm.py` (ไฟล์ `llm.py` ใช้ไลบรารีมาตรฐาน ไม่ต้องลงแพ็กเกจเพิ่ม)

**หมายเหตุ:** ถ้า LLM ใช้ไม่ได้ ทั้งสองเวอร์ชันยังทำงานแบบแชทถามทีละช่องโดยไม่ใช้ AI

## ไฟล์ใน branch นี้

`main` เก็บเฉพาะของที่ใช้ร่วมกัน: `llm.py`, `.env.example`, `.gitignore` และ README นี้ (โฟลเดอร์ `offline/` เป็นชุดเก่า ไม่แนะนำให้ใช้แล้ว) โค้ดแลบอยู่ใน `version/full` และ `version/simple`
