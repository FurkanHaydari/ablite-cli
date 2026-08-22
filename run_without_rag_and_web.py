import argparse
from pathlib import Path

from huggingface_hub import snapshot_download
try:
    import mlx.core as mx
    from mlx_vlm import generate, load
    from mlx_vlm.prompt_utils import apply_chat_template
except ImportError:
    print("Error: This standalone script is designed for Apple Silicon (MLX) only.")
    print("Please use the main 'ablite' command for cross-platform GGUF support.")
    exit(1)

def main():
    parser = argparse.ArgumentParser(description="Run Abliterated Model")
    parser.add_argument("-m", "--message", type=str, required=True, help="The prompt message to send to the model")
    parser.add_argument("-t", "--think", action="store_true", help="Enable thinking mode")
    parser.add_argument("-r", "--repo", type=str, default="PocketAiHub/Qwen3.8-27B-Abliterated-MLX", help="HuggingFace Repo ID of the MLX model")
    args = parser.parse_args()

    # Limit MLX's maximum RAM usage to prevent MacBook crashes
    # Assuming your device has 24 GB RAM. We set a limit of 19 GB for MLX to leave headroom for the OS.
    limit = 19 * 1024 * 1024 * 1024
    mx.set_cache_limit(limit)
    mx.set_memory_limit(limit)

    # Example alternatives: "mlx-community/Llama-3.2-3B-Instruct-4bit"
    repo_id = args.repo
    variant = "4bit"  # "2bit", "4bit", "6bit", "8bit", or "bf16"

    snapshot = Path(snapshot_download(repo_id, allow_patterns=[f"{variant}/*"]))
    model, processor = load(str(snapshot / variant))

    prompt = apply_chat_template(
        processor,
        model.config,
        args.message,
        num_images=0,
        enable_thinking=args.think,
    )
    result = generate(
        model,
        processor,
        prompt,
        max_tokens=2048,
        temperature=0.7,
        enable_thinking=args.think,
        verbose=True,
    )
    # Output will flow to the screen because verbose=True
    print("\n\nModel response completed.")

if __name__ == "__main__":
    main()
