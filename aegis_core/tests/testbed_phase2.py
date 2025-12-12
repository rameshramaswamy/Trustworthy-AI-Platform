import asyncio
import time
from aegis_core.serving.engine import ModelEngine

async def run_comparison():
    print("--- 🏁 Lazy XAI & JIT Benchmark ---")
    
    engine = ModelEngine()
    engine.load()
    
    # Dummy Data
    from PIL import Image
    import io
    img = Image.new('L', (224, 224), color=128)
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    img_bytes = buf.getvalue()
    txt = "Patient unstable"

    # Warmup
    await engine.predict(img_bytes, txt, generate_xai=False)

    # Test 1: Fast Path (JIT, No XAI)
    start = time.perf_counter()
    for _ in range(50):
        await engine.predict(img_bytes, txt, generate_xai=False)
    duration_fast = time.perf_counter() - start
    print(f"🚀 Fast Path (50 reqs): {duration_fast:.4f}s")
    print(f"   Avg Latency: {(duration_fast/50)*1000:.2f}ms")

    # Test 2: Slow Path (Standard, With XAI)
    # Clear cache to force re-compute
    engine.cache.clear()
    
    start = time.perf_counter()
    for _ in range(50):
        await engine.predict(img_bytes, txt, generate_xai=True)
    duration_slow = time.perf_counter() - start
    print(f"🐢 Slow Path (50 reqs): {duration_slow:.4f}s")
    print(f"   Avg Latency: {(duration_slow/50)*1000:.2f}ms")

    speedup = duration_slow / duration_fast
    print(f"\n⚡ Speedup Factor: {speedup:.2f}x")

if __name__ == "__main__":
    asyncio.run(run_comparison())