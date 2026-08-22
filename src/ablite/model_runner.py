import logging
from typing import Generator

from ablite.config import config

# Hide HuggingFace Hub warnings (e.g. unauthenticated request)
logging.getLogger("huggingface_hub").setLevel(logging.ERROR)

_runner = None

def get_runner():
    global _runner
    if _runner is None:
        model_type = config.get("model_type", "mlx").lower()
        if model_type == "gguf":
            from ablite.runners.gguf_runner import GGUFRunner
            _runner = GGUFRunner()
        else:
            from ablite.runners.mlx_runner import MLXRunner
            _runner = MLXRunner()
    return _runner

def unload_model():
    """Completely unloads the model from RAM and clears memory."""
    if _runner is not None:
        _runner.unload_model()

def check_and_auto_unload():
    """Checks if the model has been idle for >120s and unloads it."""
    global _runner
    if _runner is not None and getattr(_runner, '_model', None) is not None:
        import time
        if time.time() - getattr(_runner, '_last_used_time', 0) > 120:
            _runner.unload_model()

def generate_chat_stream(prompt: str, conversation_id: str = None, thinking: bool = False) -> Generator[str, None, None]:
    """Generator that produces a stream for chat."""
    runner = get_runner()
    return runner.generate_chat_stream(prompt, conversation_id, thinking)
