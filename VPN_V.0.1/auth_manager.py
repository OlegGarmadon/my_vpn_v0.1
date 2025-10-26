import os
import hashlib
import secrets
import time
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
import logging

logger = logging.getLogger(__name__)


class AuthManager:
    def __init__(self):
        self.sessions = {}
        self.session_timeout = 3600  # 1 час

    def create_session(self, client_id):
        """Создание новой сессии с уникальным ключом"""
        session_key = secrets.token_bytes(32)
        session_salt = os.urandom(16)

        # Производный ключ для дополнительной безопасности
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=session_salt,
            iterations=100000,
        )
        derived_key = kdf.derive(session_key)

        session_data = {
            'key': derived_key,
            'salt': session_salt,
            'created': time.time(),
            'last_activity': time.time()
        }

        self.sessions[client_id] = session_data
        logger.info(f"Создана новая сессия для клиента {client_id}")
        return session_key  # Отправляем клиенту для дальнейшего использования

    def validate_session(self, client_id, session_key):
        """Проверка валидности сессии"""
        if client_id not in self.sessions:
            return False

        session = self.sessions[client_id]

        # Проверка таймаута
        if time.time() - session['last_activity'] > self.session_timeout:
            del self.sessions[client_id]
            return False

        # Проверка ключа
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=session['salt'],
            iterations=100000,
        )
        try:
            kdf.verify(session_key, session['key'])
            session['last_activity'] = time.time()  # Обновляем активность
            return True
        except:
            return False

    def encrypt_with_session(self, data, client_id):
        """Шифрование с использованием ключа сессии"""
        if client_id not in self.sessions:
            raise ValueError("Сессия не найдена")

        session_key = self.sessions[client_id]['key']
        iv = os.urandom(16)
        cipher = Cipher(algorithms.AES(session_key), modes.GCM(iv))
        encryptor = cipher.encryptor()
        encrypted = encryptor.update(data) + encryptor.finalize()
        return iv + encryptor.tag + encrypted

    def decrypt_with_session(self, data, client_id):
        """Дешифрование с использованием ключа сессии"""
        if client_id not in self.sessions:
            raise ValueError("Сессия не найдена")

        session_key = self.sessions[client_id]['key']
        iv, tag, encrypted = data[:16], data[16:32], data[32:]
        cipher = Cipher(algorithms.AES(session_key), modes.GCM(iv, tag))
        decryptor = cipher.decryptor()
        return decryptor.update(encrypted) + decryptor.finalize()
