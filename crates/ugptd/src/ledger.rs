use anyhow::Result;
use chrono::Utc;
use rusqlite::{params, Connection};
use std::path::Path;
use std::sync::Mutex;
use ugpt_os_tools::redact::redact_secrets;

pub struct AuditLedger {
    conn: Mutex<Connection>,
}

impl AuditLedger {
    pub fn open(path: &Path) -> Result<Self> {
        if let Some(parent) = path.parent() {
            std::fs::create_dir_all(parent)?;
        }
        let conn = Connection::open(path)?;
        conn.execute_batch(
            "PRAGMA journal_mode=WAL;
             PRAGMA synchronous=NORMAL;
             CREATE TABLE IF NOT EXISTS events (
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               ts TEXT NOT NULL,
               session_id TEXT NOT NULL,
               parent_id TEXT,
               intent TEXT NOT NULL,
               stage TEXT NOT NULL,
               input_redacted TEXT NOT NULL,
               used_slm INTEGER NOT NULL,
               exit_code INTEGER,
               policy_note TEXT
             );",
        )?;
        Ok(Self {
            conn: Mutex::new(conn),
        })
    }

    pub fn record_event(
        &self,
        session_id: &str,
        parent_id: Option<&str>,
        intent: &str,
        stage: &str,
        raw_input: &str,
        used_slm: bool,
        exit_code: Option<i32>,
        policy_note: Option<&str>,
    ) {
        let clean = redact_secrets(raw_input);
        let ts = Utc::now().to_rfc3339();
        if let Ok(conn) = self.conn.lock() {
            let _ = conn.execute(
                "INSERT INTO events (ts, session_id, parent_id, intent, stage, input_redacted, used_slm, exit_code, policy_note)
                 VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9)",
                params![
                    ts,
                    session_id,
                    parent_id,
                    intent,
                    stage,
                    clean,
                    if used_slm { 1 } else { 0 },
                    exit_code,
                    policy_note
                ],
            );
        }
    }
}

