import json
import os
import sys
import urllib.request
import urllib.error
from datetime import datetime, timezone

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
TELEGRAM_BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHANNEL_ID = os.getenv("CHANNEL_ID") or "@chess_academy_ir"
MODEL = os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite"

CATEGORIES = [
    "آموزش یک قانون پایه شطرنج با مثال روشن",
    "یک تاکتیک شطرنج مثل چنگال، آچمزی یا حمله دوگانه",
    "معرفی یک گشایش معروف و ایده اصلی آن",
    "یک معمای شطرنج متنی با پاسخ در انتهای همان پست",
    "تحلیل آموزشی یک موقعیت فرضی، بدون ادعای وجود بازی واقعی",
    "یک اشتباه رایج بازیکنان مبتدی و راه جلوگیری از آن",
    "معرفی یک قهرمان شطرنج و یک نکته معتبر درباره سبک بازی او",
    "یک آزمون کوتاه چهارگزینه‌ای همراه پاسخ",
    "یک نکته کاربردی برای بهتر فکر کردن پیش از هر حرکت",
    "مرور کوتاه یک مفهوم مهم شطرنج و جمع‌بندی آن",
]

def request_json(url, payload, headers):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))

def generate_post(topic, date_text):
    prompt = f"""
تو نویسنده و مربی دقیق شطرنج برای کانال فارسی «Chess Academy IR» هستی.
موضوع این پست: {topic}
تاریخ: {date_text}

یک پست مستقل و مفید فارسی بنویس:
- عنوان جذاب و کوتاه با ایموجی مناسب داشته باشد.
- آموزش دقیق، قابل فهم و مناسب سطح مبتدی تا متوسط باشد.
- اگر حرکت شطرنج می‌آوری، از نمادگذاری استاندارد استفاده کن و از ساختن توالی حرکات مشکوک خودداری کن.
- اطلاعات تاریخی یا نقل‌قول تأییدنشده نساز؛ اگر مطمئن نیستی، ادعای قطعی نکن.
- برای معما، صورت سؤال و پاسخ/توضیح را واضح و سازگار بنویس.
- در پایان یک سؤال برای تعامل مخاطب اضافه کن.
- بین ۱۲۰ تا ۲۲۰ کلمه باشد.
- فقط متن نهایی پست را برگردان؛ بدون مقدمه درباره خودت.
"""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
    result = request_json(
        url,
        {"contents": [{"parts": [{"text": prompt}]}],
         "generationConfig": {"temperature": 0.7, "maxOutputTokens": 700}},
        {"Content-Type": "application/json", "x-goog-api-key": GEMINI_API_KEY},
    )
    try:
        text = result["candidates"][0]["content"]["parts"][0]["text"].strip()
    except (KeyError, IndexError, TypeError):
        raise RuntimeError("Gemini پاسخ متنی قابل استفاده برنگرداند: " + json.dumps(result, ensure_ascii=False)[:1200])
    if len(text) < 80:
        raise RuntimeError("متن تولیدشده بیش از حد کوتاه است.")
    return text

def send_to_telegram(text):
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    result = request_json(
        url,
        {"chat_id": CHANNEL_ID, "text": text, "disable_web_page_preview": True},
        {"Content-Type": "application/json"},
    )
    if not result.get("ok"):
        raise RuntimeError("Telegram ارسال را تأیید نکرد: " + json.dumps(result, ensure_ascii=False)[:1000])
    return result

def main():
    now = datetime.now(timezone.utc)
    # The workflow runs at even UTC hours from 00:00 through 18:00.
    slot = now.hour // 2
    topic = CATEGORIES[slot % len(CATEGORIES)]
    date_text = now.strftime("%Y-%m-%d %H:%M UTC")
    post = generate_post(topic, date_text)
    send_to_telegram(post)
    print(f"Posted successfully. Slot={slot + 1}/10, topic={topic}")

if __name__ == "__main__":
    try:
        main()
    except urllib.error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")
        print(f"HTTP error {exc.code}: {details[:2000]}", file=sys.stderr)
        sys.exit(1)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
