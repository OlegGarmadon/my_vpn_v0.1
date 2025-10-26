import socket
import threading
import hashlib
import os
import logging
import select
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class AdvancedVPNServer:
    def __init__(self, host='0.0.0.0', tcp_port=5555, udp_port=5556):
        self.host = host
        self.tcp_port = tcp_port
        self.udp_port = udp_port
        self.key = hashlib.sha256(b'secure_vpn_password_123').digest()
        self.clients = {}  # Для отслеживания UDP клиентов
        logger.info("Продвинутый VPN сервер инициализирован")

    def encrypt(self, data):
        iv = os.urandom(16)
        cipher = Cipher(algorithms.AES(self.key), modes.GCM(iv))
        encryptor = cipher.encryptor()
        encrypted = encryptor.update(data) + encryptor.finalize()
        return iv + encryptor.tag + encrypted

    def decrypt(self, data):
        iv, tag, encrypted = data[:16], data[16:32], data[32:]
        cipher = Cipher(algorithms.AES(self.key), modes.GCM(iv, tag))
        decryptor = cipher.decryptor()
        return decryptor.update(encrypted) + decryptor.finalize()

    def handle_tcp_client(self, client_socket, addr):
        client_id = f"TCP_{addr[0]}:{addr[1]}"
        try:
            logger.info(f"TCP клиент подключен: {client_id}")

            while True:
                encrypted_data = client_socket.recv(4096)
                if not encrypted_data:
                    break

                try:
                    decrypted_data = self.decrypt(encrypted_data)
                    message = decrypted_data.decode('utf-8')

                    # Определяем тип запроса
                    if message.startswith("DNS:"):
                        response = self.handle_dns_query(message[4:])
                    else:
                        response = f"TCP Сервер получил: {message}"

                    encrypted_response = self.encrypt(response.encode('utf-8'))
                    client_socket.send(encrypted_response)

                except Exception as e:
                    logger.error(f"Ошибка обработки TCP данных: {e}")
                    break

        except Exception as e:
            logger.error(f"Ошибка с TCP клиентом {client_id}: {e}")
        finally:
            client_socket.close()
            logger.info(f"TCP клиент отключен: {client_id}")

    def handle_udp_traffic(self):
        udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        udp_socket.bind((self.host, self.udp_port))
        logger.info(f"UDP сервер запущен на {self.host}:{self.udp_port}")

        while True:
            try:
                data, addr = udp_socket.recvfrom(4096)

                # Обработка в отдельном потоке для неблокирующей работы
                client_thread = threading.Thread(
                    target=self.process_udp_packet,
                    args=(data, addr, udp_socket)
                )
                client_thread.daemon = True
                client_thread.start()

            except Exception as e:
                logger.error(f"Ошибка UDP сервера: {e}")

    def process_udp_packet(self, data, addr, udp_socket):
        client_id = f"UDP_{addr[0]}:{addr[1]}"
        try:
            # Сохраняем информацию о клиенте
            self.clients[client_id] = addr

            # Дешифруем данные
            decrypted_data = self.decrypt(data)

            # Эмулируем UDP ответ
            response = f"UDP Сервер получил: {decrypted_data.decode('utf-8')}"
            encrypted_response = self.encrypt(response.encode('utf-8'))

            # Отправляем ответ обратно клиенту
            udp_socket.sendto(encrypted_response, addr)
            logger.info(f"Обработан UDP пакет от {client_id}")

        except Exception as e:
            logger.error(f"Ошибка обработки UDP пакета от {client_id}: {e}")

    def handle_dns_query(self, domain):
        """Простая DNS заглушка - возвращает фиктивные IP адреса"""
        dns_responses = {
            "google.com": "8.8.8.8",
            "youtube.com": "8.8.8.9",
            "example.com": "93.184.216.34",
            "test.com": "192.168.1.100"
        }

        ip = dns_responses.get(domain.lower(), "8.8.8.8")
        logger.info(f"DNS запрос для {domain} -> {ip}")
        return f"DNS:{domain}={ip}"

    def start(self):
        # Запуск TCP сервера
        tcp_server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        tcp_server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        tcp_server.bind((self.host, self.tcp_port))
        tcp_server.listen(5)
        logger.info(f"TCP сервер запущен на {self.host}:{self.tcp_port}")

        # Запуск UDP сервера в отдельном потоке
        udp_thread = threading.Thread(target=self.handle_udp_traffic)
        udp_thread.daemon = True
        udp_thread.start()

        logger.info("Оба сервера запущены. Ожидание подключений...")

        try:
            while True:
                client_socket, addr = tcp_server.accept()
                logger.info(f"Новое TCP подключение от {addr}")

                client_thread = threading.Thread(
                    target=self.handle_tcp_client,
                    args=(client_socket, addr)
                )
                client_thread.daemon = True
                client_thread.start()

        except KeyboardInterrupt:
            logger.info("Сервер остановлен по запросу пользователя")
        except Exception as e:
            logger.error(f"Ошибка сервера: {e}")
        finally:
            tcp_server.close()


if __name__ == "__main__":
    server = AdvancedVPNServer()
    server.start()