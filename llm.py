"""ตัวเรียก LLM กลางของโปรเจกต์ (ใช้ไลบรารีมาตรฐานของ Python เท่านั้น ใช้ได้ทุก branch)

อ่านค่าจากตัวแปรสภาพแวดล้อม หรือไฟล์ .env ในโฟลเดอร์นี้:
  LLM_BASE_URL, LLM_API_KEY, LLM_MODEL, LLM_FALLBACK_MODEL
"""
import json
import os
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen


def load_env(path: Path = Path(__file__).with_name(".env")) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip("'\""))


load_env()


class LLMError(RuntimeError):
    pass


def available() -> bool:
    key = os.getenv("LLM_API_KEY", "")
    return bool(key) and "ใส่" not in key


def _call(model: str, messages: list[dict], json_mode: bool, max_tokens: int, timeout: int) -> str:
    body = {"model": model, "messages": messages, "temperature": 0, "max_tokens": max_tokens}
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    if model.startswith("qwen"):
        body["chat_template_kwargs"] = {"enable_thinking": False}  # ตอบตรง ไม่ต้องคิดยาว
    request = Request(
        os.getenv("LLM_BASE_URL", "https://llm.wu.ac.th/v1").rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {os.getenv('LLM_API_KEY', '')}", "Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=timeout) as response:
        return json.load(response)["choices"][0]["message"]["content"] or ""


def chat(messages: list[dict], *, json_mode: bool = False, max_tokens: int = 600, timeout: int = 60) -> str:
    """ลองโมเดลหลัก (LLM_MODEL) ก่อน ถ้าล้มเหลวลองโมเดลสำรอง (LLM_FALLBACK_MODEL)"""
    if not available():
        raise LLMError("ยังไม่ได้ตั้ง LLM_API_KEY ใน .env")
    models = [m for m in (os.getenv("LLM_MODEL", "qwen4-35b"), os.getenv("LLM_FALLBACK_MODEL", "glm-4.7-flash")) if m]
    last: Exception | None = None
    for model in models:
        try:
            return _call(model, messages, json_mode, max_tokens, timeout)
        except (URLError, OSError, KeyError, IndexError, ValueError) as error:
            last = error
    raise LLMError(f"เรียก LLM ไม่สำเร็จ: {last}")


def chat_json(messages: list[dict], **kwargs) -> dict:
    text = chat(messages, json_mode=True, **kwargs).strip()
    if text.startswith("```"):
        text = text.strip("`").removeprefix("json").strip()
    try:
        data = json.loads(text)
    except ValueError as error:
        raise LLMError("LLM ตอบกลับมาไม่ใช่ JSON") from error
    if not isinstance(data, dict):
        raise LLMError("LLM ตอบกลับมาไม่ใช่ JSON object")
    return data


if __name__ == "__main__":
    print("model:", os.getenv("LLM_MODEL"), "| url:", os.getenv("LLM_BASE_URL"))
    print(chat([{"role": "user", "content": "สวัสดี ตอบสั้นๆ หนึ่งประโยค"}], max_tokens=100))
