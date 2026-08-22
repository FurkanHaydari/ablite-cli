import time
import psutil
from typing import Generator

from huggingface_hub import hf_hub_download, scan_cache_dir
from llama_cpp import Llama

from ablite.config import config
from ablite.rag import retrieve_relevant_messages
from ablite.runners.base_runner import BaseRunner

class GGUFRunner(BaseRunner):
    def _execute_load_model(self) -> None:
        repo_id = config.get("model_repo_id", "")
        repo_id = repo_id.split('|')[0] if '|' in repo_id else repo_id
        gguf_file = config.get("gguf_file", "")
        
        if not gguf_file:
            raise ValueError("GGUF model requires 'gguf_file' to be set in config.")
            
        mem = psutil.virtual_memory()
        
        try:
            # Use hf_hub_download for single file download or cache checking
            model_path = hf_hub_download(repo_id=repo_id, filename=gguf_file, local_files_only=True)
        except Exception:
            raise Exception(f"GGUF model file {gguf_file} not found locally in {repo_id}. Please download it first.")
        
        # Context size based on max tokens (we need some buffer)
        ctx_size = config.get("max_tokens", 8192) + 2048
        
        self._model = Llama(
            model_path=model_path,
            n_gpu_layers=-1, # Metal support (use all layers on GPU)
            n_ctx=ctx_size,
            n_batch=2048,
            n_ubatch=512,
            flash_attn=True,
            use_mmap=False,
            verbose=False
        )

    def _execute_generation(self, messages: list, thinking: bool) -> Generator[str, None, None]:
        stream = self._model.create_chat_completion(
            messages=messages,
            max_tokens=max(config.get("max_tokens", 8192), 8192),
            temperature=config.get("temperature", 1.0),
            top_k=20,
            top_p=0.95,
            min_p=0.0,
            presence_penalty=0.0,
            repeat_penalty=1.0,
            stream=True
        )
        
        for chunk in stream:
            self._last_used_time = time.time()
            if "choices" in chunk and len(chunk["choices"]) > 0:
                delta = chunk["choices"][0].get("delta", {})
                if "content" in delta and delta["content"]:
                    yield delta["content"]

    def _clear_backend_cache(self) -> None:
        if getattr(self, '_model', None) is not None:
            try:
                self._model.close()
            except Exception:
                pass
        self._model = None
