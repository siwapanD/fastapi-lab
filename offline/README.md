# ติดตั้งไลบรารีแบบออฟไลน์

โฟลเดอร์นี้เก็บไฟล์ไลบรารี (wheel) ที่ตรงกับ `uv.lock` ของแต่ละ branch ไว้ล่วงหน้า
รองรับ macOS (Apple Silicon และ Intel), Windows 64 บิต และ Linux x86_64
แต่ละเครื่องสร้าง `.venv` ของตัวเองจากไฟล์เหล่านี้ ไม่ต้องดาวน์โหลดจากเน็ต

| branch | โฟลเดอร์ | Python ที่ต้องมีในเครื่อง |
|---|---|---|
| `version/full` | `offline/full` | 3.11.x |
| `version/simple` | `offline/simple` | 3.12.x |

## macOS / Linux

```sh
git switch version/full          # หรือ version/simple
uv venv --offline --python 3.11  # simple ใช้ 3.12
uv pip install --offline --no-index \
  --find-links offline/full/wheels -r offline/full/requirements.txt
.venv/bin/python -m uvicorn main:app   # simple ใช้ app:app
```

## Windows (PowerShell)

```powershell
git switch version/full
uv venv --offline --python 3.11
uv pip install --offline --no-index `
  --find-links offline\full\wheels -r offline\full\requirements.txt
.venv\Scripts\python -m uvicorn main:app
```

หรือใช้สคริปต์ (หลัง `git switch` แล้ว): `.\offline\install-windows.ps1 full` (หรือ `simple`)
ถ้า PowerShell ไม่ยอมรัน: `Set-ExecutionPolicy -Scope Process Bypass`

## หมายเหตุ

- ใช้ `uv pip install` ไม่ใช่ `uv sync` เพราะ `uv sync` ต้องการแคชหรือเน็ต
- เครื่องต้องมี Python เวอร์ชันที่ระบุแล้ว ถ้าไม่มี `uv` ต้องโหลด Python ซึ่งต้องใช้เน็ต
- ไม่ได้รองรับ Linux ARM และ Windows ARM
- โฟลเดอร์ `offline/*/wheels/` ไม่ถูกเก็บใน git (ขนาดประมาณ 290 MB) แจกผ่านแฟลชไดรฟ์หรือแชร์ไฟล์
