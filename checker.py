import urllib.request
import base64
import socket
import re
from urllib.parse import urlparse, parse_qs
from concurrent.futures import ThreadPoolExecutor

# Открытые базы конфигураций для РФ
SOURCES = [
    "https://githubusercontent.com",
    "https://githubusercontent.com",
    "https://githubusercontent.com",
    "https://githubusercontent.com"
]

# Разрешенные SNI (маскировка под белые списки)
ALLOWED_SNI_KEYWORDS = [
    "yandex", "vk.com", "mail.ru", "sber", "gosuslugi", 
    "ozon", "wildberries", "avito", "tinkoff", "microsoft", 
    "apple", "cloudflare", "samsung", "google", "ok.ru", "dzen"
]

def check_tcp(link):
    try:
        parsed = urlparse(link)
        host = parsed.hostname
        port = parsed.port or 443
        params = parse_qs(parsed.query)
        
        # Проверяем наличие Reality и подходящего SNI
        if params.get("security", [""])[0] != "reality":
            return None
            
        sni = params.get("sni", [""])[0].lower()
        if not any(kw in sni for kw in ALLOWED_SNI_KEYWORDS):
            return None

        # Проверяем доступность порта сервера (таймаут 2 сек)
        with socket.create_connection((host, port), timeout=2):
            clean_link = re.sub(r'#.*$', '', link) + f"#Bypass-{sni[:12]}"
            return clean_link
    except Exception:
        return None

def main():
    raw_links = set()
    for url in SOURCES:
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=15) as resp:
                text = resp.read().decode('utf-8', errors='ignore')
                if "vless://" not in text:
                    try:
                        text = base64.b64decode(text).decode('utf-8', errors='ignore')
                    except Exception:
                        pass
                for line in text.splitlines():
                    line = line.strip()
                    if line.startswith("vless://"):
                        raw_links.add(line)
        except Exception as e:
            print(f"Ошибка источника {url}: {e}")

    print(f"Найдено сырых ссылок: {len(raw_links)}. Начинаю проверку...")

    # Многопоточная проверка серверов
    working_links = []
    with ThreadPoolExecutor(max_workers=40) as executor:
        results = executor.map(check_tcp, list(raw_links)[:1500])
        for res in results:
            if res:
                working_links.append(res)
            if len(working_links) >= 40: # Берем 40 лучших живых серверов
                break

    # Формируем профиль для Happ
    header = (
        "#profile-title: RU-WhiteList-Auto\n"
        "#profile-update-interval: 3\n"
        "#support-url: https://github.com"
    )
    final_payload = header + "\n".join(working_links)
    encoded = base64.b64encode(final_payload.encode('utf-8')).decode('utf-8')

    with open("sub.txt", "w", encoding="utf-8") as f:
        f.write(encoded)
    print(f"Готово! Живых серверов сохранено: {len(working_links)}")

if __name__ == "__main__":
    main()
