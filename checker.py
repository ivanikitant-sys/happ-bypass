import urllib.request
import base64
import socket
import re
from urllib.parse import urlparse, parse_qs
from concurrent.futures import ThreadPoolExecutor

# Рабочие открытые источники
SOURCES = [
    "https://githubusercontent.com",
    "https://githubusercontent.com",
    "https://githubusercontent.com",
    "https://githubusercontent.com"
]

PRIORITY_SNI = ["yandex", "vk.com", "mail.ru", "sber", "gosuslugi", "microsoft", "apple", "cloudflare", "google"]

def check_tcp(link):
    try:
        parsed = urlparse(link)
        host = parsed.hostname
        port = parsed.port or 443
        params = parse_qs(parsed.query)
        sni = params.get("sni", [""])[0].lower()

        with socket.create_connection((host, port), timeout=2):
            is_priority = any(kw in sni for kw in PRIORITY_SNI)
            tag = f"RU-WhiteList-{sni[:10]}" if is_priority else f"VLESS-{sni[:10] or 'Node'}"
            clean_link = re.sub(r'#.*$', '', link) + f"#{tag}"
            return (0 if is_priority else 1, clean_link)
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
            print(f"Ошибка {url}: {e}")

    working = []
    with ThreadPoolExecutor(max_workers=40) as executor:
        for res in executor.map(check_tcp, list(raw_links)[:1000]):
            if res:
                working.append(res)
            if len(working) >= 50:
                break

    # Сортируем: сначала серверы с белыми списками, потом остальные
    working.sort(key=lambda x: x[0])
    final_links = [x[1] for x in working]

    if not final_links:
        print("Серверы не найдены!")
        return

    header = "#profile-title: Auto-VPN-RU\n#profile-update-interval: 3\n"
    payload = header + "\n".join(final_links)
    encoded = base64.b64encode(payload.encode('utf-8')).decode('utf-8')

    with open("sub.txt", "w", encoding="utf-8") as f:
        f.write(encoded)
    print(f"Сохранено серверов: {len(final_links)}")

if __name__ == "__main__":
    main()
