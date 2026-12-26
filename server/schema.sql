PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS meta(id INTEGER PRIMARY KEY, revision INTEGER NOT NULL);
INSERT OR IGNORE INTO meta VALUES(1,1);
CREATE TABLE IF NOT EXISTS bots(id TEXT PRIMARY KEY,name TEXT UNIQUE NOT NULL,role TEXT NOT NULL);
INSERT OR IGNORE INTO bots VALUES
 ('he','阿禾','统筹工作，先给结论，再说下一步。'),
 ('lan','阿岚','创意与表达，从读者的角度检查内容。'),
 ('chuan','小川','工程实现，重视测试、故障与可维护性。'),
 ('zhou','老周','研究与复核，区分事实、依据和猜测。');
CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY,name TEXT UNIQUE NOT NULL,team TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS threads(
 id TEXT PRIMARY KEY,title TEXT NOT NULL,project_id TEXT REFERENCES projects,bot_id TEXT NOT NULL REFERENCES bots,updated_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS memories(
 id TEXT PRIMARY KEY,scope TEXT NOT NULL,project_id TEXT REFERENCES projects,bot_id TEXT REFERENCES bots,text TEXT NOT NULL,created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS codes(digest TEXT PRIMARY KEY,expires_at REAL NOT NULL,pairing_id TEXT);
CREATE TABLE IF NOT EXISTS nodes(
 id TEXT PRIMARY KEY,name TEXT NOT NULL,credential TEXT UNIQUE NOT NULL,providers TEXT NOT NULL,
 last_seen REAL NOT NULL,online INTEGER NOT NULL,revoked INTEGER NOT NULL DEFAULT 0,version TEXT NOT NULL,
 auto_update INTEGER,managed INTEGER,pairing_id TEXT
);
CREATE TABLE IF NOT EXISTS runs(
 id TEXT PRIMARY KEY,thread_id TEXT NOT NULL REFERENCES threads,bot_id TEXT NOT NULL REFERENCES bots,
 node_id TEXT NOT NULL REFERENCES nodes,provider TEXT NOT NULL,model TEXT NOT NULL,
 status TEXT NOT NULL,kind TEXT NOT NULL,parent_id TEXT UNIQUE REFERENCES runs,
 reviewer_id TEXT REFERENCES bots,created_at REAL NOT NULL,updated_at REAL NOT NULL,
 error TEXT NOT NULL DEFAULT '',use_memory INTEGER NOT NULL,
 request_id TEXT UNIQUE,request_digest TEXT,lease TEXT,deadline REAL,stage TEXT,receipt TEXT
);
CREATE INDEX IF NOT EXISTS run_queue ON runs(node_id,status,created_at);
CREATE UNIQUE INDEX IF NOT EXISTS active_thread ON runs(thread_id)
 WHERE status IN ('queued','running','cancelling');
CREATE UNIQUE INDEX IF NOT EXISTS busy_node ON runs(node_id)
 WHERE status IN ('running','cancelling');
CREATE TABLE IF NOT EXISTS messages(
 id INTEGER PRIMARY KEY AUTOINCREMENT,thread_id TEXT NOT NULL REFERENCES threads,run_id TEXT NOT NULL REFERENCES runs,
 role TEXT NOT NULL,bot_id TEXT NOT NULL REFERENCES bots,text TEXT NOT NULL,created_at REAL NOT NULL,UNIQUE(run_id,role)
);
CREATE INDEX IF NOT EXISTS message_order ON messages(thread_id,id);
CREATE TABLE IF NOT EXISTS events(
 id INTEGER PRIMARY KEY AUTOINCREMENT,run_id TEXT NOT NULL REFERENCES runs,kind TEXT NOT NULL,note TEXT NOT NULL,created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS event_order ON events(run_id,id);
CREATE TABLE IF NOT EXISTS node_quota(
 node_id TEXT PRIMARY KEY REFERENCES nodes, requested REAL NOT NULL,
 ticket TEXT, claimed INTEGER NOT NULL DEFAULT 0, snapshot TEXT
);
