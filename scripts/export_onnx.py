"""Export the risk model to ONNX, make an 8-bit copy, and check quality and speed (Phase 4.8).

    uv run --group ml --group export python scripts/export_onnx.py [--out models/onnx]

Writes risk_fp32.onnx and risk_int8.onnx (git-ignored). The check compares the PyTorch model with each ONNX
file on every dev text: largest score change, and how many policy decisions change (the model only matters
at the 0.90 "raise a weak signal" line and for the model-only baselines at 0.4 / 0.7).
Target: 8-bit changes no more than 1 point (1%) of decisions.
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

LINES = (0.4, 0.7, 0.9)


def dev_texts() -> list[str]:
    out = []
    for name in ("dev_all", "guide_examples", "harmless_twins", "fresh_v2"):
        for line in (ROOT / "tests" / "data" / f"{name}.jsonl").read_text(encoding="utf-8").splitlines():
            t = json.loads(line)["text"]
            if t.strip():
                out.append(t)
    return out


def export(out: Path) -> tuple[Path, Path]:
    import torch

    from app.models.risk_model import RiskModel

    m = RiskModel()
    if m.load().value != "ready":
        raise SystemExit(f"model failed to load: {m.error}")
    merged = m.model.merge_and_unload() if hasattr(m.model, "merge_and_unload") else m.model
    merged = merged.to("cpu").float().eval()
    tok, temperature = m.tokenizer, m.temperature
    del m
    import gc

    gc.collect()
    out.mkdir(parents=True, exist_ok=True)
    fp32 = out / "risk_fp32.onnx"
    ids = torch.tensor([[0, 100, 200, 2]], dtype=torch.long)
    mask = torch.ones_like(ids)
    torch.onnx.export(merged, (ids, mask), str(fp32), input_names=["input_ids", "attention_mask"],
                      output_names=["logits"], opset_version=17, dynamo=False,
                      # Folding turns transpose(weight) into a plain weight; without it the 8-bit pass skips every
                      # encoder matrix (measured: the int8 file stayed 509 MB and no faster).
                      do_constant_folding=True,
                      dynamic_axes={"input_ids": {0: "batch", 1: "seq"}, "attention_mask": {0: "batch", 1: "seq"},
                                    "logits": {0: "batch"}})
    del merged
    gc.collect()
    from onnxruntime.quantization import QuantType, quantize_dynamic

    int8 = out / "risk_int8.onnx"
    quantize_dynamic(str(fp32), str(int8), weight_type=QuantType.QInt8)
    tok.save_pretrained(out / "tokenizer")
    (out / "temperature.txt").write_text(str(temperature), encoding="utf-8")
    return fp32, int8

def largest_weights(path: Path, top: int = 4) -> list[str]:
    """Biggest stored tensors with their type, to see what keeps the 8-bit file large."""
    import onnx

    m = onnx.load(str(path), load_external_data=False)
    sizes = []
    for t in m.graph.initializer:
        n = 1
        for d in t.dims:
            n *= d
        sizes.append((n * onnx.helper.tensor_dtype_to_np_dtype(t.data_type).itemsize, t.name, t.data_type))
    sizes.sort(reverse=True)
    return [f"{name} {onnx.TensorProto.DataType.Name(dt)} {b / 2**20:.0f} MB" for b, name, dt in sizes[:top]]


def float_matrices(path: Path) -> int:
    """2-D float weights of 64x64 or more. In the 8-bit file this should be 0."""
    import onnx

    m = onnx.load(str(path), load_external_data=False)
    return sum(1 for t in m.graph.initializer
               if t.data_type == onnx.TensorProto.FLOAT and len(t.dims) == 2 and t.dims[0] * t.dims[1] >= 4096)



def compare(out: Path) -> dict:
    from app.models.onnx_model import OnnxRiskModel
    from app.models.risk_model import RiskModel

    texts = dev_texts()
    ref = RiskModel()
    ref.load()
    temp = float((out / "temperature.txt").read_text())
    ref_scores = [ref.predict(t) for t in texts]
    res: dict = {"n_texts": len(texts), "files_mb": {}, "models": {}}
    for name in ("risk_fp32", "risk_int8"):
        p = out / f"{name}.onnx"
        res["files_mb"][name] = round(p.stat().st_size / 2**20, 1)
        res.setdefault("largest_weights", {})[name] = largest_weights(p)
        res.setdefault("float_matrices", {})[name] = float_matrices(p)
        om = OnnxRiskModel(p, out / "tokenizer", temp)
        if om.load().value != "ready":
            res["models"][name] = {"error": om.error}
            continue
        sc = [om.predict(t) for t in texts]
        diffs = [abs(a - b) for a, b in zip(sc, ref_scores, strict=True)]
        flips = {str(x): sum((a >= x) != (b >= x) for a, b in zip(sc, ref_scores, strict=True)) for x in LINES}
        t500 = ("apna OTP bhej dein " * 30)[:500]
        lat = []
        for _ in range(20):
            t0 = time.perf_counter()
            om.predict(t500)
            lat.append(time.perf_counter() - t0)
        lat.sort()
        res["models"][name] = {"max_abs_diff": round(max(diffs), 4), "mean_abs_diff": round(statistics.mean(diffs), 5),
                               "decision_flips": flips, "flip_rate_max": round(max(flips.values()) / len(texts), 4),
                               "p50_ms_500_chars": round(lat[10] * 1000, 1), "p95_ms_500_chars": round(lat[18] * 1000, 1)}
    t500 = ("apna OTP bhej dein " * 30)[:500]
    lat = []
    for _ in range(20):
        t0 = time.perf_counter()
        ref.predict(t500)
        lat.append(time.perf_counter() - t0)
    lat.sort()
    res["models"]["pytorch"] = {"p50_ms_500_chars": round(lat[10] * 1000, 1), "p95_ms_500_chars": round(lat[18] * 1000, 1)}
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=ROOT / "models" / "onnx")
    ap.add_argument("--skip-export", action="store_true")
    a = ap.parse_args()
    os.environ.setdefault("TMPDIR", str(a.out))
    if not a.skip_export:
        export(a.out)
    print(json.dumps(compare(a.out), indent=1))


if __name__ == "__main__":
    main()
