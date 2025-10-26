import time
import threading
import psutil
from collections import defaultdict, deque
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class AdvancedMonitor:
    def __init__(self):
        self.traffic_history = defaultdict(lambda: deque(maxlen=100))
        self.connection_stats = defaultdict(int)
        self.start_time = time.time()

    def log_traffic(self, client_id, protocol, direction, bytes_count):
        """Логирование трафика с историей"""
        timestamp = datetime.now()
        key = f"{client_id}_{protocol}"

        self.traffic_history[key].append({
            'timestamp': timestamp,
            'direction': direction,
            'bytes': bytes_count
        })

        dir_key = 'upload' if direction == 'sent' else 'download'
        self.connection_stats[f"{key}_{dir_key}"] += bytes_count

    def get_real_time_stats(self):
        """Получение статистики в реальном времени"""
        stats = {
            'uptime': time.time() - self.start_time,
            'connections': len(self.connection_stats),
            'total_upload': 0,
            'total_download': 0,
            'system_cpu': psutil.cpu_percent(),
            'system_memory': psutil.virtual_memory().percent
        }

        for key, value in self.connection_stats.items():
            if key.endswith('_upload'):
                stats['total_upload'] += value
            elif key.endswith('_download'):
                stats['total_download'] += value

        return stats

    def generate_report(self):
        """Генерация детального отчета"""
        stats = self.get_real_time_stats()
        report = [
            "=== ДЕТАЛЬНЫЙ ОТЧЕТ VPN СЕРВЕРА ===",
            f"Время работы: {stats['uptime']:.2f} секунд",
            f"Активные подключения: {stats['connections']}",
            f"Всего отправлено: {stats['total_upload'] / 1024:.2f} KB",
            f"Всего получено: {stats['total_download'] / 1024:.2f} KB",
            f"Загрузка CPU: {stats['system_cpu']}%",
            f"Использование памяти: {stats['system_memory']}%",
            "--- По клиентам ---"
        ]

        # Статистика по клиентам
        client_stats = defaultdict(lambda: {'upload': 0, 'download': 0})
        for key, value in self.connection_stats.items():
            client, proto, direction = key.rsplit('_', 2)
            if direction == 'upload':
                client_stats[client]['upload'] += value
            else:
                client_stats[client]['download'] += value

        for client, stats in client_stats.items():
            report.append(
                f"{client}: UP: {stats['upload'] / 1024:.2f}KB, DOWN: {stats['download'] / 1024:.2f}KB"
            )

        return "\n".join(report)

    def start_continuous_monitoring(self, interval=30):
        """Непрерывный мониторинг в отдельном потоке"""

        def monitor():
            while True:
                time.sleep(interval)
                report = self.generate_report()
                logger.info(f"\n{report}\n")

        monitor_thread = threading.Thread(target=monitor)
        monitor_thread.daemon = True
        monitor_thread.start()