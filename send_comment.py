#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Отправка ОДНОГО комментария на Rutube.

Запрос полностью повторяет тот, что был в requests.jsonl (строка 345):
    POST https://rutube.ru/api/comments/video/<id>/?mention=false&client=wdp
    Content-Type: application/json
    {"text": "..."}

По умолчанию работает в режиме dry-run и НИЧЕГО не отправляет.
Чтобы реально отправить, добавь флаг --send.

Примеры:
    py send_comment.py --text "привет"                  # показать, что будет отправлено
    py send_comment.py --text "привет" --send           # отправить через requests
    py send_comment.py --text "привет" --send --mode browser
    py send_comment.py --text "привет" --send --bearer  # + Authorization: Bearer <jwt>
"""

import argparse
import json
import sys
from pathlib import Path

VIDEO_ID = "9b7b024a56c356a8745b2bced17c1dfc"
API_URL = "https://rutube.ru/api/comments/video/{video}/?mention=false&client=wdp"
PAGE_URL = "https://rutube.ru/video/{video}/"
STATE_FILE = Path(__file__).with_name("auth_state.json")
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 YaBrowser/24.1.0.0 Safari/537.36"
)


def load_cookies(path: Path) -> dict:
    """Достаёт из storage_state только cookies, относящиеся к rutube.ru."""
    data = json.loads(path.read_text(encoding="utf-8"))
    cookies = {}
    for c in data.get("cookies", []):
        domain = c.get("domain", "")
        if domain == "rutube.ru" or domain.endswith(".rutube.ru"):
            cookies[c["name"]] = c["value"]
    return cookies


def build_headers(cookies: dict, video: str, bearer: bool) -> dict:
    csrf = cookies.get("csrftoken", "")
    headers = {
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "ru-RU,ru;q=0.9,en;q=0.8",
        "Content-Type": "application/json",
        "Origin": "https://rutube.ru",
        "Referer": PAGE_URL.format(video=video),
        "User-Agent": UA,
        "X-CSRFToken": csrf,
    }
    if bearer and cookies.get("jwt"):
        headers["Authorization"] = "Bearer " + cookies["jwt"]
    return headers


def mask(value: str, keep: int = 6) -> str:
    if len(value) <= keep:
        return "*" * len(value)
    return value[:keep] + "..." + f"({len(value)} символов)"


def print_dry_run(url: str, headers: dict, cookies: dict, text: str) -> None:
    print("DRY-RUN, ничего не отправлено.\n")
    print("POST", url)
    print("\nЗаголовки:")
    for k, v in headers.items():
        if k.lower() in ("x-csrftoken", "authorization"):
            print(f"  {k}: {mask(v)}")
        else:
            print(f"  {k}: {v}")
    print("\nCookies (имена):", ", ".join(sorted(cookies)))
    print("\nТело:", json.dumps({"text": text}, ensure_ascii=False))
    print("\nЧтобы отправить по-настоящему, добавь --send")


def send_http(url: str, headers: dict, cookies: dict, text: str) -> int:
    import requests

    resp = requests.post(url, json={"text": text}, headers=headers,
                         cookies=cookies, timeout=30)
    print("HTTP", resp.status_code)
    print(resp.text[:2000])
    if resp.status_code in (200, 201):
        print("\nOK: комментарий отправлен.")
        return 0
    if resp.status_code == 401:
        print("\n401: не авторизован. Обнови auth_state.json (перелогинься) "
              "или попробуй --bearer.")
    elif resp.status_code == 403:
        print("\n403: скорее всего CSRF/anti-bot. Проверь, что cookie csrftoken "
              "свежий и заголовок X-CSRFToken совпадает с ним.")
    elif resp.status_code == 429:
        print("\n429: rate limit, подожди.")
    return 1


def send_browser(url: str, text: str) -> int:
    """Отправка из контекста страницы: cookies, CSRF и Origin подставляются сами."""
    from playwright.sync_api import sync_playwright

    js = """
    async (text) => {
      const csrf = (document.cookie.match(/(?:^|; )csrftoken=([^;]+)/) || [])[1] || '';
      const r = await fetch('/api/comments/video/__VIDEO__/?mention=false&client=wdp', {
        method: 'POST',
        headers: {'Content-Type': 'application/json', 'X-CSRFToken': csrf},
        credentials: 'include',
        body: JSON.stringify({ text })
      });
      return { status: r.status, body: await r.text() };
    }
    """.replace("__VIDEO__", VIDEO_ID)

    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(channel="msedge", headless=False,
                                        args=["--disable-blink-features=AutomationControlled"])
        except Exception:
            browser = p.chromium.launch(headless=False,
                                        args=["--disable-blink-features=AutomationControlled"])
        context = browser.new_context(storage_state=str(STATE_FILE),
                                      user_agent=UA, locale="ru-RU",
                                      viewport={"width": 1920, "height": 1080})
        context.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined});"
        )
        page = context.new_page()
        page.goto(PAGE_URL.format(video=VIDEO_ID), wait_until="domcontentloaded",
                  timeout=60000)
        result = page.evaluate(js, text)
        print("HTTP", result["status"])
        print(result["body"][:2000])
        context.close()
        browser.close()
        if result["status"] in (200, 201):
            print("\nOK: комментарий отправлен.")
            return 0
        return 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Отправить один комментарий на Rutube")
    parser.add_argument("--text", required=True, help="текст комментария")
    parser.add_argument("--video", default=VIDEO_ID, help="id видео (32 hex-символа)")
    parser.add_argument("--state", default=str(STATE_FILE), help="путь к auth_state.json")
    parser.add_argument("--mode", choices=("http", "browser"), default="http",
                        help="http = requests, browser = fetch из окна браузера")
    parser.add_argument("--bearer", action="store_true",
                        help="дополнительно отправить Authorization: Bearer <jwt>")
    parser.add_argument("--send", action="store_true",
                        help="реально отправить (без флага — dry-run)")
    args = parser.parse_args()

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    state_path = Path(args.state)
    if not state_path.exists():
        print(f"Нет файла {state_path}")
        return 1

    url = API_URL.format(video=args.video)
    cookies = load_cookies(state_path)
    headers = build_headers(cookies, args.video, args.bearer)

    if not args.send:
        print_dry_run(url, headers, cookies, args.text)
        return 0

    if not cookies.get("jwt"):
        print("В auth_state.json нет cookie jwt — запрос почти наверняка вернёт 401.")
    if not cookies.get("csrftoken"):
        print("В auth_state.json нет cookie csrftoken — POST может вернуть 403.")

    if args.mode == "browser":
        return send_browser(url, args.text)
    return send_http(url, headers, cookies, args.text)


if __name__ == "__main__":
    raise SystemExit(main())
