import time
import gc
import psutil
from pathlib import Path
from typing import Generator

from huggingface_hub import snapshot_download, scan_cache_dir
import mlx.core as mx
from mlx_vlm import load
from mlx_vlm.prompt_utils import apply_chat_template
from mlx_vlm.generate.dispatch import stream_generate

from ablite.config import config
from ablite.rag import retrieve_relevant_messages
from ablite.runners.base_runner import BaseRunner

class MLXRunner(BaseRunner):
    def __init__(self):
        super().__init__()
        self._processor = None

    def _clear_backend_cache(self) -> None:
        self._processor = None
        mx.clear_cache()

    def _execute_load_model(self) -> None:
        repo_id = config["model_repo_id"]
        
        # 1. Pre-flight RAM Check
        cache = scan_cache_dir()
        repo_size = 0
        for repo in cache.repos:
            if repo.repo_id == repo_id:
                repo_size = repo.size_on_disk
                break
                
        if repo_size > 0:
            mem = psutil.virtual_memory()
            required_ram = repo_size * 1.3 
            if required_ram > (mem.total * 0.90):
                raise Exception(f"This model exceeds your device capacity! Required RAM for the model: {round(required_ram/(1024**3), 2)} GB. Your device's total RAM: {round(mem.total/(1024**3), 2)} GB. Please select a smaller model.")
        
        # Set memory limits
        limit = config.get("memory_limit_gb", 16) * 1024 * 1024 * 1024
        mx.set_cache_limit(limit)
        mx.set_memory_limit(limit)
        
        base_repo_id = repo_id.split('|')[0] if '|' in repo_id else repo_id
        variant_id = repo_id.split('|')[1] if '|' in repo_id else None
        
        try:
            snapshot = Path(snapshot_download(base_repo_id, local_files_only=True))
        except Exception:
            snapshot = None
            cache = scan_cache_dir()
            for repo in cache.repos:
                if repo.repo_id == base_repo_id and repo.revisions:
                    latest_rev = sorted(repo.revisions, key=lambda r: r.last_modified, reverse=True)[0]
                    snapshot = Path(latest_rev.snapshot_path)
                    break
            
            if not snapshot or not snapshot.exists():
                raise Exception("This model has not been downloaded yet or the download is incomplete. Please download the model from the interface first.")
        
        if variant_id and variant_id != "full":
            model_path = snapshot / variant_id
            if not model_path.exists() or not (model_path / "config.json").exists():
                raise Exception(f"The '{variant_id}' variant of the model could not be found.")
        else:
            model_path = snapshot
            possible_folders = [snapshot] + [d for d in snapshot.iterdir() if d.is_dir()]
            found_valid = False
            for folder in possible_folders:
                if (folder / "config.json").exists() and list(folder.glob("*.safetensors")):
                    model_path = folder
                    found_valid = True
                    if "4bit" in folder.name.lower() or "8bit" in folder.name.lower():
                        break
            
            if not found_valid:
                raise Exception("Valid weight files (safetensors) could not be found.")
                    
        self._model, self._processor = load(str(model_path))

    def _execute_generation(self, messages: list, thinking: bool) -> Generator[str, None, None]:
        mx.clear_cache()
        
        formatted_prompt = apply_chat_template(
            self._processor,
            self._model.config,
            messages,
            num_images=0,
            enable_thinking=thinking,
        )
        
        generator = stream_generate(
            self._model,
            self._processor,
            formatted_prompt,
            image=None,
            audio=None,
            video=None,
            max_tokens=max(config.get("max_tokens", 8192), 8192),
            temperature=config.get("temperature", 0.7),
            repetition_penalty=1.15,
            repetition_context_size=100,
            enable_thinking=thinking
        )
        
        for response in generator:
            self._last_used_time = time.time()
            if hasattr(response, "text"):
                yield response.text
            elif isinstance(response, tuple) and len(response) > 0:
                yield response[0]
            elif isinstance(response, str):
                yield response
