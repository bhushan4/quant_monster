"""ALRT: price alerts, saved to a JSON file and sent to a phone through ntfy."""
import json
import logging
import math
import os
import threading
import uuid
from pathlib import Path

import httpx

from .cache import BadInput
from .sources import now, symbol

log = logging.getLogger("qm")


def send_ntfy(title, message):
    """True when sent, None when no topic is set. Raises when ntfy refuses."""
    topic = os.getenv("NTFY_TOPIC")
    if not topic:
        return None
    server = (os.getenv("NTFY_SERVER") or "https://ntfy.sh").rstrip("/")
    r = httpx.post(server, json={"topic": topic, "title": title, "message": message,
                                 "tags": ["chart_with_upwards_trend"]}, timeout=10)
    r.raise_for_status()
    return True


class AlertBook:
    def __init__(self, path, get_quotes, send=send_ntfy):
        self.path, self.get_quotes, self.send = Path(path), get_quotes, send
        self._lock = threading.RLock()
        self._alerts = json.loads(self.path.read_text("utf-8")) if self.path.exists() else []

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self._alerts, indent=1), "utf-8")
        tmp.replace(self.path)

    def list(self):
        with self._lock:
            return [dict(a) for a in self._alerts]

    def add(self, sym, direction, level):
        if direction not in ("above", "below"):
            raise BadInput("Direction must be above or below")
        level = float(level)
        if not (math.isfinite(level) and level > 0):
            raise BadInput("Level must be a positive number")
        alert = {"id": uuid.uuid4().hex[:8], "symbol": symbol(sym), "direction": direction, "level": level,
                 "created": now(), "status": "waiting", "price": None, "fired": None, "phone": None}
        with self._lock:
            if len(self._alerts) >= 100:
                raise BadInput("100 alerts is the limit. Delete some first.")
            self._alerts.append(alert)
            self._save()
        return dict(alert)

    def remove(self, alert_id):
        with self._lock:
            kept = [a for a in self._alerts if a["id"] != alert_id]
            if len(kept) == len(self._alerts):
                raise BadInput("No such alert")
            self._alerts = kept
            self._save()

    def check(self):
        """Fire each alert once, and retry the phone message until it goes through."""
        waiting = sorted({a["symbol"] for a in self.list() if a["status"] == "waiting"})
        prices = {}
        for i in range(0, len(waiting), 30):
            prices.update({q["symbol"]: q["price"] for q in self.get_quotes(waiting[i:i + 30])})
        with self._lock:
            changed = False
            for a in self._alerts:
                price = prices.get(a["symbol"])
                if a["status"] == "waiting" and price is not None:
                    hit = price >= a["level"] if a["direction"] == "above" else price <= a["level"]
                    if hit:
                        a.update(status="fired", price=price, fired=now(), phone="pending")
                        changed = True
            if changed:
                self._save()
            pending = [dict(a) for a in self._alerts if a["phone"] == "pending"]
        for a in pending:
            try:
                sent = self.send(f"{a['symbol']} {a['direction']} {a['level']:g}",
                                 f"{a['symbol']} is at {a['price']:g}")
            except Exception as e:
                log.warning("ntfy: %s", e)
                continue
            with self._lock:
                for mine in self._alerts:
                    if mine["id"] == a["id"]:
                        mine["phone"] = "sent" if sent else "off"
                self._save()
