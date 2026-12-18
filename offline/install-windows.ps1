# ใช้: .\offline\install-windows.ps1 full   (หรือ simple)  รันที่โฟลเดอร์โปรเจกต์
param([ValidateSet("full","simple")][string]$Version = "full")
$py = if ($Version -eq "full") { "3.11" } else { "3.12" }
uv venv --offline --python $py
uv pip install --offline --no-index --find-links "offline\$Version\wheels" -r "offline\$Version\requirements.txt"
$app = if ($Version -eq "full") { "main:app" } else { "app:app" }
Write-Host "เสร็จแล้ว เปิดเซิร์ฟเวอร์: .venv\Scripts\python -m uvicorn $app"
