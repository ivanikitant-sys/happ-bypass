import urllib.request
import base64
from urllib.parse import urlparse, parse_qs

HOST = "".join(["https://", "raw.", "githubusercontent", ".com/"])

# Оба главных мобильных списка под ограничения РФ
SOURCES = [
    HOST + "igareck/vpn-configs-for-russia/main/WHITE-CIDR-RU-all.txt",
    HOST + "igareck/vpn-configs-for-russia/main/Vless-Reality-White-Lists-Rus-Mobile.txt"
]

ALLOWED_PROTOCOLS = ("vless://", "trojan://", "vmess://", "ss://", "hy2://", "hysteria2://")

def main():
    clean_links = []
    seen_configs = set()

    for idx, url in enumerate(SOURCES, 1):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=25) as resp:
                raw_text = resp.read().decode('utf-8', errors='ignore').strip()

            if not any(proto in raw_text for proto in ALLOWED_PROTOCOLS):
                try:
                    padded = raw_text + "=" * ((4 - len(raw_text) % 4) % 4)
                    raw_text = base64.b64decode(padded).decode('utf-8', errors='ignore')
                except Exception:
                    pass

            for line in raw_text.splitlines():
                line = line.strip()
                if not line or not line.startswith(ALLOWED_PROTOCOLS):
                    continue

                config_body = line.split("#", 1)[0].strip()
                if not config_body or config_body in seen_configs:
                    continue
                seen_configs.add(config_body)

                prefix = "CIDR" if idx == 1 else "SNI-Mob"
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
        except Exception as e:
            print(f"Ошибка загрузки {url}: {e}")

    if not clean_links:
        print("Ссылки не найдены!")
        return

    # Сохраняем до 150 серверов, чтобы охватить всю базу
    final_list = clean_links[:150]
    with open("sub.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(final_list))

    print(f"Сохранено {len(final_list)} серверов.")

if __name__ == "__main__":
    main()
