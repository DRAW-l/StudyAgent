# StudyAgent AI 协作记录

> 项目：软件工程实验三 StudyAgent
> 记录日期：2026-12-03
> 说明：按附录 D.2 表格格式整理本次人机协作的关键事件。本项目当前尚未初始化 Git，时间/版本列暂以“日期 + 阶段标识”代替 commit。日志不记录任何 API Key 或密钥内容。

## 1. 关键协作事件

| 时间/版本 | 任务与发给 AI 的关键指令 | AI 产出与问题 | 学生判断/验证 |
|---|---|---|---|
| 2026-12-03 / 骨架 | 在空目录 `D:\SoftwareE\StudyAgent` 搭建实验三骨架；创建 `project/`、`tests/`、`docs/`、`README.md`、`requirements.txt`、`AI_DEV_shturl`、`.gitignore`；README 只写占位；requirements 仅写 `python-dotenv`；本步不写业务代码。 | 创建目录和文件；`AI_DEV_shturl` 使用 D.2 表头；`.gitignore` 排除 `.env`、虚拟环境、日志和缓存；输出目录树。 | 核对目录与文件齐全；README 为占位；requirements 仅包含 `python-dotenv`；确认未编写业务代码。 |
| 2026-12-03 / 数据库 | 创建 `project/db.py`；数据库文件名 `study_agent.db`；复用实验一 StudyTask 的 `tasks` 表结构；初始化时自动建表并插入附录 C 测试数据，基准日 `2026-11-06`。 | 实现 `get_connection`、`init_db`；表结构、索引和 CHECK 约束与实验一一致；状态映射“未完成→待完成、已提交→已完成”；固定 seed 时间戳；按课程+标题+截止日期幂等插入。 | 临时库初始化得到 4 条测试数据；重复初始化仍为 4 条；实际生成 `project/study_agent.db`；字段与索引正确。 |
| 2026-12-03 / 工具层 | 创建 `project/tools.py`，实现 `get_assignments`、`get_tasks`、`create_task`；`create_task` 只做参数校验，不直接写库；不写 Agent 主循环和对话逻辑；输出各工具入参说明。 | 三个工具返回结构化字典；统一错误结构；`create_task` 返回待确认草稿；对接 `db.py`；覆盖课程和状态查询。 | 查询得到 4 条作业/任务；调用 `create_task` 前后数据库数量不变；非法参数返回字段级错误；确认无 Agent 循环或聊天逻辑。 |
| 2026-12-03 / Agent 核心 | 创建 `project/agent.py`，实现命令行 Agent；注册三个工具；使用 DeepSeek 接口；模型决定工具和参数；`create_task` 展示摘要后必须输入 `yes` 才调用 `save_confirmed_task`；记录工具日志；处理异常；输入 `exit` 退出；禁止 Web/Flask。 | 实现 DeepSeek OpenAI 兼容客户端（默认 `deepseek-flash`）、工具 Schema、工具调用循环；`save_confirmed_task` 仅在 yes 后写入；终端 `[工具日志]` + `project/agent.log` 文件日志；缺少 Key 时友好退出；提示固定基准日。 | 用模拟模型响应验证“查询→工具→回答”和“创建→摘要→yes 写入/其他取消”流程；缺 Key 启动提示正常；确认无 Web 页面。 |
| 2026-12-03 / 写入校验 | 增加重复任务检测：课程、标题、截止日期三者完全相同即重复；增加空 `due_at` 追问和 `YYYY-MM-DD` 日期合法性校验；保留 yes 确认、日志和原有逻辑。 | `save_confirmed_task` 在 INSERT 前执行查重，重复时提示“该任务已经存在，请勿重复创建”且不插入；Agent 在调用 `create_task` 前检查空日期和非法日期，分别提示；保留原有确认和日志。 | 重复创建后数据库数量不变；不同截止日期/课程可正常创建；空日期和非法日期不触发确认、不写库；合法日期在 yes 后正常写入；提示文本符合要求。 |
| 2026-12-03 / 作业筛选 | 给 `get_assignments` 增加 `due_after`、`due_before`、`sort_by_due`、`status_filter`；保留 `course` 查询逻辑。 | SQL 动态增加 `due_date >= ?` 和 `due_date <= ?`；`sort_by_due=True` 时按截止日期升序；`status_filter` 支持未完成/已提交；增加日期区间、反向区间和状态参数校验；返回 filters 扩充。 | 临时库查询 `2026-11-09 ~ 2026-11-15` 返回 3 条（11-09、11-11、11-13）；未完成 3 条、已提交 1 条；课程+状态组合正确；非法日期、反向区间、非法状态均返回参数错误；原有调用兼容。 |
| 2026-12-03 / 任务筛选 | 给 `get_tasks` 增加 `priority`；保留 `status`、`course`；不传参数返回全部任务。 | 实现 `get_tasks(status, course, priority)`；SQL 动态增加对应过滤条件；返回 filters 增加 priority；优先级只允许高/中/低。 | 临时库全部任务 6 条；高/中/低分别为 1/4/1；待完成/已完成分别为 4/2；组合过滤正确；非法优先级返回参数错误；原有位置参数调用兼容。 |
| 2026-12-03 / 学习计划提示词 | 只修改 Agent 的 system 提示词：生成学习计划前必须先调用 `get_assignments` 和 `get_tasks`；基于真实数据和用户每日可用时长生成；记住多轮课程、时间和时长；计划后创建任务必须等待用户明确 yes，禁止自动创建。 | 在 `SYSTEM_PROMPT` 中增加学习计划规则 12–15；明确工具失败时不得编造数据；区分“计划后创建”和“直接创建单个任务”；保留原规则。 | 确认只修改提示词；`tools.py`、`db.py` 未改；语法检查通过；四条学习计划规则均已覆盖。 |
| 2026-12-03 / mock 调试 | 增加全局布尔开关 `mock_tool_error`，默认 `False`；为 `True` 时 `get_assignments` 模拟超时、`create_task` 返回失败且不写库；后续按要求切为 `True` 测试，再切回 `False`。 | 在 `agent.py` 增加开关和分支；mock 失败不进入确认或写库；保留工具日志和文件日志；README 同步说明用途。 | 开启时 `get_assignments` 抛出模拟超时，`create_task` 返回失败且数据库数量不变；日志正常打印；关闭后查询和创建恢复原有行为；当前已恢复为 `False`。 |
| 2026-12-03 / 文档 | 只覆盖 `README.md`、`requirements.txt`、`.gitignore`；README 包含简介、三个工具、运行环境、虚拟环境、依赖安装、`.env`、启动、`exit`、mock 开关、日志、测试示例和已知限制；requirements 至少包含 `python-dotenv`、`requests`；gitignore 排除 `.env`、venv、`*.log`、`__pycache__`、`*.pyc`。 | 生成完整 README；requirements 写入 `python-dotenv`、`requests`、`openai>=1.0.0`；`.gitignore` 覆盖要求并补充常用缓存和 IDE 配置；未修改任何 Python 业务代码。 | 三个文档已写入；`agent.py`、`tools.py`、`db.py` 未改动；README 已写明无 `delete`/`update` 工具、`search_materials` 未实现；未泄露密钥。 |

## 2. 分阶段说明

### 2.1 项目骨架

从空目录开始，先建立实验三的目录结构和基础配置：

- `project/`：应用源代码；
- `tests/`：测试脚本；
- `docs/`：实验文档；
- `README.md`：占位说明；
- `requirements.txt`：当时仅登记 `python-dotenv`；
- `AI_DEV_shturl`：按附录 D.2 表头建立协作记录；
- `.gitignore`：排除密钥、虚拟环境、日志和缓存。

该阶段没有编写业务逻辑，也没有创建 Web 页面。

### 2.2 数据库模块

在 `project/db.py` 中实现 SQLite 数据持久化：

- 数据库文件为 `project/study_agent.db`；
- 复用实验一 StudyTask 的 `tasks` 表结构；
- 字段包括 `id`、`title`、`course`、`description`、`due_date`、`priority`、`status`、`created_at`、`updated_at`；
- 初始化时执行 `CREATE TABLE IF NOT EXISTS` 和索引创建；
- 插入附录 C 的 4 条测试数据，使用固定基准日 `2026-11-06`；
- 状态映射：
  - 附录 C 的“未完成”映射为数据库状态“待完成”；
  - 附录 C 的“已提交”映射为数据库状态“已完成”；
- 使用课程+标题+截止日期判断 seed 是否已存在，重复初始化不会重复插入。

### 2.3 工具层

在 `project/tools.py` 中实现三个工具：

1. `get_assignments`：查询作业，支持课程、日期区间、排序和状态过滤；
2. `get_tasks`：查询任务，支持状态、课程和优先级过滤；
3. `create_task`：只校验参数并返回待确认草稿，不直接写库。

`create_task` 与真正写库的 `save_confirmed_task` 分离，确保模型不能绕过用户确认直接创建任务。工具返回统一的结构化字典，错误时包含 `ok=false`、`error` 和必要的 `fields`。

### 2.4 命令行 Agent

在 `project/agent.py` 中实现：

- DeepSeek 的 OpenAI 兼容接口调用；
- 三个工具的 Schema 注册；
- 模型工具调用循环；
- 工具结果回传给模型；
- 创建任务的摘要展示和 `yes` 确认；
- `save_confirmed_task` 内部写入；
- 终端和文件双路日志；
- 参数、数据库、模型异常处理；
- `exit` 退出；
- 学习计划相关的 system 提示词。

Agent 只提供终端命令行交互，没有生成 Flask 页面或静态网页。

### 2.5 写入校验

在真正写入前增加了多层保护：

- `create_task` 负责参数校验和生成草稿；
- 空 `due_at` 时提示“请补充该任务的截止日期”，不进入写入；
- 日期必须是合法的 `YYYY-MM-DD`，格式错误或不存在的日期提示“日期无效”；
- 用户输入 `yes` 后才调用 `save_confirmed_task`；
- `save_confirmed_task` 在 INSERT 前检查课程、标题、截止日期是否完全相同；
- 重复时提示“该任务已经存在，请勿重复创建”，不执行插入；
- 所有工具调用继续打印 `[工具日志]` 并写入 `project/agent.log`。

### 2.6 查询能力增强

`get_assignments` 增加：

- `due_after` / `due_before`：日期区间，包含边界；
- `sort_by_due`：为 `True` 时按截止日期升序；
- `status_filter`：`未完成` / `已提交`。

`get_tasks` 增加：

- `priority`：`高` / `中` / `低`；
- 保留原有 `status` 和 `course`；
- 不传参数时返回全部任务。

### 2.7 学习计划提示词

在 system 提示词中增加学习计划规则：

- 生成计划前必须调用 `get_assignments` 获取作业，调用 `get_tasks` 获取已有任务；
- 只使用工具返回的真实数据，不能编造课程、作业和截止日期；
- 根据用户给出的每日可用学习时长生成计划；未提供时先询问；
- 记住多轮对话中的课程、时间和可用学习时长；
- 用户修改可用时长后，重新基于数据库数据计算；
- 计划后创建任务必须先获得用户明确 `yes`，禁止自动创建。

### 2.8 mock 调试开关

`project/agent.py` 中增加全局开关：

```python
mock_tool_error: bool = False
```

开启后：

- `get_assignments` 抛出模拟超时异常；
- `create_task` 直接返回失败，不操作数据库；
- 日志仍然保留；
- 用于模拟实验三工具故障测试场景。

本次曾将开关设为 `True` 验证故障模拟，随后按要求恢复为 `False`。当前状态为关闭。

### 2.9 文档

最后只覆盖三个文档：

- `README.md`：完整项目说明；
- `requirements.txt`：`python-dotenv`、`requests`、`openai>=1.0.0`；
- `.gitignore`：排除 `.env`、虚拟环境、所有 `*.log`、`__pycache__`、`*.pyc`。

该步骤未修改 Python 业务代码。

## 3. 关键设计决策

- **命令行优先**：实验三只做终端交互，不引入 Web 框架。
- **工具访问真实数据**：模型只能通过三个工具读取或准备任务，不能直接编造数据库内容。
- **校验与写入分离**：`create_task` 只做校验，`save_confirmed_task` 才真正写库。
- **用户确认优先**：写入前必须经过终端 `yes` 确认，其他输入取消。
- **重复检测放在写入前**：按课程、标题、截止日期三个字段判断，避免无意重复创建。
- **日期双重校验**：Agent 入口校验一次，工具函数内部仍保留日期合法性校验。
- **日志可追溯**：每次工具调用记录时间戳、工具名、入参、返回结果和是否确认写入。
- **固定测试基准日**：`2026-11-06`，用于稳定解释“下周”等相对日期。

## 4. 验证记录

已完成的本地验证：

- `python -m py_compile project/db.py project/tools.py project/agent.py` 通过；
- 临时数据库初始化得到 4 条附录 C 测试数据，重复初始化不重复插入；
- `get_assignments` 课程查询、日期区间、排序和状态过滤结果正确；
- `get_tasks` 状态、课程、优先级和组合过滤结果正确；
- `create_task` 调用前后数据库数量不变；
- 空日期和非法日期不进入确认流程，也不写库；
- 重复任务检测后数据库数量不变；
- `mock_tool_error=True` 时超时/失败路径正常，`False` 时恢复正常；
- 使用模拟模型响应验证了工具调用循环和确认流程。

测试说明：

- 写入测试使用临时数据库，未重置或覆盖项目现有的 `project/study_agent.db`；
- 终端捕获中曾出现 PowerShell 中文编码显示问题，因此部分测试改用 Unicode 转义和 JSON 文件核对，程序本身不受影响；
- `project/agent.log` 中保留了实际运行产生的工具调用记录；测试产生的临时日志已清理；
- 本日志不记录任何 `DEEPSEEK_API_KEY` 的实际值。

## 5. 当前项目结构

```text
StudyAgent/
├── project/
│   ├── agent.py          # 命令行 Agent、工具调用、确认流程、日志
│   ├── db.py             # SQLite 连接、建表、测试数据初始化
│   ├── tools.py          # get_assignments / get_tasks / create_task
│   └── study_agent.db    # 运行时数据库
├── tests/
├── docs/
├── README.md
├── requirements.txt
├── AI_DEV_shturl
├── AI_DEV_LOG.md
└── .gitignore
```

启动命令：

```powershell
python project/agent.py
```

退出命令：

```text
exit
```

当前调试开关：

```python
mock_tool_error: bool = False
```

## 6. 已知限制

- 本版本没有实现 `delete`、`update` 工具，删除请求会被 Agent 拒绝；
- `search_materials` 选做工具未实现；
- 仅提供命令行交互，没有 Web 页面或 Flask 服务；
- 单用户本地 SQLite 数据库，未实现登录、权限和多用户并发；
- 需要可用的 DeepSeek API Key 和网络；模型或接口异常时返回错误提示，不编造数据；
- 工具日志、错误信息和计划结果仅供本地实验与演示使用。

---

## 7. 2026-12-10 增量开发：update_task 与 delete_task

### 7.1 开发目标

在原有 StudyAgent 命令行 Agent 上增量增加任务更新和任务删除能力，与已有的 `create_task` 一起形成“增、删、改”任务管理闭环。要求不破坏原有工具、Agent 循环、`yes` 确认机制、日志和测试流程，不修改数据库表结构。

### 7.2 新增工具

| 工具名 | 功能 | 写入数据库的时机 |
|---|---|---|
| `update_task` | 按 `task_id` 更新已有任务的 `title`、`course`、`due_at`、`priority`、`status` | 工具只返回草稿；用户输入 `yes` 后由 Agent 执行 UPDATE |
| `delete_task` | 按 `task_id` 删除单个任务 | 工具只返回删除前摘要；用户输入 `yes` 后由 Agent 执行 DELETE |

原有 `create_task` 仍保持“只校验并返回待确认草稿”的行为。

### 7.3 核心约束

- **变更操作必须用户确认**：创建、更新、删除都不能由模型直接写库；Agent 在终端展示摘要或修改前后内容，只有用户输入 `yes` 才执行实际数据库操作。
- 输入其他内容（包括 `exit`、空输入）一律取消，不修改数据库。
- `update_task` 只有在结果 `updated=true` 时才算更新成功；`delete_task` 只有在结果 `deleted=true` 时才算删除成功。
- 失败时返回明确错误，不伪造执行成功；用户取消时返回 `cancelled=true`。
- `task_id` 不存在、参数非法、工具超时、数据库执行失败都必须被明确处理。
- 保持原有工具日志：终端 `[工具日志]` 与 `project/agent.log` 双路记录。

### 7.4 关键实现要点

1. 在 `project/tools.py` 新增：
   - `update_task`：校验 `task_id`、标题、课程、日期、优先级和状态，查询任务当前值，返回 `before`、`changes`、`task` 预览；不写库。
   - `delete_task`：校验 `task_id` 并确认任务存在，返回删除前任务快照；不删除。
   - `_normalize_task_id`、`_clean_update_text`、`_clean_update_due_at`：任务 ID、文本字段和日期字段校验。
2. 在 `project/agent.py` 新增：
   - `TOOL_SCHEMAS` 中的 `update_task`、`delete_task` Schema；
   - `TOOL_FUNCTIONS` 注册两个新工具；
   - `save_confirmed_update`、`save_confirmed_delete`：用户确认后的实际 UPDATE / DELETE；
   - `_handle_update_task_confirmation`、`_handle_delete_task_confirmation`：终端摘要、`yes` 读取、结果回传；
   - `execute_tool_call` 新分支：先校验/预览，再进入确认流程。
3. 系统提示词加入新工具说明和规则：
   - 更新必须调用 `update_task`；
   - 删除必须调用 `delete_task`；
   - 两者都必须等待用户 `yes`，禁止自动或批量操作；
   - 失败/取消时不得声称操作成功。
4. 扩展调试开关：
   - `mock_tool_error=True` 时，`update_task`/`delete_task` 模拟工具超时；
   - 默认 `False`，不影响正常业务。
5. 数据库复用现有 `tasks` 表：
   - 不修改表结构、索引和 `database/init_db.sql`；
   - 更新只修改显式提供的字段并刷新 `updated_at`；
   - 删除一次只针对一个 `task_id`，不支持批量删除。
6. 异常处理：
   - `task_id` 不存在：返回 `ok=false, error="任务不存在"`，不进入确认；
   - 参数非法：返回 `ok=false, error="参数校验失败", fields=...`；
   - 工具超时：返回工具超时错误，不写库；
   - 数据库连接/执行失败：返回 `ok=false`、`updated/deleted=false` 和明确错误，不伪造成功。

### 7.5 验证记录

使用临时 SQLite 数据库验证：

- 5 个工具均注册：`get_assignments`、`get_tasks`、`create_task`、`update_task`、`delete_task`；
- 更新成功：数据库数量不变，指定字段正确变化；
- 取消更新：数据库不变；
- 删除成功：任务数量减少 1；
- 取消删除：数据库不变；
- `task_id` 不存在：不触发确认、不写库；
- 非法状态/优先级/日期：返回字段级错误；
- `mock_tool_error=True`：更新/删除模拟超时，不写库；
- 原 `create_task` 回归测试通过，仍按 `yes` 确认后写入。

### 7.6 本次变更说明

- 代码实现阶段只修改了 `project/tools.py` 和 `project/agent.py`；
- 代码实现阶段未修改 `docs/` 下的 Markdown 文档；工具接口文档在后续单独步骤更新；
- 未修改 `database/init_db.sql`；
- 未修改数据库表结构；
- 第 6 节原有的“没有实现 delete/update 工具”是本次增量前的历史记录；本增量已补充更新和删除能力，但仍严格遵守用户 `yes` 确认约束。
