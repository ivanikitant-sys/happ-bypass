import urllib.request
import base64
import re
from urllib.parse import urlparse, parse_qs

# Полные и рабочие ссылки на открытые базы конфигураций под РФ
SOURCES = [
    "https://githubusercontent.com",
    "https://githubusercontent.com",
    "https://githubusercontent.com",
    "https://githubusercontent.com"
]

# Разрешенные российские и базовые домены (SNI) для обхода белых списков
PRIORITY_SNI = [
    "yandex", "ya.ru", "vk.com", "vk.ru", "mail.ru", "sber", 
    "gosuslugi", "ozon", "wildberries", "avito", "tinkoff", 
    "tbank", "ok.ru", "dzen", "rutube", "kinopoisk", "2gis", "rzd"
]

def main():
    whitelist_links = []
    other_reality_links = []
    seen = set()

    for url in SOURCES:
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=20) as resp:
                text = resp.read().decode('utf-8', errors='ignore').strip()
                
                # Если источник в Base64 — декодируем
                if "vless://" not in text:
                    try:
                        text = base64.b64decode(text).decode('utf-8', errors='ignore')
                    except Exception:
                        pass

                for line in text.splitlines():
                    line = line.strip()
                    if not line.startswith("vless://"):
                        continue
                    
                    # Убираем дубликаты по базовой части ссылки
                    base_part = line.split("#")[0]
                    if base_part in seen:
                        continue
                    seen.add(base_part)

                    try:
                        parsed = urlparse(line)
                        params = parse_qs(parsed.query)
                        security = params.get("security", [""])[0].lower()
                        sni = params.get("sni", [""])[0].lower()

                        if any(kw in sni for kw in PRIORITY_SNI):
                            whitelist_links.append(f"{base_part}#RU-WhiteList-{sni[:12]}")
                        elif security == "reality":
                            other_reality_links.append(f"{base_part}#Reality-{sni[:12] or 'Node'}")
                    except Exception:
                        continue
        except Exception as e:
            print(f"Не удалось загрузить {url}: {e}")

    # Собираем итоговый список: сначала до 40 ключей под белые списки, затем до 20 обычных Reality
    final_links = whitelist_links[:40] + other_reality_links[:20]

    if not final_links:
        print("ВНИМАНИЕ: Ссылки не найдены ни в одном источнике!")
        return

    # Записываем открытым текстом построчно — Happ читает этот формат без ошибки 39
    with open("sub.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(final_links))
    
    print(f"Успешно сохранено: {len(whitelist_links[:40])} для белых списков и {len(other_reality_links[:20])} резервных.")

if __name__ == "__main__":
    main()
