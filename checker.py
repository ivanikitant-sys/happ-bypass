import urllib.request
import base64
from urllib.parse import urlparse, parse_qs

HOST = "".join(["https://", "raw.", "githubusercontent", ".com/"])

# 5 открытых источников с конфигурациями под РФ и мобильные сети
SOURCES = [
    ("CIDR", HOST + "igareck/vpn-configs-for-russia/main/WHITE-CIDR-RU-all.txt"),
    ("SNI-Mob", HOST + "igareck/vpn-configs-for-russia/main/Vless-Reality-White-Lists-Rus-Mobile.txt"),
    ("SNI-All", HOST + "igareck/vpn-configs-for-russia/main/WHITE-SNI-RU-all.txt"),
    ("RUS-Mob", HOST + "igareck/vpn-configs-for-russia/main/BLACK_VLESS_RUS_mobile.txt"),
    ("Barry", HOST + "barry-far/V2ray-Config/main/Sub1.txt")
]

ALLOWED_PROTOCOLS = ("vless://", "trojan://", "vmess://", "ss://", "hy2://", "hysteria2://")

def main():
    clean_links = []
    seen_configs = set()

    for prefix, url in SOURCES:
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=20) as resp:
                raw_text = resp.read().decode('utf-8', errors='ignore').strip()

            if not any(proto in raw_text for proto in ALLOWED_PROTOCOLS):
                try:
                    padded = raw_text + "=" * ((4 - len(raw_text) % 4) % 4)
                    raw_text = base64.b64decode(padded).decode('utf-8', errors='ignore')
                except Exception:
                    pass

            count_before = len(clean_links)
            for line in raw_text.splitlines():
                line = line.strip()
                if not line or not line.startswith(ALLOWED_PROTOCOLS):
                    continue

                config_body = line.split("#", 1)[0].strip()
                if not config_body or config_body in seen_configs:
                    continue
                seen_configs.add(config_body)

                label = prefix
                try:
                    parsed = urlparse(config_body)
                    params = parse_qs(parsed.query)
                    sni = params.get("sni", [""])[0]
                    if sni:
                        label = f"{prefix}-{sni[:14]}"
                except Exception:
                    pass

                clean_links.append(f"{config_body}#{label}")
            print(f"Источник {prefix}: добавлено {len(clean_links) - count_before} шт.")
        except Exception as e:
            print(f"Ошибка источника {prefix}: {e}")

    if not clean_links:
        print("Ссылки не найдены!")
        return

    # Берем первые 150 уникальных серверов (сначала самые важные из белых списков)
    final_list = clean_links[:150]
    with open("sub.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(final_list))

    print(f"ИТОГО сохранено {len(final_list)} серверов.")

if __name__ == "__main__":
    main()
