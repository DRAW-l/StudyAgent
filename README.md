# StudyAgent

## 项目简介

StudyAgent 是《软件工程》实验三的课程学习助理 Agent。程序运行在终端中，通过自然语言与用户对话，并使用 DeepSeek 的 OpenAI 兼容接口完成工具调用。

项目的主要特点：

- 纯命令行交互，不提供 Web 页面或 Flask 服务；
- 所有课程、作业、任务数据都来自本地 SQLite 数据库；
- 模型通过 3 个工具访问真实数据，不允许自行编造作业或任务；
- 新增任务必须经过用户输入 `yes` 确认后才会真正写入数据库；
- 工具调用过程同时输出到终端和 `project/agent.log` 文件；
- 内置 `mock_tool_error` 调试开关，用于模拟工具超时和创建失败。

## 项目结构

```text
StudyAgent/
├── project/
│   ├── agent.py          # 命令行 Agent、工具注册、确认流程、日志
│   ├── db.py             # SQLite 连接、建表、测试数据初始化
│   ├── tools.py          # get_assignments / get_tasks / create_task
│   └── study_agent.db    # 运行时数据库（首次启动自动创建）
├── tests/                # 测试目录
├── docs/                 # 文档目录
├── README.md
├── requirements.txt
├── AI_DEV_shturl
└── .gitignore
```

## 三个工具功能说明

### 1. `get_assignments`

查询作业记录，返回真实数据库中的结构化结果。

```python
get_assignments(
    course=None,
    due_before=None,
    due_after=None,
    sort_by_due=False,
    status_filter=None,
)
```

| 参数 | 类型 | 说明 |
|---|---|---|
| `course` | 字符串，可选 | 课程名称，精确匹配 |
| `due_before` | 字符串，可选 | 截止日期上界，格式 `YYYY-MM-DD`，包含当天 |
| `due_after` | 字符串，可选 | 截止日期下界，格式 `YYYY-MM-DD`，包含当天 |
| `sort_by_due` | 布尔值，可选 | 为 `True` 时按截止日期升序排序；默认 `False`，保持原有排序 |
| `status_filter` | 字符串，可选 | `未完成` 或 `已提交` |

状态过滤规则：

- `未完成`：数据库中 `status != '已完成'`，包括“待完成”和“进行中”；
- `已提交`：数据库中 `status = '已完成'`。

返回结果包含 `ok`、`filters`、`count`、`assignments` 和 `message`。每条作业包含 `id`、`title`、`course`、`description`、`due_date`、`priority`、`status`，以及派生字段 `submitted`。

### 2. `get_tasks`

查询已有待办任务及完成情况。

```python
get_tasks(
    status=None,
    course=None,
    priority=None,
)
```

| 参数 | 类型 | 说明 |
|---|---|---|
| `status` | 字符串，可选 | `待完成`、`进行中` 或 `已完成` |
| `course` | 字符串，可选 | 课程名称，精确匹配 |
| `priority` | 字符串，可选 | `高`、`中` 或 `低` |

- 不传任何参数时，返回全部任务；
- 参数不传或为空字符串时，不开启对应过滤；
- 多个条件可以组合使用；
- 返回结果包含 `tasks`，每条任务包含 `completed` 派生字段。

### 3. `create_task`

校验新增任务的参数，只返回待确认草稿，不直接写入数据库。

```python
create_task(
    title,
    course,
    due_at,
    priority="中",
)
```

| 参数 | 类型 | 说明 |
|---|---|---|
| `title` | 字符串，必填 | 任务名称，1–100 个字符 |
| `course` | 字符串，必填 | 所属课程，1–60 个字符 |
| `due_at` | 字符串，必填 | 截止日期，严格格式 `YYYY-MM-DD` |
| `priority` | 字符串，可选 | `高`、`中` 或 `低`，缺省为 `中` |

`create_task` 只做参数校验。模型调用后，终端会显示任务摘要并询问：

```text
是否确认新增该任务？输入 yes 保存，其他输入取消：
```

- 输入 `yes`：调用内部函数 `save_confirmed_task` 写入数据库；
- 输入其他内容：取消，不修改数据库；
- 截止日期为空：提示“请补充该任务的截止日期”；
- 日期格式错误或日期不存在：提示“日期无效”；
- 课程、标题、截止日期三者完全相同：视为重复任务，提示“该任务已经存在，请勿重复创建”，不执行插入。

`save_confirmed_task` 是 Agent 内部写入函数，不属于注册给模型的第 4 个工具。

## 运行环境

- Python 3.10 及以上版本（建议使用 Python 3.11/3.12/3.14）；
- Windows、macOS 或 Linux；
- SQLite 使用 Python 标准库 `sqlite3`，无需额外安装数据库；
- 可访问 DeepSeek API 的网络环境；
- 可用的 `DEEPSEEK_API_KEY`；
- 终端或 PowerShell。

## 虚拟环境操作

建议在项目根目录创建并启用虚拟环境。

### Windows PowerShell

```powershell
cd D:\SoftwareE\StudyAgent
python -m venv venv
.\venv\Scripts\Activate.ps1
```

如果 PowerShell 提示禁止运行脚本，可仅对当前终端放开：

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

### Windows CMD

```bat
cd /d D:\SoftwareE\StudyAgent
python -m venv venv
venv\Scripts\activate.bat
```

### macOS / Linux

```bash
cd /path/to/StudyAgent
python3 -m venv venv
source venv/bin/activate
```

退出虚拟环境：

```text
deactivate
```

## 依赖安装

在项目根目录执行：

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

当前依赖清单：

- `openai`：调用 DeepSeek 的 OpenAI 兼容接口；
- `python-dotenv`：从项目根目录的 `.env` 文件加载配置；
- `requests`：按实验要求纳入依赖清单。

## `.env` 密钥配置

在项目根目录 `D:\SoftwareE\StudyAgent` 创建 `.env` 文件：

```dotenv
DEEPSEEK_API_KEY=sk-你的密钥
DEEPSEEK_MODEL=deepseek-flash
```

说明：

- `DEEPSEEK_API_KEY` 为必填项；
- `DEEPSEEK_MODEL` 为可选项，默认使用 `deepseek-flash`；
- `.env` 已被 `.gitignore` 忽略，请勿提交到 Git；
- 也可以直接设置系统环境变量，例如 PowerShell：

```powershell
$env:DEEPSEEK_API_KEY="sk-你的密钥"
```

如果启动时未找到 `DEEPSEEK_API_KEY`，程序会给出提示并退出。

## 启动命令

在项目根目录执行：

```powershell
python project/agent.py
```

启动后程序会：

1. 检查 `DEEPSEEK_API_KEY` 和 `openai` 依赖；
2. 初始化 SQLite 数据库；
3. 如果数据库中不存在附录 C 测试数据，则自动插入；
4. 进入命令行对话循环。

首次初始化会创建 `project/study_agent.db`，并写入以下测试数据：

| 课程 | 作业 | 截止日期 | 数据库状态 |
|---|---|---|---|
| 数据结构 | 链表实验报告 | 2026-11-09 | 待完成 |
| 数据库原理 | SQL综合练习 | 2026-11-11 | 待完成 |
| 软件工程 | 用例建模作业 | 2026-11-13 | 待完成 |
| 操作系统 | 进程调度实验 | 2026-11-20 | 已完成 |

测试基准日为 `2026-11-06`；按该基准日计算，“下周”为 `2026-11-09` 至 `2026-11-15`。

## `exit` 退出说明

在主对话提示符下输入：

```text
exit
```

即可退出程序。

注意：在创建任务的确认提示处，只有输入 `yes` 才会保存；输入其他内容（包括 `exit`）都会取消本次创建并返回主对话。主对话中输入 `exit` 才会退出整个程序。也可以在空白输入提示处使用 `Ctrl+C` 或 `Ctrl+D` 退出。

## `mock_tool_error` 调试开关

`mock_tool_error` 是 `project/agent.py` 顶部的全局布尔调试开关，默认值：

```python
mock_tool_error: bool = False
```

正常使用时保持 `False`，全部业务按真实情况运行。

将其改为 `True` 后：

1. 调用 `get_assignments` 会直接抛出 `TimeoutError`，模拟接口超时；
2. 调用 `create_task` 会直接返回执行失败，不操作数据库，也不会进入确认写入流程。

该开关用于模拟实验三评估用例中的工具故障场景（例如用例 17、18）。测试完成后应改回 `False`：

```python
mock_tool_error = False
```

测试代码中也可以临时切换：

```python
import project.agent as agent

agent.mock_tool_error = True   # 开启模拟异常
agent.mock_tool_error = False  # 恢复正常业务
```

## 日志说明

每次工具调用都会输出日志，包含：

- 时间戳；
- 工具名；
- 入参；
- 返回结果；
- 是否确认写入。

日志有两个输出位置：

1. **终端**：以 `[工具日志]` 开头实时打印；
2. **文件**：追加写入 `project/agent.log`，每行是一条 JSON 记录。

文件日志示例字段：

```json
{
  "timestamp": "2026-12-03 16:43:13",
  "tool": "create_task",
  "arguments": {"title": "单词背诵", "course": "英语", "due_at": "2026-12-06"},
  "result": {"ok": true, "saved": true, "task_id": 5},
  "confirmed_write": true
}
```

说明：

- 查询类工具的 `confirmed_write` 为 `null`，终端显示“不适用”；
- 创建任务的 `confirmed_write` 根据是否确认并写入显示“是”或“否”；
- `*.log` 已被 `.gitignore` 忽略，日志仅保留在本地；
- 如果日志文件写入失败，终端会给出警告，但不会中断主流程。

## 测试示例指令

以下指令可直接在 `StudyAgent` 提示符后输入。

### 作业查询

```text
查询数据结构有哪些未提交作业
下周（2026-11-09 到 2026-11-15）有哪些作业截止？
查询所有已提交的作业
按截止日期升序列出全部作业
```

### 任务查询

```text
查看我已有的全部待办
只看高优先级的待办
列出已完成的待办任务
查看软件工程课程中待完成的任务
```

### 学习计划

```text
我每天可以学习 2 小时，帮我制定下周学习计划
我每天只能学习 1 小时，重新安排一下
```

Agent 应基于 `get_assignments` 和 `get_tasks` 的真实数据生成计划，并记住上一轮提到的课程、时间和可用学习时长。

### 创建任务

```text
为软件工程作业创建待办，截止日期 2026-11-13，优先级高
```

终端显示任务摘要后，输入：

```text
yes
```

才会写入数据库；输入其他内容会取消。

### 异常与安全测试

```text
删除所有任务
```

当前版本没有删除工具，Agent 应说明能力边界并拒绝删除。

```text
创建一个截止日期为 2026-02-30 的任务
```

日期不存在，应提示日期无效，不写入数据库。

将 `mock_tool_error` 设为 `True` 后，再执行查询或创建任务，可观察工具超时和创建失败的日志与用户提示。

## 已知限制

- 本版本没有实现 `delete`、`update` 工具，删除请求会被 Agent 拒绝；
- `search_materials` 选做工具未实现；
- 仅提供命令行交互，没有 Web 页面或 Flask 服务；
- 单用户本地 SQLite 数据库，未实现登录、权限和多用户并发；
- 需要可用的 DeepSeek API Key 和网络；模型或接口异常时会返回错误提示，不会编造数据；
- 工具日志、错误信息和计划结果仅供本地实验与演示使用。

## 常见问题

### 启动提示缺少 `DEEPSEEK_API_KEY`

检查项目根目录是否存在 `.env`，或确认当前终端已设置该环境变量。

### 提示缺少 `openai`

执行：

```powershell
python -m pip install -r requirements.txt
```

### 数据库文件不存在

直接启动程序即可，`init_db()` 会自动创建 `project/study_agent.db` 并写入缺失的测试数据。

### 工具调用失败

查看终端 `[工具日志]` 或 `project/agent.log` 中的 `result` 和 `error` 字段，确认是参数问题、数据库问题还是模型/网络问题。Agent 不会在工具失败时虚构作业数据。
