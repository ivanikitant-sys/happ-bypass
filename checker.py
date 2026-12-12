import urllib.request
import base64
from urllib.parse import urlparse, parse_qs

# Собираем точный адрес https://githubusercontent.com
DOMAIN = "".join(["https://", "raw.", "githubusercontent", ".com/"])

# Расширенный список проверенных источников под РФ
SOURCES = [
    DOMAIN + "igareck/vpn-configs-for-russia/main/Vless-Reality-White-Lists-Rus-Mobile.txt",
    DOMAIN + "igareck/vpn-configs-for-russia/main/WHITE-CIDR-RU-all.txt",
    DOMAIN + "igareck/vpn-configs-for-russia/main/BLACK_VLESS_RUS_mobile.txt",
    DOMAIN + "barry-far/V2ray-Config/main/Sub1.txt",
    DOMAIN + "Epodonios/v2ray-configs/main/Splitted-By-Protocol/vless.txt",
    DOMAIN + "yebekhe/TVC/main/subscriptions/xray/normal/vless"
]

# Высший приоритет: домены из жестких белых списков РФ
TIER1_SNI = [
    "yandex", "ya.ru", "vk.com", "vk.ru", "mail.ru", "sber", 
    "gosuslugi", "tinkoff", "tbank", "ozon", "wildberries", 
    "avito", "ok.ru", "dzen", "rutube", "kinopoisk", "2gis"
]

# Второй приоритет: крупные облачные и системные домены
TIER2_SNI = [
    "microsoft", "apple", "cloudflare", "samsung", "google", "yahoo", "bing"
]

def is_valid_host(host):
    if not host or host in ("127.0.0.1", "0.0.0.0", "localhost"):
        return False
    return True

def main():
    tier1_links = []
    tier2_links = []
    tier3_links = []
    seen = set()

    for url in SOURCES:
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=15) as resp:
                text = resp.read().decode('utf-8', errors='ignore').strip()
                
                if "vless://" not in text:
                    try:
                        text = base64.b64decode(text).decode('utf-8', errors='ignore')
                    except Exception:
                        pass

                for line in text.splitlines():
                    line = line.strip()
                    if not line.startswith("vless://"):
                        continue
                    
                    base_part = line.split("#")[0]
                    if base_part in seen:
                        continue
                    seen.add(base_part)

                    try:
                        parsed = urlparse(line)
                        if not is_valid_host(parsed.hostname):
                            continue

                        params = parse_qs(parsed.query)
                        security = params.get("security", [""])[0].lower()
                        sni = params.get("sni", [""])[0].lower()

                        if any(kw in sni for kw in TIER1_SNI):
                            tier1_links.append(f"{base_part}#1-RU-WhiteList-{sni[:12]}")
                        elif any(kw in sni for kw in TIER2_SNI) and security == "reality":
                            tier2_links.append(f"{base_part}#2-Global-Reality-{sni[:12]}")
                        elif security == "reality":
                            tier3_links.append(f"{base_part}#3-Reality-{sni[:12] or 'Node'}")
                    except Exception:
                        continue
        except Exception as e:
            print(f"Источник недоступен {url}: {e}")

    # Собираем итоговый топ-70: 40 лучших для белых списков + 15 глобальных + 15 резервных
    final_links = tier1_links[:40] + tier2_links[:15] + tier3_links[:15]

    if not final_links:
        print("ОШИБКА: Ссылки не найдены!")
        return

    with open("sub.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(final_links))
    
    print(f"Готово! 1-й приоритет (RU): {len(tier1_links[:40])}, 2-й: {len(tier2_links[:15])}, 3-й: {len(tier3_links[:15])}")

if __name__ == "__main__":
    main()
