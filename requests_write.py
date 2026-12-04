import json
import os
from playwright.sync_api import sync_playwright

START_URL = "https://learn.unionepro.ru/Instructors/Trainings/0f1ed5c2-fdd9-4427-4ada-08dede5e4144/ProgressLightweight?work=20,30&back=%2FInstructors%2FTrainings%2F0f1ed5c2-fdd9-4427-4ada-08dede5e4144%3Fback%3D%252FInstructors%252FSets%252F3e93115a-ea8b-4509-3953-08dee0bf420b%253Fback%253D%25252FInstructors%25252FSets%25252F0845171f-2919-49b1-a78a-08dee0bd0c1f%25253Fback%25253D%2525252FInstructors"
STATE_FILE = "auth_state.json"
REQ_FILE = "requests.jsonl"

req_fh = open(REQ_FILE, "a", encoding="utf-8")   # "a" — дописывать, не затирать

def on_request(request):
    entry = {
        "method": request.method,
        "url": request.url,
        "resource_type": request.resource_type,
        "post_data": None,
    }
    if request.post_data:
        try:
            entry["post_data"] = json.loads(request.post_data)
        except Exception:
            entry["post_data"] = request.post_data
    req_fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    req_fh.flush()                                 # сразу на диск
    print(f"[REQ] {request.method} {request.url}")

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=r"C:/Program Files/Yandex/YandexBrowser/Application/browser.exe",
            headless=False,
            args=["--disable-blink-features=AutomationControlled"],
        )
        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 YaBrowser/24.1.0.0 Safari/537.36"
            ),
            viewport={"width": 1920, "height": 1080},
            locale="ru-RU",
            storage_state=STATE_FILE if os.path.exists(STATE_FILE) else None,
        )
        context.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined});"
        )
        page = context.new_page()
        page.on("request", on_request)

        print(f"Открываю {START_URL} ...")
        page.goto(START_URL, wait_until="domcontentloaded", timeout=60000)
        print("Действуй в браузере. По завершении нажми Enter в консоли.")
        input()

        context.storage_state(path=STATE_FILE)
        context.close()
        browser.close()

    req_fh.close()
    print(f"Запросы сохранены в {REQ_FILE}")

if __name__ == "__main__":
    main()
