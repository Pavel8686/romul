"""V4.0: замер tok/s для GGUF."""
import sys, time
from pathlib import Path
from llama_cpp import Llama

def main(path, n_threads=4, n_tokens=100):
    p = Path(path)
    print(f"Model: {p}, threads={n_threads}, max_tokens={n_tokens}")
    t0 = time.time()
    llm = Llama(model_path=str(p), n_ctx=2048, n_threads=n_threads,
                n_gpu_layers=0, verbose=False)
    print(f"Load: {time.time()-t0:.1f}s")
    t0 = time.time()
    out = llm.create_chat_completion(
        messages=[{"role": "user", "content": "Объясни, что такое CAPM, в 3 предложениях."}],
        max_tokens=n_tokens, temperature=0.3,
    )
    dt = time.time() - t0
    text = out["choices"][0]["message"]["content"]
    usage = out.get("usage", {})
    comp_tokens = usage.get("completion_tokens", len(text.split()))
    print(f"Generated {comp_tokens} tokens in {dt:.1f}s → {comp_tokens/dt:.1f} tok/s")
    print(f"\nТекст:\n{text}")

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "models/v4.0/saiga-7b.Q4_K_M.gguf"
    threads = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    main(path, threads)