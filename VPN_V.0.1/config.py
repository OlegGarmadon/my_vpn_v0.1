import os
from dataclasses import dataclass


@dataclass
class VPNConfig:
    # Сетевые настройки
    SERVER_HOST: str = "0.0.0.0"
    TCP_PORT: int = 5555
    UDP_PORT: int = 5556
    DNS_PORT: int = 5353

    # Настройки безопасности
    SESSION_TIMEOUT: int = 3600
    KEY_ROTATION_INTERVAL: int = 3600  # ротация ключей каждый час

    # Настройки производительности
    BUFFER_SIZE: int = 4096
    MAX_CONNECTIONS: int = 1000
    WORKER_THREADS: int = 10

    # Настройки логирования
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'

    # DNS настройки
    UPSTREAM_DNS: str = "8.8.8.8"  # Google DNS

    @classmethod
    def from_env(cls):
        """Загрузка конфигурации из переменных окружения"""
        return cls(
            SERVER_HOST=os.getenv('VPN_SERVER_HOST', cls.SERVER_HOST),
            TCP_PORT=int(os.getenv('VPN_TCP_PORT', cls.TCP_PORT)),
            UDP_PORT=int(os.getenv('VPN_UDP_PORT', cls.UDP_PORT)),
            LOG_LEVEL=os.getenv('VPN_LOG_LEVEL', cls.LOG_LEVEL)
        )