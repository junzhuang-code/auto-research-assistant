# Auto Research Assistant (autoRA)

一个面向AI研究项目的 Agent Skill: 依据你写好的**执行文档**, 让AI编程工具 (Claude Code 或 Codex) 规划项目, 并按阶段门控逐步实现, 从数据处理, 实验, 作图一直到论文撰写与审稿申辩.

An Agent Skill that turns a research execution document into a stage-gated project: AI plans the project, implements it stage by stage, and pauses for human review after each stage.

## 它做什么
- **项目规划:** 读取执行文档, 列出待确认问题, 生成主提示文本`MasterPrompt.md`与统一的项目骨架.
- **阶段门控实现:** 每个阶段结束时运行验收测试, 写阶段报告, 然后停下等你确认. 未经确认不会进入下一阶段; 跨会话从`reports/STATUS.md`记录的检查点继续.
- **实验规范:** YAML配置继承, 固定seed, 断点续训, 基线与本文方法共用同一数据划分, 调参预算与评估代码.
- **作图:** 统一的会议尺寸与配色 (色盲友好); 模型机制图用 python-pptx 绘制, 输出可编辑的pptx与矢量PDF.
- **论文与申辩 (可选):** 按章节撰写LaTeX论文并复核, 压缩篇幅; 审稿意见公布后按流程完成意见诊断, 回应策略, 补实验设计, 申辩撰写与AC总结.

## 阶段一览
| 阶段 | 内容 | 主要产出 |
|---|---|---|
| 1 | 数据与实验协议 | `data/`缓存, `docs/protocol.md` |
| 2 | 骨干模型与训练框架 | 统一模型接口, smoke test |
| 3 | 实验脚本与配置规范 | `configs/*.yaml`, 各RQ实验脚本 |
| 4 | 基线模型 | 同协议下的基线结果 |
| 5 | 统计分析 (可跳过) | mean±std, 显著性检验 |
| 6 | 数据展示 | `results/figures/*.pdf`, `results/slides/`机制图 |
| 7 | 实验报告 | `reports/exp_report.md` |
| 8 | 论文撰写 (可选) | `docs/paper_guide.md`, `paper/` |
| 9 | 审稿申辩 (可选) | `rebuttal/` |
| 10 | 演示准备 (可选, 规划中) | 海报, 幻灯片, 视频 |

## 安装
把整个文件夹放到AI工具的skills目录下, 文件夹名保持为`auto-research-assistant`:
- **Claude Code:** 个人级`~/.claude/skills/auto-research-assistant/`, 或项目级`<repo>/.claude/skills/auto-research-assistant/`.
- **Codex:** 放到Codex的skills目录 (路径以Codex当前文档为准).

## 使用
1. 准备执行文档 (研究动机, 方法, 数据集, 实验设计与 RQ, 基线, 符号表), 放到项目的`docs/`下.
2. 在AI工具中说出唤醒词`autoRA`, 或直接说明"按这份执行文档实现项目". 提到"论文写作"或"rebuttal/审稿回复"时也会调用本skill.
3. AI先列出待确认问题, 再生成`MasterPrompt.md`与项目骨架, 等你审阅.
4. 之后每个阶段结束时审阅阶段报告`reports/stage{N}_report.md`; 确认后 (在对话中确认, 或把`STATUS.md`状态改为`APPROVED`) AI进入下一阶段.

生成的项目结构:
```
Projects/
├── datasets/            # 原始数据 (只读, 多个项目共用)
└── <ABBR>/
    ├── data/  configs/  src/  tests/
    ├── results/         # csv 结果, figures/, slides/, ckpt/
    ├── reports/         # STATUS.md, 阶段报告, 实验报告
    ├── paper/           # 论文 LaTeX (阶段 8)
    ├── rebuttal/        # 申辩材料 (阶段 9)
    ├── docs/            # 执行文档, 实验协议, 写作指南
    ├── AI.md            # AI每次会话的入口指引
    └── MasterPrompt.md
```

## 文件说明
```
auto-research-assistant/
├── SKILL.md                     # skill主文件: 总则, 项目结构, 各阶段要求
├── assets/
│   ├── skill_templates.md       # MasterPrompt, AI.md, STATUS, 阶段报告, README模版
│   ├── model_figure_guide.md    # 模型机制图绘制规范
│   ├── paper_writing_guide.md   # 论文撰写指南 (撰写 / 复核 / 压缩)
│   └── rebuttal_guide.md        # 审稿申辩指南
└── scripts/                     # 复制到生成的项目中复用
    ├── base.yaml                # 全局默认配置
    ├── csv_io.py                # 带元信息头 (caption/config/analysis) 的结果csv读写
    ├── plot_style.py            # 作图样式: 会议尺寸, 配色, 方法配色规则
    ├── pptx_primitives.py       # 机制图图元库 (python-pptx)
    └── test_stage_template.py   # 阶段验收测试示例
```

## 依赖
生成的项目在`environment.yml`中管理自己的依赖; 本skill的脚本用到:
- Python ≥ 3.10, `pandas`, `pyyaml`, `pytest`, `matplotlib`
- 机制图: `python-pptx`, LibreOffice (`soffice`, 导出PDF), poppler (`pdftoppm`, `pdffonts`, 渲染检查)

AI 不会未经你确认在正式环境中安装新依赖.

## 设计原则
- **人在回路:** 关键设定 (数据划分, 指标, 基线) 不由AI自行假设; 每个阶段都需人工确认.
- **如实记录:** 结果不如基线时如实记录并分析原因; 论文与申辩中的数值, 引用只取自项目文件, 不编造.
- **公平对比:** 基线与本文方法使用相同的数据划分, seed, 调参预算与评估代码.
- **可复现:** 每次运行保存解析后的完整配置与`config_id`, 长实验支持断点续训.

## 许可
[MIT](LICENSE) © 2026 Jun Zhuang
