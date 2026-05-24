import os
import json

CONFIG_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(CONFIG_DIR, "config.json")

_defaults = None


def _ensure_defaults():
    global _defaults
    if _defaults is None:
        _defaults = json.loads(
            open(os.path.join(CONFIG_DIR, "config.json"), encoding="utf-8").read()
        )


def load():
    _ensure_defaults()
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, encoding="utf-8") as f:
            saved = json.load(f)
    else:
        saved = {}
    merged = {**_defaults, **saved}
    return merged


def save(cfg):
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
