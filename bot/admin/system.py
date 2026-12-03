import os
import shutil
import time
from collections import deque
from datetime import datetime, timezone
from pathlib import Path


_CPU_SAMPLES: deque[tuple[datetime, float]] = deque(maxlen=1440)


def _record_cpu_sample(cpu_percent: float) -> None:
    now = datetime.now(timezone.utc)
    cutoff = now.timestamp() - 24 * 60 * 60
    while _CPU_SAMPLES and _CPU_SAMPLES[0][0].timestamp() < cutoff:
        _CPU_SAMPLES.popleft()
    _CPU_SAMPLES.append((now, cpu_percent))


def _average_cpu(seconds: int) -> float:
    if not _CPU_SAMPLES:
        return 0.0
    cutoff = datetime.now(timezone.utc).timestamp() - seconds
    samples = [
        value
        for timestamp, value in _CPU_SAMPLES
        if timestamp.timestamp() >= cutoff
    ]
    if not samples:
        return 0.0
    return round(sum(samples) / len(samples), 1)


def _read_cpu_ticks() -> tuple[int, int]:
    stat_path = Path("/proc/stat")
    if not stat_path.exists():
        return 0, 0
    values = stat_path.read_text().splitlines()
    fields = values[0].split()
    ticks = [int(value) for value in fields[1:]]
    idle = ticks[3] + (ticks[4] if len(ticks) > 4 else 0)
    total = sum(ticks)
    return idle, total


def _cpu_usage() -> float:
    idle_before, total_before = _read_cpu_ticks()
    if total_before == 0:
        return 0.0
    time.sleep(0.2)
    idle_after, total_after = _read_cpu_ticks()
    idle_delta = idle_after - idle_before
    total_delta = total_after - total_before
    if total_delta <= 0:
        return 0.0
    return round((1 - idle_delta / total_delta) * 100, 1)


def _memory_usage() -> dict:
    meminfo_path = Path("/proc/meminfo")
    if not meminfo_path.exists():
        return {
            "total_mb": 0.0,
            "used_mb": 0.0,
            "percent": 0.0,
        }
    values = {}
    for line in meminfo_path.read_text().splitlines():
        key, separator, rest = line.partition(":")
        if separator:
            values[key] = rest.strip().split()[0]

    total = int(values.get("MemTotal", "0"))
    available = int(values.get("MemAvailable", str(total)))
    used = max(total - available, 0)
    percent = round(used / total * 100, 1) if total else 0.0
    return {
        "total_mb": round(total / 1024, 1),
        "used_mb": round(used / 1024, 1),
        "percent": percent,
    }


def _uptime() -> str:
    uptime_path = Path("/proc/uptime")
    if not uptime_path.exists():
        return "unknown"
    seconds = int(float(uptime_path.read_text().split()[0]))
    days, seconds = divmod(seconds, 86400)
    hours, seconds = divmod(seconds, 3600)
    minutes = seconds // 60
    return f"{days}d {hours}h {minutes}m"


def _bot_rss_mb() -> float:
    status_path = Path("/proc/self/status")
    if not status_path.exists():
        return 0.0
    for line in status_path.read_text().splitlines():
        if line.startswith("VmRSS:"):
            parts = line.split()
            if len(parts) >= 2:
                try:
                    return round(int(parts[1]) / 1024, 1)
                except ValueError:
                    return 0.0
    return 0.0


def _audio_disk_usage() -> tuple[dict, str]:
    disk_path = Path("/storage/audio")
    if not disk_path.exists():
        disk_path = Path("/")
    disk = shutil.disk_usage(disk_path)
    result = {
        "total_gb": round(disk.total / (1024 ** 3), 2),
        "used_gb": round(disk.used / (1024 ** 3), 2),
        "free_gb": round(disk.free / (1024 ** 3), 2),
        "percent": round(disk.used / disk.total * 100, 1) if disk.total else 0.0,
    }
    return result, str(disk_path)


def collect_system_metrics() -> dict:
    disk, disk_path = _audio_disk_usage()
    cpu_percent = _cpu_usage()
    _record_cpu_sample(cpu_percent)
    return {
        "cpu_percent": cpu_percent,
        "cpu_count": os.cpu_count() or 0,
        "cpu_1_min": round(_average_cpu(60), 1),
        "cpu_1_hour": round(_average_cpu(60 * 60), 1),
        "cpu_24_hours": round(_average_cpu(24 * 60 * 60), 1),
        "memory": _memory_usage(),
        "bot_rss_mb": _bot_rss_mb(),
        "disk": disk,
        "disk_path": disk_path,
        "uptime": _uptime(),
    }
