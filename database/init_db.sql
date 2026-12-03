-- ============================================================
-- StudyAgent SQLite initialization script
-- Schema aligned with project/db.py and project/study_agent.db
-- Column name check: tasks.course (one word, no space)
-- Test baseline date: 2026-11-06
--
-- Usage examples:
--   sqlite3 study_agent.db < database/init_db.sql
--   sqlite3 database/study_agent.db ".read database/init_db.sql"
-- ============================================================

PRAGMA foreign_keys = ON;

BEGIN TRANSACTION;

-- ------------------------------------------------------------
-- Table: tasks
-- Reuses the Experiment 1 StudyTask task table structure.
-- ------------------------------------------------------------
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

-- ------------------------------------------------------------
-- Indexes
-- ------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_tasks_due      ON tasks(due_date);
CREATE INDEX IF NOT EXISTS idx_tasks_course   ON tasks(course);
CREATE INDEX IF NOT EXISTS idx_tasks_status   ON tasks(status);
CREATE INDEX IF NOT EXISTS idx_tasks_priority ON tasks(priority);

-- ------------------------------------------------------------
-- Sample data from Appendix C.1
-- "未完成" is stored as "待完成"; "已提交" is stored as "已完成".
-- WHERE NOT EXISTS makes the inserts idempotent.
-- ------------------------------------------------------------

INSERT INTO tasks
    (title, course, description, due_date, priority, status, created_at, updated_at)
SELECT
    '链表实验报告', '数据结构', '', '2026-11-09', '中', '待完成',
    '2026-11-06 00:00:00', '2026-11-06 00:00:00'
WHERE NOT EXISTS (
    SELECT 1 FROM tasks
    WHERE course = '数据结构' AND title = '链表实验报告' AND due_date = '2026-11-09'
);

INSERT INTO tasks
    (title, course, description, due_date, priority, status, created_at, updated_at)
SELECT
    'SQL综合练习', '数据库原理', '', '2026-11-11', '中', '待完成',
    '2026-11-06 00:00:00', '2026-11-06 00:00:00'
WHERE NOT EXISTS (
    SELECT 1 FROM tasks
    WHERE course = '数据库原理' AND title = 'SQL综合练习' AND due_date = '2026-11-11'
);

INSERT INTO tasks
    (title, course, description, due_date, priority, status, created_at, updated_at)
SELECT
    '用例建模作业', '软件工程', '', '2026-11-13', '中', '待完成',
    '2026-11-06 00:00:00', '2026-11-06 00:00:00'
WHERE NOT EXISTS (
    SELECT 1 FROM tasks
    WHERE course = '软件工程' AND title = '用例建模作业' AND due_date = '2026-11-13'
);

INSERT INTO tasks
    (title, course, description, due_date, priority, status, created_at, updated_at)
SELECT
    '进程调度实验', '操作系统', '', '2026-11-20', '中', '已完成',
    '2026-11-06 00:00:00', '2026-11-06 00:00:00'
WHERE NOT EXISTS (
    SELECT 1 FROM tasks
    WHERE course = '操作系统' AND title = '进程调度实验' AND due_date = '2026-11-20'
);

COMMIT;
