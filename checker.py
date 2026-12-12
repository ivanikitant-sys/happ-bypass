import urllib.request
import base64
from urllib.parse import urlparse, parse_qs

# Собираем точный адрес без риска обрезания:
# https://githubusercontent.com
HOST = "".join(["https://", "raw.", "githubusercontent", ".com/"])
PATH = "igareck/vpn-configs-for-russia/main/WHITE-CIDR-RU-all.txt"
TARGET_URL = HOST + PATH

# Поддерживаемые приложением Happ протоколы
ALLOWED_PROTOCOLS = ("vless://", "trojan://", "vmess://", "ss://", "hy2://", "hysteria2://")

def main():
    print(f"Загружаю базу белых списков IP: {TARGET_URL}")
    
    try:
        req = urllib.request.Request(TARGET_URL, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=25) as resp:
            raw_text = resp.read().decode('utf-8', errors='ignore').strip()
    except Exception as e:
        print(f"Критическая ошибка загрузки файла: {e}")
        return

    # Если файл закодирован в Base64 — аккуратно декодируем
    if not any(proto in raw_text for proto in ALLOWED_PROTOCOLS):
        try:
            # Добавляем выравнивание '=' если нужно
            padded = raw_text + "=" * ((4 - len(raw_text) % 4) % 4)
            raw_text = base64.b64decode(padded).decode('utf-8', errors='ignore')
        except Exception as e:
            print(f"Ошибка декодирования Base64: {e}")

    clean_links = []
    seen_configs = set()

    for line in raw_text.splitlines():
        line = line.strip()
        if not line or not line.startswith(ALLOWED_PROTOCOLS):
            continue

        # Отделяем конфигурацию от старого названия после '#'
        parts = line.split("#", 1)
        config_body = parts[0].strip()

        if not config_body or config_body in seen_configs:
            continue
        seen_configs.add(config_body)

        # Пытаемся извлечь SNI или хост для понятного имени в Happ
        label = "CIDR-RU"
        try:
            parsed = urlparse(config_body)
            params = parse_qs(parsed.query)
            sni = params.get("sni", [""])[0]
            if sni:
                label = f"CIDR-{sni[:15]}"
            elif parsed.hostname:
                label = f"CIDR-{parsed.hostname[:15]}"
        except Exception:
            pass

        clean_links.append(f"{config_body}#{label}")

    if not clean_links:
        print("ВНИМАНИЕ: В источнике не найдено ни одной валидной ссылки!")
        return

    # Берем первые 60 уникальных серверов (оптимально для быстрого теста в Happ)
    final_list = clean_links[:60]

    # Записываем открытым текстом построчно
    with open("sub.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(final_list))

    print(f"УСПЕХ! Сохранено {len(final_list)} уникальных серверов из WHITE-CIDR-RU.")

if __name__ == "__main__":
    main()
