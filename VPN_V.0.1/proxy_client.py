import socket
import hashlib
import os
import logging
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class VPNProxyHandler(BaseHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        self.vpn_client = kwargs.pop('vpn_client')
        super().__init__(*args, **kwargs)

    def do_GET(self):
        """Обработка GET запросов"""
        self._handle_request('GET')

    def do_POST(self):
        """Обработка POST запросов"""
        self._handle_request('POST')

    def do_PUT(self):
        """Обработка PUT запросов"""
        self._handle_request('PUT')

    def do_DELETE(self):
        """Обработка DELETE запросов"""
        self._handle_request('DELETE')

    def _handle_request(self, method):
        """Общая обработка HTTP запросов"""
        try:
            # Формируем полный URL
            if self.path.startswith('http'):
                url = self.path
            else:
                url = f"http://{self.headers.get('Host', 'example.com')}{self.path}"

            # Формируем HTTP запрос
            request_lines = [f"{method} {url} HTTP/1.1"]

            # Добавляем заголовки
            for key, value in self.headers.items():
                request_lines.append(f"{key}: {value}")

            request_lines.append("")  # Пустая строка перед телом
            request_text = "\r\n".join(request_lines)

            # Добавляем тело для POST/PUT
            if method in ['POST', 'PUT']:
                content_length = int(self.headers.get('Content-Length', 0))
                if content_length > 0:
                    body = self.rfile.read(content_length)
                    request_text += "\r\n" + body.decode('utf-8')

            logger.info(f"📨 Прокси запрос: {method} {url}")

            # Отправляем запрос через VPN
            response_data = self.vpn_client.send_web_request(request_text.encode('utf-8'))

            # Отправляем ответ браузеру
            self.wfile.write(response_data)

            logger.info(f"✅ Ответ отправлен в браузер")

        except Exception as e:
            logger.error(f"❌ Ошибка обработки прокси запроса: {e}")
            self.send_error(500, f"Proxy Error: {e}")

    def log_message(self, format, *args):
        """Переопределяем логирование встроенного HTTP сервера"""
        logger.info(f"🌐 {format % args}")


class WebVPNClient:
    def __init__(self, server_host='127.0.0.1', server_port=5555, proxy_port=8080):
        self.server_host = server_host
        self.server_port = server_port
        self.proxy_port = proxy_port
        self.key = hashlib.sha256(b'secure_vpn_password_123').digest()
        logger.info("🔒 Web VPN Client инициализирован")

    def encrypt(self, data):
        """Шифрование данных"""
        iv = os.urandom(16)
        cipher = Cipher(algorithms.AES(self.key), modes.GCM(iv))
        encryptor = cipher.encryptor()
        encrypted = encryptor.update(data) + encryptor.finalize()
        return iv + encryptor.tag + encrypted

    def decrypt(self, data):
        """Дешифрование данных"""
        iv, tag, encrypted = data[:16], data[16:32], data[32:]
        cipher = Cipher(algorithms.AES(self.key), modes.GCM(iv, tag))
        decryptor = cipher.decryptor()
        return decryptor.update(encrypted) + decryptor.finalize()

    def send_web_request(self, request_data):
        """Отправка web запроса через VPN"""
        try:
            # Создаем соединение с VPN сервером
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(30)
            sock.connect((self.server_host, self.server_port))

            # Шифруем и отправляем запрос
            encrypted_request = self.encrypt(request_data)
            sock.send(encrypted_request)

            # Получаем и дешифруем ответ
            encrypted_response = sock.recv(65536)  # Больший буфер для web страниц
            decrypted_response = self.decrypt(encrypted_response)

            sock.close()
            return decrypted_response

        except Exception as e:
            logger.error(f"❌ Ошибка отправки web запроса: {e}")
            return f"HTTP/1.1 500 Proxy Error\r\n\r\nError: {e}".encode()

    def start_proxy(self):
        """Запуск локального прокси-сервера"""

        def handler(*args):
            VPNProxyHandler(*args, vpn_client=self)

        proxy_server = HTTPServer(('127.0.0.1', self.proxy_port), handler)

        logger.info(f"🌐 Локальный прокси запущен на http://127.0.0.1:{self.proxy_port}")
        logger.info("⚙️ Настройте браузер на использование этого прокси")
        logger.info("🛑 Для остановки нажмите Ctrl+C")

        try:
            proxy_server.serve_forever()
        except KeyboardInterrupt:
            logger.info("🛑 Прокси сервер остановлен")
        finally:
            proxy_server.server_close()


if __name__ == "__main__":
    client = WebVPNClient()
    client.start_proxy()