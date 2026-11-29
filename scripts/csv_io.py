"""
csv_io.py: 读写带元信息头的实验结果csv. 如有需要, skill可将本脚本函数复制到`utils.py`里.
文件格式(元信息以 `# key: value` 开头, 后接标准 csv): (例子如下)
    # caption: 对比基线模型在测试集上的F1分数 (mean±std over 3 seeds).
    # config: configs/main.yaml; seeds=[42,43,44]
    # analysis: 本方法在2/3数据集上优于最强基线; ...
    ...
"""
from pathlib import Path
import pandas as pd

META_KEYS = ("caption", "config", "analysis")  # 固定顺序写出

def write_results(df: pd.DataFrame, path: str | Path, caption: str, config: str,
                  analysis: str = "TODO") -> Path:
    """写入结果表: 先写元信息头, 再写数据.
    Args:
        df: 结果数据, 列依据实验设计(推荐长格式).
        path: 输出 csv 路径, 一般位于 results/.
        caption: 自洽的表格标题.
        config: 参数配置摘要(配置文件路径, seeds, 选择规则等).
        analysis: 结果分析; 结果产生前可留 TODO, 之后用 update_meta 填写.
    Returns:
        实际保存路径.
    """
    if not caption.strip():
        raise ValueError("caption 不能为空")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    meta = {"caption": caption, "config": config, "analysis": analysis}
    with path.open("w", encoding="utf-8", newline="") as f:
        for k in META_KEYS:
            f.write(f"# {k}: {' '.join(str(meta[k]).split())}\n")  # 压成单行, 避免破坏格式
        df.to_csv(f, index=False)
    return path


def read_results(path: str | Path) -> tuple[pd.DataFrame, dict[str, str]]:
    """读取结果表及其元信息.
    Args:
        path: csv 路径.
    Returns:
        (df, meta): 数据表; 元信息字典 {caption, config, analysis}.
    """
    meta = {}
    with Path(path).open(encoding="utf-8") as f:
        for line in f:
            if not line.startswith("#"):
                break  # 元信息只出现在文件头
            key, _, val = line[1:].partition(":")
            meta[key.strip()] = val.strip()
    df = pd.read_csv(path, comment="#")
    return df, meta


def update_meta(path: str | Path, **fields: str) -> Path:
    """更新元信息(如结果产生后补写 analysis), 数据部分不变.
    Args:
        path: csv 路径.
        **fields: 需更新的元信息, 键须属于 META_KEYS.
    Returns:
        保存路径.
    """
    df, meta = read_results(path)
    meta.update(fields)
    return write_results(df, path, meta["caption"], meta["config"], meta["analysis"])


def append_results(df: pd.DataFrame, path: str | Path, **meta: str) -> Path:
    """追加结果行(多 seed / 断点续跑时逐次写入); 文件不存在则新建.
    Args:
        df: 待追加的结果行, 列须与已有文件一致.
        path: csv 路径.
        **meta: 新建文件时所需元信息 caption/config(/analysis).
    Returns:
        保存路径.
    """
    path = Path(path)
    if not path.exists():
        return write_results(df, path, **meta)
    df.to_csv(path, mode="a", header=False, index=False)  # 只追加数据行, 元信息不变
    return path
