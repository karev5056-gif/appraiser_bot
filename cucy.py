import json, os, time
from playwright.sync_api import sync_playwright

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "auth_state.json")

def load_state(path):
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            txt = f.read().strip()
        return json.loads(txt) if txt else {}
    except (json.JSONDecodeError, OSError) as e:
        print(f"⚠ {path}: {e} — начинаю с чистого состояния")
        return {}

old = load_state(FILE)

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=r"C:/Program Files/Yandex/YandexBrowser/Application/browser.exe",
        headless=False,
    )
    context = browser.new_context(storage_state=FILE if old else None)
    context.new_page().goto("https://learn.unionepro.ru/Instructors/Trainings/0f1ed5c2-fdd9-4427-4ada-08dede5e4144/ProgressLightweight?work=20,30&back=%2FInstructors%2FTrainings%2F0f1ed5c2-fdd9-4427-4ada-08dede5e4144%3Fback%3D%252FInstructors%252FSets%252F3e93115a-ea8b-4509-3953-08dee0bf420b%253Fback%253D%25252FInstructors%25252FSets%25252F0845171f-2919-49b1-a78a-08dee0bd0c1f%25253Fback%25253D%2525252FInstructors", wait_until="domcontentloaded")
    input("Войди в аккаунт и нажми Enter...")

    new = context.storage_state()
    cookies = {(c["name"], c["domain"], c["path"]): c for c in old.get("cookies", [])}
    cookies.update({(c["name"], c["domain"], c["path"]): c for c in new["cookies"]})
    new["cookies"] = [
        c for c in cookies.values()
        if c.get("expires", -1) in (-1, None) or c["expires"] > time.time()
    ]
    origins = {o["origin"]: o for o in old.get("origins", [])}
    origins.update({o["origin"]: o for o in new["origins"]})
    new["origins"] = list(origins.values())

    with open(FILE, "w", encoding="utf-8") as f:
        json.dump(new, f, ensure_ascii=False, indent=2)
    print(f"✓ saved {FILE}")
    browser.close()