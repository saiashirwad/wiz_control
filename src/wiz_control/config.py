import json
from pathlib import Path
from typing import Any

CONFIG_DIR = Path.home() / ".config" / "wiz"
CONFIG_FILE = CONFIG_DIR / "config.json"

DEFAULT_CONFIG = {
    "bulbs": {},
    "modes": {
        "candle": {"temp": 2200, "brightness": 60},
        "cozy": {"temp": 2400, "brightness": 140},
        "warm": {"temp": 2700, "brightness": 200},
        "reading": {"temp": 3000, "brightness": 230},
        "daylight": {"temp": 5000, "brightness": 255},
        "focus": {"temp": 6000, "brightness": 255},
        "night": {"temp": 2200, "brightness": 15},
        "movie": {"temp": 2300, "brightness": 40},
        "morning": {"temp": 3500, "brightness": 180},
        "relax": {"temp": 2500, "brightness": 100},
        "bright": {"temp": 4000, "brightness": 255},
        "dim": {"temp": 2700, "brightness": 50},
        "sunset": {"hex": "#ff4500", "brightness": 180},
        "amber": {"hex": "#ffbf00", "brightness": 200},
        "coral": {"hex": "#ff7f50", "brightness": 180},
        "lavender": {"hex": "#9370db", "brightness": 150},
        "ocean": {"hex": "#0077be", "brightness": 150},
        "party": {"hex": "random", "brightness": 255},
    },
    "broadcast": "192.168.0.255",
}


def load_config() -> dict[str, Any]:
    if not CONFIG_FILE.exists():
        return DEFAULT_CONFIG.copy()
    with open(CONFIG_FILE) as f:
        config = json.load(f)
    for key, val in DEFAULT_CONFIG.items():
        config.setdefault(key, val)
    return config


def save_config(config: dict[str, Any]) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    hex_color = hex_color.lstrip("#")
    r = int(hex_color[0:2], 16)
    g = int(hex_color[2:4], 16)
    b = int(hex_color[4:6], 16)
    return (r, g, b)


def get_bulb_ip(config: dict, name_or_mac: str) -> str | None:
    bulbs = config.get("bulbs", {})
    if name_or_mac in bulbs:
        return bulbs[name_or_mac].get("ip")
    for name, info in bulbs.items():
        if info.get("mac") == name_or_mac:
            return info.get("ip")
    return None
