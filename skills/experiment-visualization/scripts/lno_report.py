"""Read a trusted ElasticLNO run from the current repository. Write only HTML."""
import argparse
import base64
from datetime import datetime, timedelta
import json
from pathlib import Path
import random
import re
import sys

import numpy as np
import torch
import yaml


def choose(train, validation, test, seed=42):
    # Check whole pools before sampling so even hidden overlaps are caught.
    pools = {"训练集": train, "测试集": test, "验证集": validation}
    used, groups = set(), []
    for name, pool in pools.items():
        if len(pool) != len(set(pool)) or used.intersection(pool):
            raise ValueError(f"{name} 存在重复或跨集合 ID")
        used.update(pool)
        ids = sorted(pool)
        if len(ids) > 5:
            ids = sorted(random.Random(seed).sample(ids, 5))
        groups.append(dict(name=name, count=len(pool), ids=ids))
    return groups


def sanitize(obj):
    if isinstance(obj, dict):
        return {str(k): ("[已隐藏]" if re.search(
            r"password|passwd|secret|token|api[_-]?key|access[_-]?key|private[_-]?key|credential|authorization|cookie",
            str(k), re.I) else sanitize(v)) for k, v in obj.items()}
    if isinstance(obj, (tuple, list)):
        return [sanitize(v) for v in obj]
    if isinstance(obj, str) and re.search(r"://[^/\s]*@|://\S*\?|BEGIN .*PRIVATE KEY", obj, re.I):
        return "[已隐藏]"
    return obj


def encode(values):
    return base64.b64encode(values.tobytes()).decode("ascii")


@torch.inference_mode()
def collect(args):
    sys.path.insert(0, str(Path.cwd()))
    from scripts.elastic_lno_data import Wavefields, model_ids, EXCLUDED, split_frames
    from scripts.lno_elastic import ElasticLNO
    from scripts.visualize_lno import raster

    run = args.run
    state = torch.load(run / "last.pt", map_location="cpu")
    cfg, step = state["config"], state["step"]
    c, tr = cfg["custom"], cfg["training"]
    warnings = []
    snapshot = run / "config.yaml"
    if snapshot.exists() and yaml.safe_load(snapshot.read_text()) != cfg:
        warnings.append("config.yaml 与检查点不一致，展示检查点中的配置。")
    torch.set_num_threads(tr.get("cpu_threads", 4))
    data = Wavefields(c["data_dir"], c.get("conditions"))
    test = model_ids(c["test_models"]) if c.get("test_models") else []
    origin = "配置 test_models" if test else "未指定测试 ID，待补充"
    if args.test_ids:
        if test and not set(args.test_ids).issubset(test):
            raise ValueError("指定 ID 不在已配置的测试集内")
        test, origin = args.test_ids, "用户指定 ID"
    train, val = model_ids(c["train_models"]), model_ids(c["val_models"])
    groups = choose(train, val, test)
    for i in test:
        if (i in EXCLUDED or not 0 <= i < len(data.source)
                or not any(lo <= i < hi for lo, hi, _ in data.shards)):
            raise ValueError(f"无效测试 ID {i}")
    frames = list(range(len(data.t)))
    labels = [""] * len(frames)
    names = dict(seen="已监督", interpolation="时间插值", extrapolation="时间外推")
    for key, indices in split_frames(data.t, c["train_frames"]).items():
        for t in indices:
            labels[t] = names[key]
    logs = run / "metrics.jsonl"
    rows = []
    if logs.exists():
        with logs.open() as fp:
            rows = [json.loads(line) for line in fp if line.strip()]
        rows = [r for r in rows if r["step"] <= step]
    for r in rows:
        if "times_s" in r:
            np.testing.assert_allclose(data.t, r["times_s"])
        if "validation" in r and set(r["validation"]["ids"]) != set(val):
            raise ValueError("验证日志与检查点的模型 ID 不一致")
    if rows and min(r["step"] for r in rows) > 1:
        warnings.append("日志未覆盖训练起点，仅展示当前记录区间。")

    def series(key):
        return [[r["step"], r[key]] for r in rows if r.get(key) is not None]

    grad = next((k for k in ("grad_norm_pre_clip", "grad_norm", "gradient_norm",
                              "grad_norm_post_clip") if series(k)), "grad_norm")
    duration = next((f'{r["elapsed_s"]:.1f} s（日志区间）' for r in reversed(rows)
                     if r["step"] == step and r.get("elapsed_s") is not None), None)
    if duration is None and snapshot.exists() and rows and rows[-1]["step"] == step:
        start, end = snapshot.stat().st_mtime, (run / "last.pt").stat().st_mtime
        stamp = datetime.fromtimestamp(start).astimezone()
        if (run.name[:-6].endswith(stamp.strftime("_%Y%m%d_%H%M%S_"))
                and abs(logs.stat().st_mtime - end) < 60 and end > start):
            duration = f"约 {timedelta(seconds=round(end - start))}"
            warnings.append(f"本段耗时按文件时间估算，含验证与保存。config.yaml {stamp:%Y-%m-%d %H:%M:%S %z}"
                            f" 至 last.pt {datetime.fromtimestamp(end):%Y-%m-%d %H:%M:%S}。")
    model = ElasticLNO(condition_dim=data.dim, **cfg["arch"])
    model.load_state_dict(state["model"])
    model.eval()
    total = sum(p.numel() for p in model.parameters())
    active = sum(p.numel() for p in model.parameters() if p.requires_grad)
    meridian = args.slice
    section = np.arange(len(data.x)).reshape(16, -1)[[meridian, meridian + 8]].ravel()
    angle = meridian * 22.5
    phi = np.deg2rad(angle)
    xy = data.x[section] @ np.array([[np.cos(phi), 0], [np.sin(phi), 0], [0, 1]])
    cases = {}
    for group in groups:
        for i in group["ids"]:
            (h, src, xyz, t, cond), y = data.batch([i], section, frames, "cpu")
            pred = torch.cat([model(h, src, x, t, cond) for x in xyz.split(1024)], dim=2)
            if y.shape != pred.shape or y.shape != (1, len(frames), len(section), 3):
                raise ValueError(f"ID {i} 的真值与预测维度不匹配")
            fields = torch.stack([y[0], pred[0], (pred-y)[0]]).numpy()
            if not np.isfinite(fields).all():
                raise ValueError(f"ID {i} 有非有限值")
            # One buffer per sample/component, [ground truth, prediction, residual] x T x P.
            cases[i] = [dict(limit=float(abs(f).max()), p995=float(np.quantile(abs(f), .995)),
                             values=encode(f.astype("<f4")))
                        for f in np.moveaxis(fields, -1, 0)]
    summary = {
        "参数量 · 总计 / 可训练": f"{total:,} / {active:,}",
        "Step · 实际 / 计划": f"{step:,} / {tr['max_steps']:,}",
        "本段训练耗时": duration or "未记录",
        "采样点 · 训练 / 验证": f"{tr['points']:,} / {tr['val_points']:,}",
        "全场 / 当前剖面点数": f"{len(data.x):,} / {len(section):,}",
        "切片 · 16 个半片 / 8 个剖面": f"{angle:g}° + {angle+180:g}°",
        "帧数 · 总计 / 监督": f"{len(frames)} / {len(c['train_frames'])}",
        "AdamW · 学习率 / Batch": f"{tr['lr']} / {tr['batch_size']}",
    }
    return dict(run=run.resolve().name, model=type(model).__name__, name=c["name"],
                summary=summary, config=sanitize(cfg), warnings=warnings, origin=origin,
                yaml=yaml.safe_dump(sanitize(cfg), allow_unicode=True, sort_keys=False),
                times=data.t.tolist(), labels=labels, components=["ux", "uy", "uz"],
                groups=groups, cases=cases, grid=encode(raster(xy, 320)), points=len(section),
                loss=series("loss"), gradient=series(grad), gradName=grad)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--test-ids", type=int, nargs="+")
    parser.add_argument("--slice", type=int, default=0, choices=range(8))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    out = args.output or args.run / "visualization" / "report.html"
    if out.suffix.lower() != ".html" or out.exists():
        parser.error("请用 --output 指定未占用的 .html 文件")
    data = collect(args)
    template = Path(__file__).resolve().parents[1] / "assets" / "report.html"
    payload = json.dumps(data, allow_nan=False, ensure_ascii=False, separators=(",", ":"))
    out.parent.mkdir(exist_ok=True, parents=True)
    with out.open("x", encoding="utf-8") as fp:
        fp.write(template.read_text(encoding="utf-8").replace("__REPORT__", payload.replace("<", r"\u003c")))
    print(out.resolve(), data["groups"], len(data["times"]), "frames")


if __name__ == "__main__":
    main()
