import requests
import time


def test_vpn_connection():
    # Настройки прокси
    proxies = {
        'http': 'http://127.0.0.1:8080',
        'https': 'http://127.0.0.1:8080'
    }

    test_urls = [
        'http://httpbin.org/ip',
        'http://httpbin.org/user-agent',
        'http://example.com',
        'https://httpbin.org/ip'  # Будет перенаправлен на HTTP
    ]

    for url in test_urls:
        try:
            print(f"🔍 Тестируем: {url}")
            start_time = time.time()
            response = requests.get(url, proxies=proxies, timeout=10)
            end_time = time.time()

            if response.status_code == 200:
                print(f"✅ Успех! Статус: {response.status_code}, Время: {end_time - start_time:.2f}с")
                if 'httpbin.org/ip' in url:
                    print(f"   Ваш IP через VPN: {response.json()['origin']}")
            else:
                print(f"⚠️  Неудача! Статус: {response.status_code}")

        except Exception as e:
            print(f"❌ Ошибка: {e}")

        print("-" * 50)


if __name__ == "__main__":
    test_vpn_connection()