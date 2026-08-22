import sys
import json
import argparse
import threading
from tqdm.auto import tqdm as _tqdm
from huggingface_hub import snapshot_download

global_lock = threading.Lock()
active_bars = {}

class JsonTqdm(_tqdm):
    def __init__(self, *args, **kwargs):
        kwargs['disable'] = False
        super().__init__(*args, **kwargs)
        with global_lock:
            active_bars[id(self)] = self

    def update(self, n=1):
        super().update(n)
        with global_lock:
            byte_bars = [bar for bar in active_bars.values() if bar.total and bar.unit == 'B']
            it_bars = [bar for bar in active_bars.values() if bar.total and bar.unit == 'it']
            
            if byte_bars:
                total_n = sum(bar.n for bar in byte_bars)
                total_total = sum(bar.total for bar in byte_bars)
                percent = (total_n / total_total * 100) if total_total > 0 else 0
                sys.stdout.write(json.dumps({"status": "status_downloading", "progress": round(percent, 2)}) + "\n")
                sys.stdout.flush()
            elif it_bars:
                # If there is no byte bar, it means we are checking existing files (Fetching X files)
                bar = it_bars[0]
                percent = (bar.n / bar.total * 100) if bar.total > 0 else 0
                status = "status_verifying" if percent < 100 else "status_preparing"
                sys.stdout.write(json.dumps({"status": status, "progress": round(percent, 2)}) + "\n")
                sys.stdout.flush()

    def close(self):
        super().close()
        # We purposely do not remove it from active_bars so it still counts towards the overall total

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("repo_id")
    parser.add_argument("--allow-patterns", type=str, default=None)
    args = parser.parse_args()
    
    repo_id = args.repo_id.strip()
    if not repo_id or ";" in repo_id or "&" in repo_id:
        print(json.dumps({"error": "ERR_INVALID_REPO"}), flush=True)
        sys.exit(1)

    allow_patterns = args.allow_patterns

    try:
        sys.stdout.write(json.dumps({"status": "status_starting", "progress": 0}) + "\n")
        sys.stdout.flush()
        snapshot_download(repo_id, tqdm_class=JsonTqdm, allow_patterns=allow_patterns)
        print(json.dumps({"status": "download_completed", "progress": 100.0, "done": True}), flush=True)
    except Exception as e:
        print(json.dumps({"error": str(e)}), flush=True)
        sys.exit(1)

if __name__ == "__main__":
    main()
