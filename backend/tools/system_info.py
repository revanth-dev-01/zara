"""System information — time, OS, hardware status."""
import datetime
import logging
import platform

log = logging.getLogger("zara.tools.system_info")


def get_current_datetime() -> str:
    now = datetime.datetime.now()
    return now.strftime("%A, %B %d %Y at %I:%M %p")


def get_system_info() -> str:
    now = datetime.datetime.now()
    lines = [
        f"Time: {now.strftime('%I:%M %p')}",
        f"Date: {now.strftime('%A, %B %d %Y')}",
        f"OS: {platform.system()} {platform.release()}",
        f"Machine: {platform.machine()}",
    ]
    try:
        import psutil
        cpu = psutil.cpu_percent(interval=0.3)
        mem = psutil.virtual_memory()
        lines.append(f"CPU usage: {cpu:.0f}%")
        lines.append(f"RAM: {mem.percent:.0f}% used ({mem.available // (1024 * 1024)} MB free)")
        bat = psutil.sensors_battery()
        if bat:
            status = "charging" if bat.power_plugged else "on battery"
            lines.append(f"Battery: {bat.percent:.0f}% ({status})")
    except ImportError:
        log.debug("psutil not available — skipping hardware stats")
    return "\n".join(lines)
