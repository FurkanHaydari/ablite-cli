import json
import os
from pathlib import Path

# Varsayılan yapılandırma dizini
CONFIG_DIR = Path.home() / ".config" / "ablite-cli"
CONFIG_FILE = CONFIG_DIR / "config.json"

DEFAULT_CONFIG = {
    "model_repo_id": "HauhauCS/Qwen3.8-27B-Uncensored-HauhauCS-Aggressive-MTP-GGUF|Qwen3.8-27B-Uncensored-HauhauCS-Aggressive-IQ3_M.gguf",
    "model_variant": "IQ3_M",
    "model_type": "gguf",
    "gguf_file": "Qwen3.8-27B-Uncensored-HauhauCS-Aggressive-IQ3_M.gguf",
    "max_tokens": 8192,
    "temperature": 0.7,
    "memory_limit_gb": 19,
    "db_path": str(CONFIG_DIR / "chats.db")
}

def load_config() -> dict:
    """Konfigürasyon dosyasını okur, yoksa varsayılanı oluşturur."""
    if not CONFIG_FILE.exists():
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(DEFAULT_CONFIG, f, indent=4)
        return DEFAULT_CONFIG.copy()
    
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        try:
            user_config = json.load(f)
            # Eksik anahtarları varsayılanlarla doldur
            config = DEFAULT_CONFIG.copy()
            config.update(user_config)
            return config
        except json.JSONDecodeError:
            return DEFAULT_CONFIG.copy()

def save_config(config: dict):
    """Konfigürasyonu dosyaya kaydeder."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=4)

# Uygulama genelinde kullanılacak ayar nesnesi
config = load_config()
