import os
import json
import uvicorn
from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from ablite.db import (get_all_conversations, create_conversation, 
                       get_messages, add_message, delete_conversation, update_conversation_title, init_db)
from ablite.crypto import init_session, wipe_session, is_unlocked
from ablite.model_runner import generate_chat_stream

from typing import Optional

# Path to static files
STATIC_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "frontend")

app = FastAPI(title="Ablite Web")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Authentication Models
class LoginRequest(BaseModel):
    password: str

class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None
    thinking: bool = False

# Encryption Lock Check
def require_auth():
    if not is_unlocked():
        raise HTTPException(status_code=401, detail="ERR_INVALID_PASSWORD")

@app.get("/api/auth/status")
def auth_status():
    """Checks whether the server is locked."""
    return {"unlocked": is_unlocked()}

@app.post("/api/auth/login")
def login(req: LoginRequest):
    # For simplicity, we are keeping the salt fixed.
    salt = "a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4"
    init_session(req.password, salt)
    
    from ablite.db import get_verify_token, set_verify_token
    from ablite.crypto import encrypt_data, decrypt_data
    
    token = get_verify_token()
    if not token:
        # First login: Generate a token to verify the password later
        set_verify_token(encrypt_data("ABLITE_VALID"))
        return {"status": "ok", "message": "Initial password has been set and system unlocked."}
    else:
        try:
            val = decrypt_data(token)
            if val == "ABLITE_VALID":
                return {"status": "ok", "message": "System unlocked."}
            else:
                wipe_session()
                return {"error": "ERR_INVALID_PASSWORD"}
        except Exception:
            wipe_session()
            return {"error": "ERR_INVALID_PASSWORD"}

@app.post("/api/auth/logout")
def logout():
    wipe_session()
    return {"status": "ok", "message": "System locked. Key wiped from memory."}

@app.post("/api/auth/wipe")
def reset_database():
    """Wipes the entire database and resets the system if the password is forgotten."""
    wipe_session()
    from ablite.config import config
    if os.path.exists(config["db_path"]):
        os.remove(config["db_path"])
    init_db() # Create new empty database
    return {"status": "ok", "message": "All data deleted and system reset."}


@app.get("/api/conversations", dependencies=[Depends(require_auth)])
def list_conversations():
    return get_all_conversations()

@app.delete("/api/conversations/{conv_id}", dependencies=[Depends(require_auth)])
def del_conversation(conv_id: str):
    delete_conversation(conv_id)
    return {"status": "ok"}

@app.get("/api/conversations/{conv_id}/messages", dependencies=[Depends(require_auth)])
def get_conv_messages(conv_id: str):
    return get_messages(conv_id)

@app.get("/api/memory", dependencies=[Depends(require_auth)])
async def get_memory_stats():
    import psutil
    import os
    import threading
    import time
    
    mem = psutil.virtual_memory()
    
    # Calculate used memory properly based on available memory
    # (mem.used is often misleading on macOS/Linux due to cached/wired memory)
    used_bytes = mem.total - mem.available
    total_gb = mem.total / (1024 ** 3)
    used_gb = used_bytes / (1024 ** 3)
    
    # Calculate exact percentage based on the used bytes
    calculated_percent = (used_bytes / mem.total) * 100 if mem.total > 0 else 0
    
    if calculated_percent >= 99.0:
        def shutdown():
            time.sleep(2)
            os._exit(1)
        threading.Thread(target=shutdown).start()
        return {"total": round(total_gb, 2), "used": round(used_gb, 2), "percent": calculated_percent, "exit": True}
        
    return {"total": round(total_gb, 2), "used": round(used_gb, 2), "percent": calculated_percent, "exit": False}

@app.get("/api/models", dependencies=[Depends(require_auth)])
def api_models():
    from ablite.download_manager import get_downloaded_models
    return get_downloaded_models()

class ModelSelectRequest(BaseModel):
    repo_id: str

@app.post("/api/model/unload", dependencies=[Depends(require_auth)])
def api_unload_model():
    from ablite.model_runner import unload_model
    import ablite.model_runner as runner_module
    import gc
    try:
        unload_model()
        runner_module._runner = None
        gc.collect()
        return {"status": "ok", "message": "Model unloaded from RAM"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/config/model", dependencies=[Depends(require_auth)])
def set_active_model(req: ModelSelectRequest):
    from ablite.config import config, save_config
    from ablite.model_runner import unload_model
    import ablite.model_runner as runner_module
    
    current_repo_id = config.get("model_repo_id", "")
    
    if req.repo_id != current_repo_id:
        try:
            unload_model()
            runner_module._runner = None
        except Exception as e:
            print(f"Failed to unload previous model: {e}")

    # Determine model type and gguf_file by inspecting cache
    base_repo_id = req.repo_id.split('|')[0]
    from huggingface_hub import scan_cache_dir
    from pathlib import Path
    
    model_type = "mlx"
    gguf_file = ""
    
    try:
        cache = scan_cache_dir()
        for repo in cache.repos:
            if repo.repo_id == base_repo_id and repo.revisions:
                latest_rev = sorted(repo.revisions, key=lambda r: r.last_modified, reverse=True)[0]
                path = Path(latest_rev.snapshot_path)
                gguf_files = list(path.glob("**/*.gguf"))
                
                if gguf_files:
                    model_type = "gguf"
                    variant = req.repo_id.split('|')[1] if '|' in req.repo_id else ""
                    if variant.endswith('.gguf'):
                        gguf_file = variant
                    else:
                        gguf_file = gguf_files[0].name
                break
    except Exception as e:
        print(f"Error scanning cache for model type: {e}")

    config["model_repo_id"] = req.repo_id
    config["model_type"] = model_type
    config["gguf_file"] = gguf_file
    save_config(config)
    return {"status": "ok", "message": f"Model updated: {req.repo_id}"}

@app.get("/api/config", dependencies=[Depends(require_auth)])
def get_config():
    from ablite.config import config
    return {"model_repo_id": config.get("model_repo_id", "")}

class DownloadRequest(BaseModel):
    repo_id: str

@app.post("/api/models/download", dependencies=[Depends(require_auth)])
def download_model(req: DownloadRequest):
    from ablite.download_manager import start_download_background
    return start_download_background(req.repo_id)

@app.get("/api/models/download-status", dependencies=[Depends(require_auth)])
def get_download_status():
    from ablite.download_manager import get_active_downloads
    return get_active_downloads()

@app.post("/api/models/download-status/clear", dependencies=[Depends(require_auth)])
def clear_download_status(req: DownloadRequest):
    from ablite.download_manager import clear_download_status as cds
    success = cds(req.repo_id)
    return {"status": "ok" if success else "not_found"}

@app.post("/api/models/cancel-download", dependencies=[Depends(require_auth)])
def api_cancel_download(req: DownloadRequest):
    from ablite.download_manager import cancel_download
    success = cancel_download(req.repo_id)
    return {"status": "ok" if success else "not_found", "canceled": success}

@app.post("/api/models/delete", dependencies=[Depends(require_auth)])
def api_delete_model(req: DownloadRequest):
    from ablite.download_manager import delete_model
    success = delete_model(req.repo_id)
    return {"status": "ok" if success else "error", "deleted": success}

@app.post("/api/chat", dependencies=[Depends(require_auth)])
def chat_stream(req: ChatRequest):
    """Receives the user message, applies RAG, streams the model."""
    conv_id = req.conversation_id
    is_new_conversation = False
    
    if not conv_id:
        title = req.message[:30] + "..." if len(req.message) > 30 else req.message
        conv_id = create_conversation(title)
        is_new_conversation = True
        
    user_msg_id = add_message(conv_id, "user", req.message)
    
    def event_stream():
        from ablite.rag import update_message_embedding
        # Save user embedding in the background
        update_message_embedding(user_msg_id, req.message)
        
        full_response = ""
        success = False
        # Let's throw the created/valid conv_id at the very beginning so the frontend knows
        yield f"data: {json.dumps({'conv_id': conv_id})}\n\n"
        
        # Stream in SSE (Server-Sent Events) Format
        try:
            for item in generate_chat_stream(req.message, conv_id, thinking=req.thinking):
                if isinstance(item, dict) and "status" in item:
                    # Status message
                    yield f"data: {json.dumps({'status': item['status']})}\n\n"
                else:
                    # Token text
                    full_response += item
                    # SSE format: data: <text>\n\n
                    yield f"data: {json.dumps({'token': item})}\n\n"
                
            import re
            clean_response = full_response
            if '</think>' in full_response:
                # Strips everything from start up to </think>, even if <think> is missing
                clean_response = re.sub(r'^(?:<think>)?.*?</think>', '', full_response, flags=re.DOTALL).strip()
            elif full_response.strip().startswith('<think>'):
                # Truncated response that never closed the think tag
                clean_response = ""
            
            # Save to the system when finished
            bot_msg_id = add_message(conv_id, "assistant", clean_response)
            update_message_embedding(bot_msg_id, clean_response)
            
            success = True
            yield f"data: {json.dumps({'done': True, 'conversation_id': conv_id})}\n\n"
        except Exception as e:
            import traceback
            traceback.print_exc()
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
        finally:
            if not success:
                # If the model crashed, was stopped, or connection closed, clean up the DB
                if is_new_conversation:
                    from ablite.db import delete_conversation
                    delete_conversation(conv_id)
                else:
                    from ablite.db import delete_message
                    delete_message(user_msg_id)
            
    return StreamingResponse(event_stream(), media_type="text/event-stream")

@app.delete("/api/conversations/{conv_id}/last_pair", dependencies=[Depends(require_auth)])
def api_delete_last_pair(conv_id: str):
    from ablite.db import get_messages, delete_message
    msgs = get_messages(conv_id)
    if not msgs:
        return {"status": "ok"}
    
    last = msgs[-1]
    delete_message(last["id"])
    
    if last["role"] == "assistant" and len(msgs) >= 2:
        prev = msgs[-2]
        if prev["role"] == "user":
            delete_message(prev["id"])
            
    return {"status": "ok"}

# Serve frontend files
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.get("/")
def serve_index():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))

def start():
    """CLI command that starts the application (ablite start)"""
    import webbrowser
    import logging
    
    # Prevent /api/memory requests from cluttering the logs
    class EndpointFilter(logging.Filter):
        def filter(self, record: logging.LogRecord) -> bool:
            msg = record.getMessage()
            return msg.find("/api/memory") == -1 and msg.find("/api/models/download-status") == -1
            
    logging.getLogger("uvicorn.access").addFilter(EndpointFilter())
    
    port = 8000
    url = f"http://localhost:{port}"
    print(f"🚀 Ablite Web Server starting: {url}")
    
    # Auto-unload watchdog thread (2 minutes inactivity)
    import threading
    import time
    from ablite.model_runner import unload_model
    import ablite.model_runner as runner
    
    def auto_unload_watchdog():
        while True:
            time.sleep(30)
            try:
                runner.check_and_auto_unload()
            except Exception as e:
                print(f"Error during auto-unload: {e}")
                        
    watchdog = threading.Thread(target=auto_unload_watchdog, daemon=True)
    watchdog.start()
    
    # webbrowser.open(url) # Automatically open browser if you want
    uvicorn.run("ablite.main:app", host="127.0.0.1", port=port, log_level="info")

if __name__ == "__main__":
    start()
