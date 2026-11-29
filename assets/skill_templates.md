# Auto-RA 模板

## 目录
1. `MasterPrompt.md`模版
2. `AI.md`模版
3. reports/`STATUS.md`模版
4. reports/`stage{N}_report.md`模版
5. `README.md`骨架

## 1. `MasterPrompt.md`模版
```markdown
# <ABBR> Master Prompt

* AI智能体角色: 熟悉[XX]领域的资深研究学者; 渴望快速完成项目.
* 任务: [描述AI需要做的任务].
* 要求: [描述实现该项目的要求].

## 项目概述
[按执行文档内容陈述: 研究动机, 方法论, 实验设计].

## 全局规则
[引用SKILL中适用于本项目的规则, 具体化到本项目].

## 项目结构
[列出该项目的文档结构].

## 开发阶段
[按skill和执行文档设计6个开发阶段. 每个阶段包括: 目标/步骤/预期产出/验收标准].

## 项目记录
[生成实验报告, 在\reports里存为md文档].

## 待定项
[执行文档中未明确, 需人类确认的事项].
```

## 2. `AI.md`模版
```markdown
# AI执行指引
1. 读取 `reports/STATUS.md`, 确认当前阶段与状态.
  - 若状态为 `AWAITING_REVIEW` 且未获人类确认: 停止, 提示人类审阅对应阶段报告.
  - 若状态为 `APPROVED`: 进入下一阶段, 将状态改为 `IN_PROGRESS`.
  - 若状态为 `IN_PROGRESS`: 从 `STATUS.md` 记录的检查点继续.
2. 按 `MasterPrompt.md` 对应阶段执行; 遵守其中全局规则与操作边界.
3. 每阶段完成后, 运行 `tests/test_stage{N}.py`, 更新 `STATUS.md` 为 `AWAITING_REVIEW`, 并提醒人类验收.
```

## 3. `STATUS.md`模版
```markdown
# AI执行状态记录
- 当前阶段: [1/2/3/...]
- 状态: [AWAITING_REVIEW / IN_PROGRESS / APPROVED]
- 最近完成: [最近完成的阶段或状态]
- 下一步: [计划做的任务]
- 未决问题: [记录未解决问题]
- 更新时间: [YYYY-MM-DD]
```

## 4. 阶段报告`stage{N}_report.md`模版
```markdown
# 阶段 N 报告: <阶段名>

## 本阶段目标

## 执行结果
[产出文件列表; 关键数值; 耗时与显存]

## 验收结果
[tests/test_stageN.py 结果; 逐条对照验收标准: 通过/未通过]

## 偏差与问题
[与执行文档或预期的差异; 需人类决策的事项]

## 下阶段目标

## 跨会话检查点
[从哪里继续; 相关文件与命令]
```

## 5. 项目`README.md`骨架
```markdown
# <ABBR>
简介: ...

## 环境
[列出依赖库和安装步骤]
\```bash
* Create the environment (first time only)
conda env create -f environment.yml

* Activate it for any work in this repository
conda activate <env_name>

* Install the package in editable mode
pip install -e .
\```

## 配置
[介绍配置文件]

## Repo布局
[介绍项目文档结构布局]

## 数据
[介绍该项目使用的数据集]

## 运行
[介绍如何运行脚本]
python -m src.main --config configs/<exp>.yaml [--resume]
```