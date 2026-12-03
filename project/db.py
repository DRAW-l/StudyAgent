"""StudyAgent SQLite 数据库模块。

复用实验一 StudyTask 的 ``tasks`` 表结构，提供建表、连接管理和附录 C
测试数据的幂等初始化。本模块只负责数据持久化，不包含 Agent 循环或聊天逻辑。
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

DB_FILENAME = "study_agent.db"
DB_PATH = Path(__file__).resolve().parent / DB_FILENAME

# 与实验一 StudyTask 的 schema.sql 保持一致。
SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS tasks (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT    NOT NULL,
    course      TEXT    NOT NULL,
    description TEXT    NOT NULL DEFAULT '',
    due_date    TEXT    NOT NULL,
    priority    TEXT    NOT NULL DEFAULT '中',
    status      TEXT    NOT NULL DEFAULT '待完成',
    created_at  TEXT    NOT NULL,
    updated_at  TEXT    NOT NULL,
    CONSTRAINT ck_title_len   CHECK (length(title) BETWEEN 1 AND 100),
    CONSTRAINT ck_course_len  CHECK (length(course) BETWEEN 1 AND 60),
    CONSTRAINT ck_desc_len    CHECK (length(description) <= 1000),
    CONSTRAINT ck_due_format  CHECK (due_date GLOB
        '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    CONSTRAINT ck_priority    CHECK (priority IN ('高', '中', '低')),
    CONSTRAINT ck_status      CHECK (status IN ('待完成', '进行中', '已完成'))
);

CREATE INDEX IF NOT EXISTS idx_tasks_due      ON tasks(due_date);
CREATE INDEX IF NOT EXISTS idx_tasks_course   ON tasks(course);
CREATE INDEX IF NOT EXISTS idx_tasks_status   ON tasks(status);
CREATE INDEX IF NOT EXISTS idx_tasks_priority ON tasks(priority);
"""

# 附录 C.1 建议测试数据：(课程, 作业, 截止日, 备注状态)。
APPENDIX_C_TASKS = (
    ("数据结构", "链表实验报告", "2026-11-09", "未完成"),
    ("数据库原理", "SQL综合练习", "2026-11-11", "未完成"),
    ("软件工程", "用例建模作业", "2026-11-13", "未完成"),
    ("操作系统", "进程调度实验", "2026-11-20", "已提交"),
)

# 实验一的状态枚举为 待完成 / 进行中 / 已完成，此处显式映射附录 C 的备注状态。
STATUS_MAP = {
    "未完成": "待完成",
    "已提交": "已完成",
}

# 固定基准测试日期，保证预置数据的 created_at / updated_at 可复现。
BASELINE_TIMESTAMP = "2026-11-06 00:00:00"


def get_connection(db_path: str | Path = DB_PATH) -> sqlite3.Connection:
    """打开数据库连接，并按实验一的约定返回字典式行对象。"""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: str | Path = DB_PATH) -> Path:
    """自动建表并写入附录 C 测试数据。

    重复调用是安全的：已存在的测试数据不会再次插入。
    返回实际使用的数据库文件路径。
    """
    path = Path(db_path)
    if path.parent != Path(""):
        path.parent.mkdir(parents=True, exist_ok=True)

    conn = get_connection(path)
    try:
        conn.executescript(SCHEMA_SQL)
        _seed_appendix_c_tasks(conn)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    return path


def _seed_appendix_c_tasks(conn: sqlite3.Connection) -> None:
    """插入附录 C 测试数据；以课程 + 作业 + 截止日判断是否已存在。"""
    for course, title, due_date, remark_status in APPENDIX_C_TASKS:
        exists = conn.execute(
            """
            SELECT 1 FROM tasks
            WHERE course = ? AND title = ? AND due_date = ?
            """,
            (course, title, due_date),
        ).fetchone()
        if exists:
            continue

        conn.execute(
            """
            INSERT INTO tasks
                (title, course, description, due_date,
                 priority, status, created_at, updated_at)
            VALUES (?, ?, '', ?, '中', ?, ?, ?)
            """,
            (
                title,
                course,
                due_date,
                STATUS_MAP[remark_status],
                BASELINE_TIMESTAMP,
                BASELINE_TIMESTAMP,
            ),
        )
