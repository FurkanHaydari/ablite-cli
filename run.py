import argparse
from pathlib import Path

from huggingface_hub import snapshot_download
import mlx.core as mx
from mlx_vlm import generate, load
from mlx_vlm.prompt_utils import apply_chat_template

def main():
    parser = argparse.ArgumentParser(description="Run Abliterated Model")
    parser.add_argument("-m", "--message", type=str, required=True, help="The prompt message to send to the model")
    args = parser.parse_args()

    # MacBook'un çökmesini önlemek için MLX'in maksimum kullanabileceği RAM miktarını kısıtlıyoruz
    # Sizin cihazınız 24 GB RAM'e sahip. İşletim sistemine pay bırakmak için MLX'e 19 GB (yaklaşık) limit koyalım.
    limit = 19 * 1024 * 1024 * 1024
    mx.set_cache_limit(limit)
    mx.set_memory_limit(limit)

    repo_id = "PocketAiHub/Qwen3.8-27B-Abliterated-MLX"
    variant = "4bit"  # "2bit", "4bit", "6bit", "8bit", or "bf16"

    snapshot = Path(snapshot_download(repo_id, allow_patterns=[f"{variant}/*"]))
    model, processor = load(str(snapshot / variant))

    prompt = apply_chat_template(
        processor,
        model.config,
        args.message,
        num_images=0,
        enable_thinking=False,
    )
    result = generate(
        model,
        processor,
        prompt,
        max_tokens=2048,
        temperature=0.7,
        enable_thinking=False,
        verbose=True,
    )
    # verbose=True olduğu için çıktı zaten ekrana akacak
    print("\n\nModelin cevabı tamamlandı.")

if __name__ == "__main__":
    main()
