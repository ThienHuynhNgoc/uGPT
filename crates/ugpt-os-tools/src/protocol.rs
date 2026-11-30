use serde::{Deserialize, Serialize};
use std::collections::HashMap;

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Serialize, Deserialize)]
#[serde(rename_all = "kebab-case")]
pub enum PolicyProfile {
    ReadOnly,
    Dev,
    Admin,
}

impl PolicyProfile {
    pub fn from_str_opt(s: &str) -> Self {
        match s.to_lowercase().as_str() {
            "read-only" | "readonly" | "ro" => Self::ReadOnly,
            "admin" => Self::Admin,
            _ => Self::Dev,
        }
    }

    /// Monotonic privilege narrowing: a child session can never exceed its parent ceiling.
    pub fn clamp_to_parent(self, parent: Self) -> Self {
        if self > parent {
            parent
        } else {
            self
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "SCREAMING_SNAKE_CASE")]
pub enum RouteIntent {
    ExecShell,
    GuideFix,
    OsAgentRead,
    OsAgentMutate,
    MultimodalImage,
    DelegateSubsession,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct RouteDecision {
    pub intent: RouteIntent,
    pub confidence: f32,
    pub stage: String,
    pub latency_ms: f64,
    pub detected_images: Vec<String>,
    pub risk_tier: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct GuideCard {
    pub why: String,
    pub fix_cmd: String,
    pub learn_tip: String,
    pub next_step: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SessionInfo {
    pub id: String,
    pub parent_id: Option<String>,
    pub depth: u32,
    pub policy: PolicyProfile,
    pub cwd: String,
    pub state: String,
    pub last_activity: String,
    pub total_cmds: u64,
    pub total_slm_calls: u64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct WatchdogAlert {
    pub severity: String,
    pub component: String,
    pub message: String,
    pub suggested_prompt: String,
    pub timestamp: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct DaemonStatus {
    pub pid: u32,
    pub daemon_rss_kb: u64,
    pub active_sessions: usize,
    pub max_slm_slots: usize,
    pub busy_slm_slots: usize,
    pub total_stage0_bypasses: u64,
    pub total_slm_requests: u64,
    pub total_p0_guides: u64,
    pub total_p1_user_agents: u64,
    pub total_p2_delegated_agents: u64,
    /// Opaque public engine identifier (never exposes underlying model name, vendor, or internal URL)
    pub engine_id: String,
    pub guardrails_enabled: bool,
    pub svm_loaded: bool,
    pub active_alerts: Vec<WatchdogAlert>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(tag = "op", rename_all = "snake_case")]
pub enum DaemonRequest {
    Ping,
    Status,
    WatchdogStatus,
    RouteOnly {
        input: String,
    },
    SpawnSession {
        parent_id: Option<String>,
        cwd: Option<String>,
        policy: Option<PolicyProfile>,
        allow_install: Option<bool>,
    },
    ListSessions,
    KillSession {
        session_id: String,
    },
    SendInput {
        session_id: String,
        input: String,
        /// Optional priority lane: 0=P0 guide, 1=P1 user, 2=P2 delegated frontier sub-agent
        priority: Option<u8>,
        /// Suppress learning tips/nudges for machine callers (Claude/Codex)
        quiet_mentor: Option<bool>,
        /// Pre-approved mutation capability for Tier-2 (must still pass policy)
        approve_mutation: Option<bool>,
    },
    PostExecGuide {
        session_id: String,
        command: String,
        exit_code: i32,
        stderr_tail: String,
        cwd: String,
    },
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SendInputResponse {
    pub session_id: String,
    pub route: RouteDecision,
    pub executed_shell: bool,
    pub used_slm: bool,
    pub exit_code: Option<i32>,
    pub stdout: String,
    pub stderr: String,
    pub agent_reply: Option<String>,
    pub guide: Option<GuideCard>,
    pub next_step_nudge: Option<String>,
    pub blocked_by_policy: Option<String>,
    pub slot_wait_ms: f64,
    pub total_ms: f64,
    pub metadata: HashMap<String, serde_json::Value>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case")]
pub enum DaemonResponse {
    Pong { version: String },
    Status(DaemonStatus),
    Watchdog { alerts: Vec<WatchdogAlert>, metrics: serde_json::Value },
    Route(RouteDecision),
    Session(SessionInfo),
    Sessions { sessions: Vec<SessionInfo> },
    Killed { killed_ids: Vec<String> },
    InputResult(SendInputResponse),
    GuideResult { guide: Option<GuideCard>, next_step_nudge: Option<String> },
    Error { message: String },
}

