import json, time, random
from playwright.sync_api import sync_playwright
from lxml import html
from urllib.parse import urljoin


url = ''
cont_path = '//*[@id="students"]/tbody'
path_path = ''
ind_name = ''
urls = []


def main():
    input('start')
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=False, args=['--disable-blink-features=AutomationControlled'])
        context = browser.new_context(user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 YaBrowser/24.1.0.0 Safari/537.36',
    viewport={'width': 1920, 'height': 1080},
    locale='ru-RU', storage_state="auth_state.json")
        context.add_init_script("""Object.defineProperty(navigator, 'webdriver', {get: () => undefined});""")
        page = context.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=1800000)
        num = int(input())
        html1 = page.content()
        html1 = html.fromstring(html1)
        
        for u in range(len(html1.xpath(cont_path)[0])):
            a = html1.xpath(f'//*[@id="students"]/tbody/tr[{u}]/td[{num}]/div/a/@href')
            if a == []:
                a = html1.xpath(f'//*[@id="students"]/tbody/tr[{u}]/td[{num}]//a/@href')
            if a != []:
                a = a[0]
                time.sleep(random.uniform(1, 3))
                page.goto(urljoin(url, a), wait_until="domcontentloaded")
                result = page.evaluate(
                    """async (value) => {
                        const p = location.pathname.split("/").filter(Boolean);
                        const i = p.indexOf("Trainings");
                        const student = new URLSearchParams(location.search).get("student");
                        if (i < 0 || !student) return {url: location.href, error: "no_ids"};
                        const training = p[i + 1], lesson = p[i + 3], exercise = p[i + 5];
                        const h = {"X-Requested-With": "XMLHttpRequest"};
                        const sessions = await (await fetch(`/api/instructors/trainings/${training}/lessons/${lesson}/exercises/${exercise}/students/${student}/sessions/old`, {headers: {...h, "x-node": "main"}})).json();
                        if (!sessions.length) return {url: location.href, error: "no_sessions"};
                        const session = sessions[0].id;
                        const questions = await (await fetch(`/api/instructors/trainings/${training}/exercises/${exercise}/results?student=${student}&session=${session}`, {headers: h})).json();
                        const out = [];
                        for (const q of questions) {
                            const fd = new FormData();
                            fd.append("value", String(value));
                            fd.append("notes", "undefined");
                            const r = await fetch(`/api/instructors/trainings/${training}/exercises/${exercise}/questions/${q.id}/sessions/${session}/result`, {method: "POST", credentials: "include", headers: h, body: fd});
                            out.push({question: q.id, status: r.status});
                        }
                        const ap = await fetch(`/api/instructors/trainings/${training}/exercises/${exercise}/sessions/${session}/approve`, {method: "POST", credentials: "include", headers: {...h, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, body: "notes="});
                        return {url: location.href, session, out, approve: ap.status};
                    }""",
                    1,
                )
                if result.get("error"):
                    print(f"{result['url']}: {result['error']}")
                else:
                    for item in result["out"]:
                        print(f"{result['url']} | {item['question']}: HTTP {item['status']}")
                    print(f"{result['url']} | approve: HTTP {result['approve']}")
                time.sleep(random.uniform(1, 3))

    print("Всё ОК")


"""





"""

with open("settings.json", "r", encoding="utf-8") as f:
    f = json.load(f)
    url = f["url"]
    cont_path = f["cont_path"]
    ind_name = f["ind_name"]

"""





"""

if __name__ == '__main__':
    #try:
    main()
    #except:
    #    print("Где то ошибка")
