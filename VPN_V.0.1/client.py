import socket
import hashlib
import os
import logging
import threading
import time
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class AdvancedVPNClient:
    def __init__(self, server_host='127.0.0.1', tcp_port=5555, udp_port=5556):
        self.server_host = server_host
        self.tcp_port = tcp_port
        self.udp_port = udp_port
        self.key = hashlib.sha256(b'secure_vpn_password_123').digest()
        self.traffic_stats = {'sent': 0, 'received': 0}
        logger.info("Продвинутый VPN клиент инициализирован")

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

    def send_tcp_message(self, message):
        """Отправка сообщения через TCP"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(10)
            sock.connect((self.server_host, self.tcp_port))

            encrypted_message = self.encrypt(message.encode('utf-8'))
            sock.send(encrypted_message)
            self.traffic_stats['sent'] += len(encrypted_message)

            response = sock.recv(4096)
            decrypted_response = self.decrypt(response)
            response_text = decrypted_response.decode('utf-8')

            self.traffic_stats['received'] += len(response)
            sock.close()

            return f"TCP Ответ: {response_text}"

        except Exception as e:
            return f"❌ TCP Ошибка: {e}"

    def send_udp_message(self, message):
        """Отправка сообщения через UDP"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.settimeout(5)

            encrypted_message = self.encrypt(message.encode('utf-8'))
            sock.sendto(encrypted_message, (self.server_host, self.udp_port))
            self.traffic_stats['sent'] += len(encrypted_message)

            response, addr = sock.recvfrom(4096)
            decrypted_response = self.decrypt(response)
            response_text = decrypted_response.decode('utf-8')

            self.traffic_stats['received'] += len(response)
            sock.close()

            return f"UDP Ответ: {response_text}"

        except socket.timeout:
            return "❌ UDP Таймаут - сервер не ответил"
        except Exception as e:
            return f"❌ UDP Ошибка: {e}"

    def dns_lookup(self, domain):
        """DNS запрос через VPN"""
        return self.send_tcp_message(f"DNS:{domain}")

    def start_traffic_monitor(self):
        """Запуск мониторинга трафика в отдельном потоке"""

        def monitor():
            while True:
                time.sleep(10)
                sent_kb = self.traffic_stats['sent'] / 1024
                received_kb = self.traffic_stats['received'] / 1024
                logger.info(f"📊 Статистика трафика: Отправлено: {sent_kb:.2f} KB, Получено: {received_kb:.2f} KB")

        monitor_thread = threading.Thread(target=monitor)
        monitor_thread.daemon = True
        monitor_thread.start()

    def interactive_mode(self):
        """Интерактивный режим работы"""
        # Запускаем мониторинг трафика
        self.start_traffic_monitor()

        print("=" * 60)
        print("           ПРОДВИНУТЫЙ VPN КЛИЕНТ")
        print("=" * 60)
        print("Команды:")
        print("  tcp <сообщение>   - отправить через TCP")
        print("  udp <сообщение>   - отправить через UDP")
        print("  dns <домен>       - DNS запрос")
        print("  stats             - статистика трафика")
        print("  quit              - выход")
        print("=" * 60)

        while True:
            try:
                user_input = input("\nVPN> ").strip()

                if user_input.lower() in ['quit', 'exit']:
                    print("Завершение работы...")
                    break
                elif user_input.lower() == 'stats':
                    sent_kb = self.traffic_stats['sent'] / 1024
                    received_kb = self.traffic_stats['received'] / 1024
                    print(f"📊 Статистика трафика:")
                    print(f"   Отправлено: {sent_kb:.2f} KB")
                    print(f"   Получено: {received_kb:.2f} KB")
                elif user_input.lower().startswith('tcp '):
                    message = user_input[4:]
                    result = self.send_tcp_message(message)
                    print(result)
                elif user_input.lower().startswith('udp '):
                    message = user_input[4:]
                    result = self.send_udp_message(message)
                    print(result)
                elif user_input.lower().startswith('dns '):
                    domain = user_input[4:]
                    result = self.dns_lookup(domain)
                    print(result)
                elif user_input:
                    # По умолчанию используем TCP
                    result = self.send_tcp_message(user_input)
                    print(result)
                else:
                    print("Введите команду или сообщение")

            except KeyboardInterrupt:
                print("\nЗавершение работы...")
                break
            except Exception as e:
                print(f"Ошибка ввода: {e}")


if __name__ == "__main__":
    client = AdvancedVPNClient()
    client.interactive_mode()