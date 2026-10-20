"""
Buffer în memorie cu ultimele N înregistrări de log — sursa pentru Log Viewer-ul din
panoul /dev-admin (stil terminal VS Code în browser). Nu ține nimic pe disc, doar
în RAM cât rulează procesul.
"""
import logging
from collections import deque
from datetime import datetime, timezone


class InMemoryLogHandler(logging.Handler):
    def __init__(self, capacitate: int = 200) -> None:
        super().__init__()
        self.buffer: deque[dict] = deque(maxlen=capacitate)

    def emit(self, record: logging.LogRecord) -> None:
        self.buffer.append(
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "nivel": record.levelname,
                "logger": record.name,
                "mesaj": self.format(record),
            }
        )

    def ultimele(self, n: int = 50) -> list[dict]:
        return list(self.buffer)[-n:][::-1]


log_buffer_handler = InMemoryLogHandler()
log_buffer_handler.setFormatter(logging.Formatter("%(message)s"))
