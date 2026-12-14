"""StudyAgent 工具函数。

三个工具直接对接 ``project/db.py`` 的 SQLite 数据库：

- ``get_assignments``：按课程、截止日期区间和状态查询作业记录。
- ``get_tasks``：按状态、课程查询待办任务及完成情况。
- ``create_task``：只校验任务参数并返回待确认草稿，不写入数据库。
- ``update_task``：只校验更新参数并返回待确认草稿，不写入数据库。
- ``delete_task``：只校验任务是否存在并返回删除前摘要，不执行删除。

本模块不包含 Agent 主循环、模型调用或对话逻辑。
"""

from __future__ import annotations

import sqlite3
from datetime import date

try:  # 作为 project 包导入
    from .db import get_connection
except ImportError:  # 允许在 project 目录内直接导入
    from db import get_connection


__all__ = [
    "get_assignments",
    "get_tasks",
    "create_task",
    "update_task",
    "delete_task",
]

STATUSES = ("待完成", "进行中", "已完成")
PRIORITIES = ("高", "中", "低")
ASSIGNMENT_STATUS_FILTERS = ("未完成", "已提交")
DATE_FORMAT_HINT = "YYYY-MM-DD"

DEFAULT_TASK_ORDER = """
    due_date ASC,
    CASE priority WHEN '高' THEN 0 WHEN '中' THEN 1 ELSE 2 END ASC,
    id ASC
"""
DUE_DATE_ORDER = "due_date ASC, id ASC"


def _select_tasks(
    clauses: list[str],
    params: list[str],
    order_by: str = DEFAULT_TASK_ORDER,
) -> list[dict]:
    """按给定条件查询 tasks 表，按 order_by 排序后返回字典列表。"""
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    sql = f"""
        SELECT id, title, course, description, due_date,
               priority, status, created_at, updated_at
        FROM tasks
        {where}
        ORDER BY {order_by}
    """
    conn = get_connection()
    try:
        rows = conn.execute(sql, params).fetchall()
    finally:
        conn.close()
    return [dict(row) for row in rows]


def get_assignments(
    course: str | None = None,
    due_before: str | None = None,
    due_after: str | None = None,
    sort_by_due: bool = False,
    status_filter: str | None = None,
) -> dict:
    """查询作业记录，返回结构化结果。

    参数：
        course: 可选，课程名称，精确匹配。
        due_before: 可选，截止日期上界，格式 YYYY-MM-DD，包含当天。
        due_after: 可选，截止日期下界，格式 YYYY-MM-DD，包含当天。
        sort_by_due: 可选，为 True 时按截止日期升序排序；默认 False，保持原排序。
        status_filter: 可选，取值为 未完成 / 已提交，分别对应
            status != '已完成' 和 status == '已完成'。

    返回：
        成功时返回 ``{"ok": True, "count": ..., "assignments": [...]}``；
        参数或数据库出错时返回 ``{"ok": False, "error": ...}``。
    """
    fields: dict[str, str] = {}
    course_value = _clean_optional(course, "course", fields)
    due_after_value = _clean_optional(due_after, "due_after", fields)
    due_before_value = _clean_optional(due_before, "due_before", fields)
    status_value = _clean_optional(status_filter, "status_filter", fields)
    sort_value = _clean_bool(sort_by_due, "sort_by_due", fields)

    due_after_date = None
    due_before_date = None
    if due_after_value is not None:
        due_after_date = _parse_date(due_after_value)
        if due_after_date is None:
            fields["due_after"] = f"必须为 {DATE_FORMAT_HINT} 格式的合法日期"
    if due_before_value is not None:
        due_before_date = _parse_date(due_before_value)
        if due_before_date is None:
            fields["due_before"] = f"必须为 {DATE_FORMAT_HINT} 格式的合法日期"

    if (
        due_after_date is not None
        and due_before_date is not None
        and due_after_date > due_before_date
    ):
        fields["due_after"] = "due_after 不能晚于 due_before"

    if status_value is not None and status_value not in ASSIGNMENT_STATUS_FILTERS:
        fields["status_filter"] = (
            f"必须为：{' / '.join(ASSIGNMENT_STATUS_FILTERS)}"
        )

    if fields:
        return _error("参数校验失败", fields=fields)

    clauses: list[str] = []
    params: list[str] = []
    if course_value is not None:
        clauses.append("course = ?")
        params.append(course_value)
    if due_after_value is not None:
        clauses.append("due_date >= ?")
        params.append(due_after_value)
    if due_before_value is not None:
        clauses.append("due_date <= ?")
        params.append(due_before_value)
    if status_value == "未完成":
        clauses.append("status != '已完成'")
    elif status_value == "已提交":
        clauses.append("status = '已完成'")

    order_by = DUE_DATE_ORDER if sort_value else DEFAULT_TASK_ORDER
    try:
        rows = _select_tasks(clauses, params, order_by)
    except sqlite3.Error as exc:
        return _error("数据库查询失败", detail=str(exc))

    assignments = []
    for row in rows:
        item = dict(row)
        item["submitted"] = item["status"] == "已完成"
        assignments.append(item)

    return {
        "ok": True,
        "filters": {
            "course": course_value,
            "due_after": due_after_value,
            "due_before": due_before_value,
            "sort_by_due": sort_value,
            "status_filter": status_value,
        },
        "count": len(assignments),
        "assignments": assignments,
        "message": (
            f"共找到 {len(assignments)} 条作业记录"
            if assignments
            else "未找到符合条件的作业"
        ),
    }


def get_tasks(
    status: str | None = None,
    course: str | None = None,
    priority: str | None = None,
) -> dict:
    """查询待办任务，返回结构化结果及完成情况。

    参数：
        status: 可选，任务状态，取值为 待完成 / 进行中 / 已完成。
        course: 可选，课程名称，精确匹配。
        priority: 可选，优先级，取值为 高 / 中 / 低。

    返回：
        成功时返回 ``{"ok": True, "count": ..., "tasks": [...]}``；
        参数或数据库出错时返回 ``{"ok": False, "error": ...}``。
    """
    fields: dict[str, str] = {}
    status_value = _clean_optional(status, "status", fields)
    course_value = _clean_optional(course, "course", fields)
    priority_value = _clean_optional(priority, "priority", fields)

    if status_value is not None and status_value not in STATUSES:
        fields["status"] = f"必须为：{' / '.join(STATUSES)}"
    if priority_value is not None and priority_value not in PRIORITIES:
        fields["priority"] = f"必须为：{' / '.join(PRIORITIES)}"

    if fields:
        return _error("参数校验失败", fields=fields)

    clauses: list[str] = []
    params: list[str] = []
    if status_value is not None:
        clauses.append("status = ?")
        params.append(status_value)
    if course_value is not None:
        clauses.append("course = ?")
        params.append(course_value)
    if priority_value is not None:
        clauses.append("priority = ?")
        params.append(priority_value)

    try:
        rows = _select_tasks(clauses, params)
    except sqlite3.Error as exc:
        return _error("数据库查询失败", detail=str(exc))

    tasks = []
    for row in rows:
        item = dict(row)
        item["completed"] = item["status"] == "已完成"
        tasks.append(item)

    return {
        "ok": True,
        "filters": {
            "status": status_value,
            "course": course_value,
            "priority": priority_value,
        },
        "count": len(tasks),
        "tasks": tasks,
        "message": (
            f"共找到 {len(tasks)} 条待办任务"
            if tasks
            else "未找到符合条件的待办任务"
        ),
    }


def create_task(
    title: str,
    course: str,
    due_at: str,
    priority: str = "中",
) -> dict:
    """校验创建任务所需的参数，返回待用户确认的草稿。

    本函数不会写入数据库。上层 Agent 必须先把校验结果展示给用户，
    取得明确确认后，再调用后续的写入步骤执行持久化。

    参数：
        title: 任务名称，1-100 个字符。
        course: 所属课程，1-60 个字符。
        due_at: 截止日期，格式 YYYY-MM-DD；写入 tasks 表时对应 due_date 列。
        priority: 优先级，取值为 高 / 中 / 低，缺省为中。

    返回：
        成功时返回 ``{"ok": True, "requires_confirmation": True, ...}``；
        参数不合法时返回 ``{"ok": False, "error": ..., "fields": {...}}``。
    """
    fields: dict[str, str] = {}

    title_value = _clean_required(title, "title", "任务名称不能为空", fields)
    course_value = _clean_required(course, "course", "所属课程不能为空", fields)
    due_at_value = _clean_required(due_at, "due_at", "请填写截止日期", fields)
    priority_value = _clean_priority(priority, fields)

    if title_value is not None and len(title_value) > 100:
        fields["title"] = "任务名称不能超过 100 个字符"
    if course_value is not None and len(course_value) > 60:
        fields["course"] = "所属课程不能超过 60 个字符"

    if due_at_value is not None:
        parsed_due = _parse_date(due_at_value)
        if parsed_due is None:
            fields["due_at"] = f"必须为 {DATE_FORMAT_HINT} 格式的合法日期"
        else:
            due_at_value = parsed_due.isoformat()

    if fields:
        return _error("参数校验失败", fields=fields)

    return {
        "ok": True,
        "requires_confirmation": True,
        "confirmed": False,
        "message": "参数校验通过，尚未写入数据库；请取得用户确认后再执行保存。",
        "task": {
            "title": title_value,
            "course": course_value,
            "due_at": due_at_value,
            "priority": priority_value,
        },
    }


def update_task(
    task_id: int | str | None = None,
    title: str | None = None,
    course: str | None = None,
    due_at: str | None = None,
    priority: str | None = None,
    status: str | None = None,
) -> dict:
    """校验任务更新参数，返回待用户确认的草稿。

    本函数不会写入数据库。真正更新由 Agent 在用户输入 yes 后执行。
    只更新显式提供的字段，至少需要提供一个可更新字段。
    """
    fields: dict[str, str] = {}
    task_id_value = _normalize_task_id(task_id, fields)
    changes: dict[str, str] = {}

    title_value = _clean_update_text(
        title, "title", fields, 100, "任务名称不能为空",
        "任务名称不能超过 100 个字符",
    )
    if title_value is not None:
        changes["title"] = title_value

    course_value = _clean_update_text(
        course, "course", fields, 60, "所属课程不能为空",
        "所属课程不能超过 60 个字符",
    )
    if course_value is not None:
        changes["course"] = course_value

    due_at_value = _clean_update_due_at(due_at, fields)
    if due_at_value is not None:
        changes["due_at"] = due_at_value

    if priority is not None:
        if not isinstance(priority, str):
            fields["priority"] = "必须为字符串"
        else:
            priority_value = priority.strip()
            if priority_value not in PRIORITIES:
                fields["priority"] = f"必须为：{' / '.join(PRIORITIES)}"
            else:
                changes["priority"] = priority_value

    if status is not None:
        if not isinstance(status, str):
            fields["status"] = "必须为字符串"
        else:
            status_value = status.strip()
            if status_value not in STATUSES:
                fields["status"] = f"必须为：{' / '.join(STATUSES)}"
            else:
                changes["status"] = status_value

    if not changes and not fields:
        fields["changes"] = "至少提供一个要更新的字段"

    if fields:
        return _error("参数校验失败", fields=fields)

    conn = get_connection()
    try:
        row = conn.execute(
            """
            SELECT id, title, course, due_date, priority, status
            FROM tasks
            WHERE id = ?
            """,
            (task_id_value,),
        ).fetchone()
    except sqlite3.Error as exc:
        return _error("数据库查询失败", detail=str(exc))
    finally:
        conn.close()

    if row is None:
        return {
            "ok": False,
            "error": "任务不存在",
            "task_id": task_id_value,
        }

    before = {
        "id": row["id"],
        "title": row["title"],
        "course": row["course"],
        "due_at": row["due_date"],
        "priority": row["priority"],
        "status": row["status"],
    }
    after = dict(before)
    after.update(changes)

    return {
        "ok": True,
        "requires_confirmation": True,
        "confirmed": False,
        "message": "参数校验通过，尚未更新数据库；请取得用户确认后再执行保存。",
        "task_id": task_id_value,
        "before": before,
        "changes": changes,
        "task": after,
    }


def delete_task(task_id: int | str | None = None) -> dict:
    """校验任务是否存在，返回待用户确认的删除草稿。

    本函数不会删除数据库记录。真正删除由 Agent 在用户输入 yes 后执行。
    """
    fields: dict[str, str] = {}
    task_id_value = _normalize_task_id(task_id, fields)
    if fields:
        return _error("参数校验失败", fields=fields)

    conn = get_connection()
    try:
        row = conn.execute(
            """
            SELECT id, title, course, due_date, priority, status
            FROM tasks
            WHERE id = ?
            """,
            (task_id_value,),
        ).fetchone()
    except sqlite3.Error as exc:
        return _error("数据库查询失败", detail=str(exc))
    finally:
        conn.close()

    if row is None:
        return {
            "ok": False,
            "error": "任务不存在",
            "task_id": task_id_value,
        }

    task = {
        "id": row["id"],
        "title": row["title"],
        "course": row["course"],
        "due_at": row["due_date"],
        "priority": row["priority"],
        "status": row["status"],
    }

    return {
        "ok": True,
        "requires_confirmation": True,
        "confirmed": False,
        "message": "参数校验通过，尚未删除任务；请取得用户确认后再执行删除。",
        "task_id": task_id_value,
        "task": task,
    }


def _normalize_task_id(value, fields: dict[str, str]) -> int | None:
    """把 task_id 规整为正整数，非法时写入 fields。"""
    if value is None or isinstance(value, bool):
        fields["task_id"] = "任务 ID 必须为正整数"
        return None

    if isinstance(value, int):
        task_id = value
    elif isinstance(value, str) and value.strip().isdigit():
        task_id = int(value.strip())
    else:
        fields["task_id"] = "任务 ID 必须为正整数"
        return None

    if task_id <= 0:
        fields["task_id"] = "任务 ID 必须为正整数"
        return None
    return task_id


def _clean_update_text(
    value,
    field: str,
    fields: dict[str, str],
    max_length: int,
    empty_message: str,
    too_long_message: str,
) -> str | None:
    """清洗更新时的可选文本字段；None 表示未提供。"""
    if value is None:
        return None
    if not isinstance(value, str):
        fields[field] = "必须为字符串"
        return None
    value = value.strip()
    if not value:
        fields[field] = empty_message
        return None
    if len(value) > max_length:
        fields[field] = too_long_message
        return None
    return value


def _clean_update_due_at(value, fields: dict[str, str]) -> str | None:
    """清洗更新时的截止日期；None 表示未提供。"""
    if value is None:
        return None
    if not isinstance(value, str):
        fields["due_at"] = "必须为字符串"
        return None
    value = value.strip()
    if not value:
        fields["due_at"] = "请填写截止日期"
        return None
    parsed = _parse_date(value)
    if parsed is None:
        fields["due_at"] = f"必须为 {DATE_FORMAT_HINT} 格式的合法日期"
        return None
    return parsed.isoformat()


def _clean_optional(
    value: str | None,
    field: str,
    fields: dict[str, str],
) -> str | None:
    """清洗可选字符串参数；空字符串视为未提供。"""
    if value is None:
        return None
    if not isinstance(value, str):
        fields[field] = "必须为字符串"
        return None
    value = value.strip()
    return value or None


def _clean_required(
    value: str | None,
    field: str,
    empty_message: str,
    fields: dict[str, str],
) -> str | None:
    """清洗必填字符串参数。"""
    if value is None:
        fields[field] = empty_message
        return None
    if not isinstance(value, str):
        fields[field] = "必须为字符串"
        return None
    value = value.strip()
    if not value:
        fields[field] = empty_message
        return None
    return value


def _clean_priority(priority: str | None, fields: dict[str, str]) -> str:
    """清洗优先级；缺省或空值按“中”处理。"""
    if priority is None:
        return "中"
    if not isinstance(priority, str):
        fields["priority"] = "必须为字符串"
        return "中"
    priority = priority.strip() or "中"
    if priority not in PRIORITIES:
        fields["priority"] = f"必须为：{' / '.join(PRIORITIES)}"
    return priority


def _clean_bool(
    value: bool | str | None,
    field: str,
    fields: dict[str, str],
) -> bool:
    """清洗可选布尔参数；缺省视为 False。"""
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in ("true", "1", "yes"):
            return True
        if normalized in ("false", "0", "no", ""):
            return False
    fields[field] = "必须为布尔值 true 或 false"
    return False


def _parse_date(value: str) -> date | None:
    """严格解析 YYYY-MM-DD 日期。"""
    if len(value) != 10:
        return None
    if value[4] != "-" or value[7] != "-":
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _error(
    message: str,
    fields: dict[str, str] | None = None,
    detail: str | None = None,
) -> dict:
    """构造统一的失败结果。"""
    result = {"ok": False, "error": message}
    if fields:
        result["fields"] = fields
    if detail:
        result["detail"] = detail
    return result
