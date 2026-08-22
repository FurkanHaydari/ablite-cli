import os
import json
import subprocess
import threading
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional, Generator
from huggingface_hub import scan_cache_dir

logger = logging.getLogger(__name__)

ACTIVE_DOWNLOAD_PROCESSES: Dict[str, subprocess.Popen] = {}
ACTIVE_DOWNLOAD_STATUS: Dict[str, Dict[str, Any]] = {}

def format_size(size_bytes: int) -> str:
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} PB"

def get_dir_size(path: Path) -> int:
    try:
        return sum(f.stat().st_size for f in path.rglob('*') if f.is_file())
    except Exception:
        return 0

def get_downloaded_models() -> list:
    """Scans the HuggingFace cache folder and finds downloaded models."""
    try:
        import psutil
        total_ram = psutil.virtual_memory().total
        hf_cache_info = scan_cache_dir()
        models = []
        for repo in hf_cache_info.repos:
            is_complete = False
            from pathlib import Path
            repo_path = Path(repo.repo_path)
            
            incomplete_files = list(repo_path.glob("blobs/*.incomplete"))
            
            variants = []
            for rev in repo.revisions:
                path = Path(rev.snapshot_path)
                
                # Is there safetensors in the root directory? (Original variant or the repo itself is quantized)
                if list(path.glob("*.safetensors")) or list(path.glob("*.gguf")):
                    repo_lower = repo.repo_id.lower()
                    
                    if "4bit" in repo_lower or "q4" in repo_lower or "iq4" in repo_lower:
                        var_name = "4-bit"
                        vibe = "vibe_balanced"
                    elif "8bit" in repo_lower or "q8" in repo_lower or "q6" in repo_lower:
                        var_name = "8-bit"
                        vibe = "vibe_quality"
                    elif "gguf" in repo_lower:
                        var_name = "GGUF Model"
                        vibe = "vibe_unknown"
                    else:
                        var_name = "Original"
                        vibe = "vibe_original"
                        
                    variants.append({
                        "variant_id": "full",
                        "variant_name": var_name,
                        "variant_path": "",
                        "size": repo.size_on_disk,
                        "vibe": vibe
                    })
                
                # Check subdirectories (e.g. mlx-4bit)
                for folder in [d for d in path.iterdir() if d.is_dir()]:
                    if list(folder.glob("*.safetensors")) or list(folder.glob("*.gguf")):
                        vid = folder.name
                        vibe = "vibe_unknown"
                        if "4bit" in vid.lower() or "q4" in vid.lower():
                            name = "4-bit"
                            vibe = "vibe_balanced"
                        elif "8bit" in vid.lower() or "q8" in vid.lower():
                            name = "8-bit"
                            vibe = "vibe_quality"
                        else:
                            name = vid
                            
                        variants.append({
                            "variant_id": vid,
                            "variant_name": name,
                            "variant_path": vid,
                            "size": get_dir_size(folder),
                            "vibe": vibe
                        })
            
            if variants:
                # Add all completed variants
                for var in variants:
                    repo_id_var = f"{repo.repo_id}|{var['variant_id']}"
                    models.append({
                        "repo_id": repo_id_var,
                        "display_name": f"{repo.repo_id.split('/')[-1]} ({var['variant_name']})",
                        "base_repo": repo.repo_id,
                        "size_on_disk": var['size'],
                        "size_on_disk_str": format_size(var['size']),
                        "is_complete": True,
                        "exceeds_ram": var['size'] > total_ram,
                        "vibe": var['vibe']
                    })
            elif incomplete_files:
                # No valid variants yet, but there are incomplete files
                models.append({
                    "repo_id": repo.repo_id,
                    "display_name": repo.repo_id.split('/')[-1],
                    "base_repo": repo.repo_id,
                    "size_on_disk": repo.size_on_disk,
                    "size_on_disk_str": repo.size_on_disk_str,
                    "is_complete": False,
                    "exceeds_ram": repo.size_on_disk > total_ram
                })
            else:
                # Model files don't exist but the folder does (maybe deleted manually or empty)
                models.append({
                    "repo_id": repo.repo_id,
                    "display_name": repo.repo_id.split('/')[-1],
                    "base_repo": repo.repo_id,
                    "size_on_disk": repo.size_on_disk,
                    "size_on_disk_str": repo.size_on_disk_str,
                    "is_complete": False,
                    "exceeds_ram": repo.size_on_disk > total_ram
                })

        models.sort(key=lambda x: x["display_name"])
        return models
    except Exception:
        return []

def _download_worker_thread(repo_id: str, process: subprocess.Popen):
    """Reads the output of the background subprocess and updates the status."""
    try:
        for line in iter(process.stdout.readline, ''):
            line = line.strip()
            if not line:
                continue
            
            try:
                parsed = json.loads(line)
                if "status" in parsed:
                    ACTIVE_DOWNLOAD_STATUS[repo_id]["status"] = parsed["status"]
                if "progress" in parsed:
                    ACTIVE_DOWNLOAD_STATUS[repo_id]["progress"] = parsed["progress"]
                if "done" in parsed and parsed["done"]:
                    ACTIVE_DOWNLOAD_STATUS[repo_id]["done"] = True
                if "error" in parsed:
                    ACTIVE_DOWNLOAD_STATUS[repo_id]["error"] = parsed["error"]
            except json.JSONDecodeError:
                if "Error" in line or "Traceback" in line:
                    ACTIVE_DOWNLOAD_STATUS[repo_id]["error"] = line

        process.stdout.close()
        process.wait()
        
        if process.returncode != 0:
            ACTIVE_DOWNLOAD_STATUS[repo_id]["error"] = f"Download failed. Exit Code: {process.returncode}"
    except Exception as e:
        logger.error(f"Download thread error for {repo_id}: {str(e)}")
        ACTIVE_DOWNLOAD_STATUS[repo_id]["error"] = str(e)
    finally:
        ACTIVE_DOWNLOAD_PROCESSES.pop(repo_id, None)
        # Instead of clearing the finished download, we mark it as done
        # so the frontend can see the result (frontend can delete it later or it can timeout)

def start_download_background(repo_id: str) -> dict:
    """Starts download_worker.py in the background as a subprocess."""
    parts = repo_id.strip().split('|')
    base_repo_id = parts[0]
    allow_patterns = parts[1] if len(parts) > 1 else None
    
    if not base_repo_id or ";" in base_repo_id or "&" in base_repo_id:
        return {"error": "ERR_INVALID_REPO"}
        
    if base_repo_id in ACTIVE_DOWNLOAD_PROCESSES:
        return {"error": "ERR_DOWNLOAD_FAILED"}

    import sys
    python_exe = sys.executable
    cmd = [python_exe, "-m", "ablite.download_worker", base_repo_id]
    if allow_patterns:
        cmd.extend(["--allow-patterns", allow_patterns])
    
    try:
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            bufsize=1 # Line buffered
        )
        ACTIVE_DOWNLOAD_PROCESSES[base_repo_id] = process
        ACTIVE_DOWNLOAD_STATUS[base_repo_id] = {
            "repo_id": base_repo_id,
            "status": "status_starting",
            "progress": 0,
            "done": False,
            "error": None
        }
        
        thread = threading.Thread(target=_download_worker_thread, args=(base_repo_id, process))
        thread.daemon = True
        thread.start()
        
        return {"status": "started", "repo_id": base_repo_id}

    except Exception as e:
        logger.error(f"Failed to start download process: {str(e)}")
        return {"error": str(e)}

def get_active_downloads() -> List[Dict[str, Any]]:
    """Returns ongoing or recently finished downloads."""
    # We could do a simple cleanup of finished/errored ones here
    # But it's better to keep the done ones for a while so the UI sees 100%.
    # Returning all for now.
    return list(ACTIVE_DOWNLOAD_STATUS.values())

def clear_download_status(repo_id: str):
    """Deletes finished download status from memory."""
    if repo_id in ACTIVE_DOWNLOAD_STATUS and (ACTIVE_DOWNLOAD_STATUS[repo_id].get("done") or ACTIVE_DOWNLOAD_STATUS[repo_id].get("error")):
        del ACTIVE_DOWNLOAD_STATUS[repo_id]
        return True
    return False

def cancel_download(repo_id: str) -> bool:
    """Cancels an ongoing download."""
    base_repo_id = repo_id.split('|')[0]
    if base_repo_id in ACTIVE_DOWNLOAD_PROCESSES:
        process = ACTIVE_DOWNLOAD_PROCESSES[base_repo_id]
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
        ACTIVE_DOWNLOAD_PROCESSES.pop(base_repo_id, None)
        return True
    return False

def delete_model(repo_id: str) -> bool:
    """Completely deletes a downloaded model from the HuggingFace cache."""
    base_repo_id = repo_id.split('|')[0]
    try:
        import shutil
        from huggingface_hub import scan_cache_dir
        
        # If it's downloading, cancel it first
        cancel_download(base_repo_id)
        
        hf_cache_info = scan_cache_dir()
        for repo in hf_cache_info.repos:
            if repo.repo_id == base_repo_id:
                shutil.rmtree(repo.repo_path)
                return True
        return False
    except Exception as e:
        logger.error(f"Error occurred while deleting model: {str(e)}")
        return False
