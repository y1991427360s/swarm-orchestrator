# 🐝 Swarm Orchestrator — WorkBuddy / CodeBuddy 高并发蜂群编排器 Skill

让 WorkBuddy / CodeBuddy 从「单兵慢跑 / 串行调一两个子智能体」升级为**高并发多子智能体蜂群（Swarm）**：把繁杂任务极细粒度拆分为多个无冲突原子微任务，在**同一轮次内高并发批量派发大量子智能体**并行攻坚，结果独立落盘防爆窗，并支持并行交叉核验与断点补跑。

---

## 核心特性

- **总控不干脏活（Coordinator ≠ Worker）**：任务可拆分为 ≥3 个独立子单元时，强制主智能体只负责拆片、调度、验收与统稿，绝不单线程硬扛。
- **真·同轮高并发波次发射（Single-Turn Wave Fan-Out）**：强制在同一条回复内一次性并行发出整波 `Agent` 调用（标准档 6~10 并发/波，狂暴拉满档 12~16 并发/波），告别“调 1 个等 1 个”的伪并行。
- **极细粒度原子分片**：内置 5 大高频重活分片模板（大规模调研、长文档分节并行写、大型代码库重构、批量文件清洗/翻译、多视角对抗评审）。
- **零冲突磁盘黑板（Disk Blackboard）**：配套零依赖 Python 脚本 `scripts/swarm_board.py`，为每个子智能体分配独立输出槽 `.swarm/<run_id>/results/<task_id>.md`，回执限制 ≤150 字，彻底避免多人写同一文件冲突与主控上下文爆炸。
- **并行核验波 + 失败定点补跑**：生产波结束后自动拉起 2~4 个只读核验子智能体交叉查漏与校对口径；若个别切片超时或触发限流，仅补跑失败 `task_id`，不推倒重来。
- **双模式支持**：默认极速 `Agent` 波次高并发；需要多角色流水线消息互通时按需自动切换 `TeamCreate` / `SendMessage` 团队模式。

---

## 目录结构

```text
swarm-orchestrator/
├── SKILL.md                        # 蜂群总控核心协议与触发规则
├── references/
│   └── sharding-patterns.md        # 5 大重型任务精细分片模式库
├── scripts/
│   └── swarm_board.py              # 磁盘黑板管理脚本（init / status / merge，零第三方依赖）
├── README.md
└── LICENSE
```

---

## 一键安装

### 1. WorkBuddy（Windows / macOS / Linux）

直接克隆到 WorkBuddy 全局用户技能目录（所有工作区生效）：

**Windows (PowerShell)：**
```powershell
git clone https://github.com/y1991427360s/swarm-orchestrator.git "$env:USERPROFILE\.workbuddy\skills\swarm-orchestrator"
```

**macOS / Linux：**
```bash
git clone https://github.com/y1991427360s/swarm-orchestrator.git ~/.workbuddy/skills/swarm-orchestrator
```

安装完成后，**重启 WorkBuddy**（或新开一个会话）即可自动识别。

### 2. CodeBuddy / 兼容 SKILL.md 规范的 Agent

将本仓库克隆至 `~/.codebuddy/skills/swarm-orchestrator`（或项目级 `.codebuddy/skills/swarm-orchestrator`）即可。

---

## 使用方式

在 WorkBuddy 对话中直接用自然语言触发：

- **标准蜂群（6~10 并发/波 + 核验波）**：
  > `用蜂群模式完成这个任务：全面调研这 10 家竞品并输出横向对比报告`
- **狂暴/拉满模式（12~16 并发/波）**：
  > `开启蜂群拉满并发，把当前目录这 24 份文档全部拆开并行提取要点并汇总`
- **精确指定并发数**：
  > `调用 swarm-orchestrator，开 12 个子智能体分片并行重构这些模块`
- **深度严谨模式（多轮核验 + 定点修复波）**：
  > `用蜂群深度模式帮我并行撰写并交叉审校这份技术方案`

---

## 进阶配置（可选）

WorkBuddy / CodeBuddy 单会话默认的子智能体创建（Spawn）预算为 **200 次**。如果你经常在单个超长会话里跑多波次超大规模蜂群，可通过环境变量提高上限（重启生效）：

**Windows (PowerShell，当前用户永久生效)：**
```powershell
[Environment]::SetEnvironmentVariable("CODEBUDDY_CODE_MAX_SUBAGENTS_PER_SESSION", "500", "User")
```

**macOS / Linux：**
```bash
export CODEBUDDY_CODE_MAX_SUBAGENTS_PER_SESSION=500
```

---

## 配套脚本独立用法

`scripts/swarm_board.py` 仅使用 Python 标准库，支持兼容 Windows PowerShell 与 UTF-8 BOM：

```bash
# 1. 初始化运行目录与分片清单
python scripts/swarm_board.py init --dir .swarm/run-01 --goal "竞品全景调研" --tasks-file .swarm/run-01/tasks.json

# 2. 检查已完成 / 缺失 / 空文件分片
python scripts/swarm_board.py status --dir .swarm/run-01

# 3. 按清单顺序一键合流所有分片结果
python scripts/swarm_board.py merge --dir .swarm/run-01 --out .swarm/run-01/MERGED_DRAFT.md
```

---

## License

[MIT](./LICENSE)
