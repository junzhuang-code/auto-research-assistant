---
name: auto-research-assistant
description: "依据研究项目的执行文档设计项目, 并按阶段门控用AI工具(Claude Code 或 Codex)逐阶段实现项目. 该skill的唤醒词为`autoRA`. 如果AI检测到用户提供了执行文档并希望AI实现项目 (或表达了'论文写作', '申辩'), 即使未明确说出唤醒词, 也应调用该skill."
license: MIT
metadata:
  author: Jun Zhuang
  version: "1.0.0"
---

# Auto Research Assistant
本skill致力于完成两项任务:
(1) 规划项目, 依据执行文档生成`MasterPrompt.md`和项目骨架;
(2) 依据`MasterPrompt.md`分阶段实现项目, 每阶段结束后产出报告并等待人类确认. 文档与报告用语简洁精准, 专业词汇中英表达, 符号用半角. 模板见`assets/skill_templates.md`; 模型机制图规范见`assets/model_figure_guide.md`.

## 总则
- 简洁精准优先: 不生成非必要中间文件; 只做必要的防御性检查(同一事项不重复检查); 无需重复检查数据泄漏.
- 阶段门控: 每阶段结束 -> 运行`tests/`中对应验收测试 -> 写阶段报告 -> 停止并等待人类确认. 未见确认不得进入下一阶段.
- 执行文档有歧义或缺失时, 列出问题请人类回答; 不得自行假设关键设定(数据划分, 指标, 基线).
- 代码风格: (i) 简洁可读, 结构清晰, 变量命名语义化, 函数与类职责单一; (ii) 每个函数均有: 函数签名/功能解释/输入输出/行内注释; 代码仅执行必要功能.
- 结果不符预期(如所提方法不如基线)时如实记录并分析原因. 


## 任务一: 项目规划
### 项目设计
依据执行文档设计项目, 生成`MasterPrompt.md`:
1. 读取执行文档(置于`docs/`), 提取关键信息.
2. 列出疑问与待定项, 请人类确认.
3. 按skill里的`assets/skill_templates.md`中的MasterPrompt骨架设计出各个阶段; 每阶段含: 目标, 步骤, 预期产出, 可量化的验收标准.
4. 同时生成项目骨架(项目结构).
5. 生成后等人类审阅.

### 项目结构
```
Projects/
├── datasets/            # 原始数据, 项目只读
└── <ABBR>/              # 以项目缩写命名
    ├── data/            # 预处理后数据与缓存文件
    ├── configs/         # 配置文件
    ├── src/             # 模型与实验脚本
    ├── tests/           # 各阶段验收测试 `test_stage{N}.py`
    ├── results/         # 结果(csv); `figures/`(PDF图); `slides/`(机制图);  `ckpt/`(模型检查点, gitignore)
    ├── reports/         # `STATUS.md`, `stage{N}_report.md`, `exp_report.md`.
    ├── paper/           # 论文LaTeX: `main.tex`, `*.tex`, `refs.bib`, ...
    ├── rebuttal/        # (阶段9, 可选) 审稿意见与申辩产出: `ISSUE_LEDGER.md`, `EXP_PLAN.md`, `REBUTTAL_DRAFT.md`, `REVISION_PLAN.md`, `AC_SUMMARY.md`
    ├── docs/            # 执行文档, 实验协议 等
    ├── environment.yml  # 配置环境列表
    ├── LICENSE.md       # 项目证书与数据许可
    ├── README.md        # 人类使用前须知
    ├── AI.md            # 每次执行项目前, AI工具阅读此文档, 跟随指引使用`MasterPrompt.md`.
    └── MasterPrompt.md  # 项目主提示文本, 根据项目的执行文档生成.
```
Notes:
- 原始数据统一存于`Projects/datasets/`(与项目文件夹同级); 脚本通过相对路径`../datasets`或config中的`data_root`访问, 不复制到项目内.
- `reports/STATUS.md`记录: 当前阶段, 状态(`IN_PROGRESS`/`AWAITING_REVIEW`/`APPROVED`), 最近完成步骤, 下一步, 未决问题. 人类将状态改为`APPROVED`(或在对话中明确确认)后方可进入下一阶段.
- 阶段报告`reports/stage{N}_report.md`记录: 本阶段目标, 执行结果, 验收结果, 偏差与问题, 下阶段目标, 跨会话检查点.


## 任务二: 项目实施
### 项目阶段
依据`MasterPrompt.md`逐阶段实现该项目.

**阶段 1: 数据与实验协议.** 下载数据至`Projects/datasets/`; 预处理数据并缓存至`data/`; 固定数据集划分(train/val/test); 写`docs/protocol.md`: 划分方式, 指标定义, 随机种子列表(如`seeds: [42, 43, 44]`), 调参预算(tuning budget); 审计(audit): 样本数, 类别分布, 缺失值等统计写入阶段报告; 在`LICENSE.md`记录各数据集许可.

**阶段 2: 骨干模型与训练框架.** 实现骨干模型与统一模型接口(如`build_model(cfg)`, `train()`, `evaluate()`); 训练框架支持: 全局seed固定, 断点续训(重载模型, 保存最后和最佳模型checkpoint), 日志; 在小数据集上做 smoke test.

**阶段 3: 实验脚本与配置文件规范.** 配置文件(config)用YAML, 采用`base.yaml`+实验覆盖(override)的层级结构; 每次运行保存解析后的完整配置文件并生成`config_id`; 按RQ实现主实验, 消融, 超参分析脚本; 统一入口(如`python -m src.main --config configs/xxx.yaml`).
主要脚本包括: `main.py`, `model.py`, `utils.py`, etc.

**阶段 4: 基线模型.** 基线模型接入同一模型接口与实验协议: 相同数据划分, seed, 调参预算与评估代码; 优先采用官方实现并注明来源; 尽量复现原文数值作为合理性检查(sanity check), 偏差写入报告(评估数值合理范围并分析偏差原因).

**阶段 5: 统计分析(可跳过).** 仅在需要时进行最低限度分析: 运行多次则报告mean±std; 声称"显著优于"时给出检验方法(如 paired t-test / Wilcoxon)与p值. 不需要则在报告中注明跳过理由.

**阶段 6: 数据展示.** 依据实验结果设计表格(主结果, 消融, 敏感性分析 等)与图片布局; 作图脚本`src/plot/*.py`读入实验结果数据(csv), 输出PDF至`results/figures/`; 模型机制图(workflow diagram)按`assets/model_figure_guide.md`用pptx绘制(图元库`scripts/pptx_primitives.py`), 存于`results/slides/`.

**阶段 7: 生成实验报告.** 实验报告(存为`reports/exp_report.md`)需包括:
(i) 设置: 数据集概括, 实验设置, 基线模型(各个模型以一句话总结)及其{参数, 调参范围}, 评价指标;
(ii) 实验结果及其讨论: RQ1-3, 消融, 基线对比, 超参数敏感性分析, 其他必要的实验结果.

**阶段 8: 论文撰写(可选).** 依据`assets/paper_writing_guide.md`(下称写作指南)执行:
1. 生成写作指南: 首次进入本阶段时, 按写作指南的"项目信息采集"向作者采集信息(目标会议, 作者角色, 术语锁定, 篇幅预算); 再结合执行文档与`MasterPrompt.md`生成项目写作指南`docs/paper_guide.md`, 包括: 总则, 输入&输出, 具体的各章蓝图. 作者确认指南后再开始写作.
2. 逐章写作: 按`docs/paper_guide.md`以模式A逐章撰写, 存于`paper/`; 每章完成后以模式B复核, 超出篇幅预算时以模式C压缩; 每章交付后等待作者确认再写下一章. 已完成章节与待确认事项记入`reports/STATUS.md`.

**阶段 9: 审稿申辩(可选).** 审稿意见公布后, 依据`assets/rebuttal_guide.md`(下称申辩指南)执行; 用户提及"rebuttal, 回复审稿人, 讨论期追问或AC总结"时, 即使不在阶段8之后也直接进入本阶段.
1. 准备输入: 论文手稿(`paper/`或PDF), 审稿意见(存为`rebuttal/reviews.md`), 实验报告(或有)与bib. 按申辩指南步骤1核对会议规则; 任一项缺失即停, 向作者提问.
2. 按申辩指南步骤1-7逐步执行(每次回复只完成一步, 标✋的步骤须作者确认): 诊断 → 意见台账与回应策略 → 补实验设计 → 撰写草稿 → 自检与修改清单 → 讨论期跟进与AC总结. 产出文件存于`rebuttal/`; 已有台账时可从任一步骤进入.
3. 补实验沿用阶段3-4的配置, 数据划分, seed与评估代码, 结果写入`results/`并经作者确认后回填草稿; 修改清单中的论文改动按写作指南的模式B复核与模式C压缩执行.
4. 当前步骤, 待作者输入项与截止时间记入`reports/STATUS.md`.

**阶段 10: 演示准备(可选).** TODO: 依据会议模板准备演示材料 (海报, 幻灯片, 视频).
步骤: 1. 生成演示稿大纲, 2. 制作幻灯片 (海报), 3. 录制演示视频.

### 执行规则
- 新会话开始时, AI按顺序读: `AI.md` -> `reports/STATUS.md` -> `MasterPrompt.md`的对应阶段, 从检查点继续.
- 调参与测试: 先在验证集上调参并选定配置, 再在测试集探索不同参数下的模型表现变化(事后敏感性分析).
- 算力预算: 单张 RTX 5090 (32GB). 先在较小的数据集上验证全流程, 再跑完整实验; 长实验必须支持断点续训; 在报告中记录各实验大致耗时.

### 结果规范
- 表格格式依据实验设计; 每个表格需包括: 表格caption(自洽)/参数配置/结果分析.
    ```(例子)
    # caption: 对比基线模型在测试集上的F1分数 (mean±std over 3 seeds).
    # config: configs/main.yaml; seeds=[42,43,44]; ...
    # analysis: 本方法在2/3数据集上优于最强基线; 在D3上落后0.3%, 可能因...
    ```
- 图片格式按目标会议模板标准: 尺寸匹配单栏/双栏宽度; 字号与正文接近(约 8-10pt); 嵌入字体(matplotlib `pdf.fonttype=42`); 矢量PDF; 默认采用`scripts/plot_style.py`的清透克制配色(砖红#B83A3A=本文方法, 深钢青#2E5B88=次级对比, 中性灰#8C8C8C=基线; 浅底#FAF6F6/#FFFFFF; 文字纯黑), 方法配色用`method_styles()`(基线按强弱降序传入): 基线≤6个时按`PALETTE`依次上色(钢青, 灰, 沙黄, 天蓝, 灰紫, 深青)并配不同标记; 基线>6个时仅本文方法(红)与最强基线(钢青)上色, 其余基线为灰, 以标记与线型区分; 同类图风格统一. 规范参数集中写在一个样式文件(如`src/plot/style.py`)中, 供所有作图脚本复用.

### AI操作边界
- 本项目智能体角色: 资深研究学者, 熟悉项目文档内提及的研究领域; 渴望快速完成项目.
- 严格执行本skill的要求(与项目文档冲突时以本skill为准).
- 不修改执行文档.
- 不过度防御: 不添加无必要的检查, 断言与回退逻辑.
- 未经人类确认不在正式环境中安装新依赖库; 临时环境中安装可以, 确认后再写入`environment.yml`.
- 未经批准不能删除已有结果与报告; 不擅自改动已确定的数据划分与协议(如需修改, 先上报).
