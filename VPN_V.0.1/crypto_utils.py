import os
import time
from datetime import datetime, timedelta  # ДОБАВЬТЕ ЭТУ СТРОКУ
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.backends import default_backend
import logging

logger = logging.getLogger(__name__)


class CryptoManager:
    def __init__(self):
        self.session_keys = {}
        self.key_expiry = {}

    def generate_rsa_keys(self):
        """Генерация RSA ключей для асимметричного шифрования"""
        private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
            backend=default_backend()
        )
        public_key = private_key.public_key()
        return private_key, public_key

    def generate_certificate(self, private_key, common_name="vpn_server"):
        """Генерация самоподписанного сертификата"""
        subject = issuer = x509.Name([
            x509.NameAttribute(NameOID.COMMON_NAME, common_name),
        ])

        cert = x509.CertificateBuilder().subject_name(
            subject
        ).issuer_name(
            issuer
        ).public_key(
            private_key.public_key()
        ).serial_number(
            x509.random_serial_number()
        ).not_valid_before(
            datetime.utcnow()  # Теперь datetime будет определен
        ).not_valid_after(
            datetime.utcnow() + timedelta(days=365)  # И timedelta тоже
        ).add_extension(
            x509.BasicConstraints(ca=True, path_length=None),
            critical=True,
        ).sign(private_key, hashes.SHA256(), default_backend())

        return cert

    # ... остальной код остается без изменений ...