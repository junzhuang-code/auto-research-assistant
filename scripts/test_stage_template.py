"""
test_stage_template.py: 阶段验收测试写法示例. 复制为 tests/test_stage{N}.py 并按 MasterPrompt 修改.
约定:
- 每个测试函数对应 MasterPrompt 中一条验收标准, 命名 test_ac{阶段}_{序号}_<简述>, docstring引用标准原文.
- 只检查产出是否达标, 不重复检查上游阶段已验收内容.
- 运行: pytest tests/test_stage{N}.py -v; 结果写入 reports/stage{N}_report.md 的"验收结果".
"""
from pathlib import Path
import pandas as pd
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]  # 项目根目录 <ABBR>/
PROTOCOL = ROOT / "docs" / "protocol.md"

# ---------- 阶段 1 示例: 数据与实验协议 ----------
def test_ac1_1_cache_exists():
    """AC1.1: 预处理数据已缓存至 data/, 包含 train/val/test 三个划分."""
    for split in ("train", "val", "test"):
        assert (ROOT / "data" / f"{split}.parquet").exists(), f"缺少 {split} 划分"


def test_ac1_2_split_sizes():
    """AC1.2: 各划分样本数与 protocol.md 中记录一致 (此处以期望值示意)."""
    expected = {"train": 8000, "val": 1000, "test": 1000}  # 替换为 protocol 中的数值
    for split, n in expected.items():
        assert len(pd.read_parquet(ROOT / "data" / f"{split}.parquet")) == n


def test_ac1_3_protocol_fields():
    """AC1.3: protocol.md 含划分方式, 指标定义, 随机种子, 调参预算."""
    text = PROTOCOL.read_text(encoding="utf-8")
    for field in ("划分", "指标", "seeds", "tuning budget"):
        assert field in text, f"protocol.md 缺少: {field}"


# ---------- 阶段 2 示例: 训练框架 ----------
@pytest.mark.slow  # 需GPU时间较长的测试打标记, 可用 -m "not slow" 跳过
def test_ac2_1_smoke_test(tmp_path):
    """AC2.1: debug 模式下训练跑通, 训练 loss 下降, 且能从 last checkpoint 续训."""
    from src.run import run  # 统一入口, 返回训练日志 dict
    cfg = yaml.safe_load((ROOT / "configs" / "base.yaml").read_text())
    cfg["experiment"]["debug"], cfg["train"]["epochs"] = True, 2
    cfg["train"]["ckpt"]["dir"] = str(tmp_path)  # 测试产物不进入 results/
    log = run(cfg)
    assert log["train_loss"][-1] < log["train_loss"][0], "loss 未下降"
    assert (tmp_path / "last.pt").exists() and (tmp_path / "best.pt").exists()
    cfg["train"]["epochs"] = 3
    assert run(cfg)["start_epoch"] == 2, "未从 checkpoint 续训"


# ---------- 阶段 3/4 示例: 实验结果 ----------
@pytest.mark.parametrize("name", ["rq1_main", "ablation"])  # 替换为本项目结果表
def test_ac3_1_results_format(name):
    """AC3.1: 结果 csv 含 caption/config 元信息, 且覆盖全部 seeds."""
    from src.utils.csv_io import read_results
    df, meta = read_results(ROOT / "results" / f"{name}.csv")
    assert meta.get("caption") and meta.get("config")
    assert set(df["seed"]) == {42, 43, 44}


# ---------- 阶段 6 示例: 图片 ----------
def test_ac6_1_figures_pdf():
    """AC6.1: 每个作图脚本均产出对应 PDF."""
    scripts = sorted((ROOT / "src" / "plot").glob("fig_*.py"))
    assert scripts, "src/plot/ 下无作图脚本"
    for s in scripts:
        assert (ROOT / "results" / "figures" / f"{s.stem}.pdf").exists(), f"{s.stem}.pdf 未生成"
