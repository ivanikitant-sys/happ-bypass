import urllib.request
import base64
import socket
import re
from urllib.parse import urlparse, parse_qs
from concurrent.futures import ThreadPoolExecutor

# Специализированные источники под белые списки РФ
SOURCES = [
    "https://githubusercontent.com",
    "https://githubusercontent.com",
    "https://githubusercontent.com"
]

# Строго российские домены из белых списков
RU_WHITELIST_SNI = [
    "yandex", "ya.ru", "vk.com", "vk.ru", "mail.ru", "sber", 
    "gosuslugi", "ozon", "wildberries", "avito", "tinkoff", 
    "tbank", "ok.ru", "dzen", "rutube", "kinopoisk", "2gis", "rzd"
]

def check_tcp(link):
    try:
        parsed = urlparse(link)
        host = parsed.hostname
        port = parsed.port or 443
        params = parse_qs(parsed.query)
        
        if params.get("security", [""])[0] != "reality":
            return None
            
        sni = params.get("sni", [""])[0].lower()
        if not any(kw in sni for kw in RU_WHITELIST_SNI):
            return None

        # Проверяем доступность порта
        with socket.create_connection((host, port), timeout=2):
            clean_link = re.sub(r'#.*$', '', link) + f"#RU-WhiteList-{sni[:12]}"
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

    working = []
    with ThreadPoolExecutor(max_workers=40) as executor:
        for res in executor.map(check_tcp, list(raw_links)[:1500]):
            if res:
                working.append(res)
            if len(working) >= 40:
                break

    # Записываем открытым текстом без лишних символов, чтобы Happ не выдавал ошибку 39
    with open("sub.txt", "w", encoding="utf-8") as f:
        if working:
            f.write("\n".join(working))
        else:
            # Запасной вариант: сохраняем сырые ссылки из списка белых, если TCP-чек не прошел с серверов GitHub
            fallback = [re.sub(r'#.*$', '', l) + "#RU-Raw" for l in list(raw_links)[:30]]
            f.write("\n".join(fallback))

if __name__ == "__main__":
    main()
