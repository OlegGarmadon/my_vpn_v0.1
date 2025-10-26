import socket
import threading
import hashlib
import os
import logging
import requests
from urllib.parse import urlparse
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class WebVPNServer:
    def __init__(self, host='0.0.0.0', port=5555):
        self.host = host
        self.port = port
        self.key = hashlib.sha256(b'secure_vpn_password_123').digest()
        # Отключаем предупреждения SSL для упрощения
        import urllib3
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        logger.info("🌐 Web VPN Server инициализирован")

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

    def handle_web_request(self, request_data):
        """Обработка HTTP/HTTPS запросов к реальным сайтам"""
        try:
            # Парсим HTTP запрос
            request_text = request_data.decode('utf-8', errors='ignore')
            lines = request_text.split('\r\n')

            if not lines or not lines[0]:
                return b"HTTP/1.1 400 Bad Request\r\n\r\n"

            # Извлекаем метод, URL и версию
            request_line = lines[0]
            parts = request_line.split(' ')
            if len(parts) < 3:
                return b"HTTP/1.1 400 Bad Request\r\n\r\n"

            method, url, version = parts[0], parts[1], parts[2]

            # Определяем полный URL
            if url.startswith('http'):
                full_url = url
            else:
                # Для относительных URL используем Host заголовок
                host = None
                for line in lines[1:]:
                    if line.lower().startswith('host:'):
                        host = line.split(':', 1)[1].strip()
                        break

                if host:
                    # Определяем протокол по порту или используем HTTP
                    protocol = 'https' if ':443' in host else 'http'
                    full_url = f"{protocol}://{host}{url}"
                else:
                    full_url = f"http://example.com{url}"  # fallback

            logger.info(f"🌍 Запрос: {method} {full_url}")

            # Извлекаем заголовки
            headers = {}
            body_start = 0
            for i, line in enumerate(lines[1:], 1):
                if not line:  # Пустая строка - конец заголовков
                    body_start = i + 1
                    break
                if ':' in line:
                    key, value = line.split(':', 1)
                    headers[key.strip()] = value.strip()

            # Извлекаем тело запроса
            body = '\r\n'.join(lines[body_start:]) if body_start < len(lines) else ''

            # Выполняем реальный HTTP запрос
            try:
                if method == 'GET':
                    response = requests.get(full_url, headers=headers, timeout=10, verify=False)
                elif method == 'POST':
                    response = requests.post(full_url, data=body, headers=headers, timeout=10, verify=False)
                elif method == 'HEAD':
                    response = requests.head(full_url, headers=headers, timeout=10, verify=False)
                else:
                    return b"HTTP/1.1 501 Not Implemented\r\n\r\n"

                # Формируем HTTP ответ
                response_headers = "\r\n".join([f"{k}: {v}" for k, v in response.headers.items()])
                http_response = f"HTTP/1.1 {response.status_code} {response.reason}\r\n{response_headers}\r\n\r\n".encode()
                http_response += response.content

                return http_response

            except requests.exceptions.SSLError:
                # Если SSL ошибка, пробуем HTTP вместо HTTPS
                if full_url.startswith('https://'):
                    http_url = full_url.replace('https://', 'http://')
                    logger.info(f"🔄 Переход с HTTPS на HTTP: {http_url}")
                    response = requests.get(http_url, headers=headers, timeout=10, verify=False)

                    response_headers = "\r\n".join([f"{k}: {v}" for k, v in response.headers.items()])
                    http_response = f"HTTP/1.1 {response.status_code} {response.reason}\r\n{response_headers}\r\n\r\n".encode()
                    http_response += response.content
                    return http_response
                else:
                    raise

        except Exception as e:
            logger.error(f"❌ Ошибка обработки web запроса: {e}")
            error_msg = f"HTTP/1.1 500 Internal Server Error\r\n\r\nVPN Server Error: {str(e)}"
            return error_msg.encode()

    def handle_client(self, client_socket, addr):
        """Обработка клиентского соединения"""
        client_id = f"{addr[0]}:{addr[1]}"
        try:
            logger.info(f"🔗 Клиент подключен: {client_id}")

            while True:
                # Получаем зашифрованные данные
                encrypted_data = client_socket.recv(16384)  # Увеличили буфер для больших страниц
                if not encrypted_data:
                    break

                try:
                    # Дешифруем
                    decrypted_data = self.decrypt(encrypted_data)

                    # Обрабатываем web запрос
                    web_response = self.handle_web_request(decrypted_data)

                    # Шифруем ответ
                    encrypted_response = self.encrypt(web_response)
                    client_socket.send(encrypted_response)

                    logger.info(f"✅ Ответ отправлен клиенту {client_id}")

                except Exception as e:
                    logger.error(f"❌ Ошибка обработки данных: {e}")
                    error_response = self.encrypt(b"HTTP/1.1 500 Error\r\n\r\n")
                    client_socket.send(error_response)
                    break

        except Exception as e:
            logger.error(f"❌ Ошибка с клиентом {client_id}: {e}")
        finally:
            client_socket.close()
            logger.info(f"🔒 Клиент отключен: {client_id}")

    def start(self):
        """Запуск сервера"""
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        try:
            server_socket.bind((self.host, self.port))
            server_socket.listen(5)
            logger.info(f"🚀 Web VPN Server запущен на {self.host}:{self.port}")
            logger.info("📡 Ожидание подключений...")

            while True:
                client_socket, addr = server_socket.accept()
                logger.info(f"🆕 Новое подключение от {addr}")

                # Запускаем поток для обработки клиента
                client_thread = threading.Thread(
                    target=self.handle_client,
                    args=(client_socket, addr),
                    daemon=True
                )
                client_thread.start()

        except KeyboardInterrupt:
            logger.info("🛑 Сервер остановлен по запросу пользователя")
        except Exception as e:
            logger.error(f"❌ Ошибка сервера: {e}")
        finally:
            server_socket.close()
            logger.info("🔚 Сервер завершил работу")


if __name__ == "__main__":
    server = WebVPNServer()
    server.start()