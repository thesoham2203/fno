import os
from pathlib import Path
os.environ["HF_HOME"] = r"D:\fno\research\.hf_cache"
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
os.environ["HF_HUB_DISABLE_XET"] = "1"

import time
import numpy as np
from huggingface_hub import hf_hub_download
from chronos import Chronos2Pipeline

Path(os.environ["HF_HOME"]).mkdir(parents=True, exist_ok=True)
t0 = time.time()
print("Fetching config.json...", flush=True)
hf_hub_download("amazon/chronos-2", "config.json")
print("Fetching model.safetensors (~478MB)...", flush=True)
hf_hub_download("amazon/chronos-2", "model.safetensors")
print(f"Downloaded weights in {time.time() - t0:.2f}s", flush=True)

t_load = time.time()
pipe = Chronos2Pipeline.from_pretrained("amazon/chronos-2", device_map="cpu", local_files_only=True)
print(f"Loaded Chronos-2 on CPU in {time.time() - t_load:.2f}s", flush=True)

rng = np.random.default_rng(42)
batch_univ = [rng.normal(-9.0, 1.0, size=512).astype(np.float32) for _ in range(32)]
t1 = time.time()
q_u, m_u = pipe.predict_quantiles(batch_univ, prediction_length=21, context_length=512, batch_size=32)
dt_u = time.time() - t1
print(f"Univariate 32 windows x 21d: {dt_u:.2f}s ({dt_u/32*1000:.1f} ms/window), shape={m_u[0].shape}", flush=True)

batch_cov = [
    {"target": rng.normal(-9.0, 1.0, size=512).astype(np.float32),
     "past_covariates": {"log_vix": rng.normal(2.7, 0.2, size=512).astype(np.float32)}}
    for _ in range(32)
]
t2 = time.time()
q_c, m_c = pipe.predict_quantiles(batch_cov, prediction_length=21, context_length=512, batch_size=32)
dt_c = time.time() - t2
print(f"Covariate  32 windows x 21d: {dt_c:.2f}s ({dt_c/32*1000:.1f} ms/window), shape={m_c[0].shape}", flush=True)
