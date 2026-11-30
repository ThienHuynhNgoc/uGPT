use regex::Regex;
use serde::Deserialize;
use std::collections::{HashMap, HashSet};
use std::path::Path;
use std::sync::OnceLock;
use std::time::Instant;
use ugpt_os_tools::image_detect::extract_candidate_image_tokens;
use ugpt_os_tools::protocol::{RouteDecision, RouteIntent};
use ugpt_os_tools::safety::classify_command;

#[derive(Debug, Deserialize)]
pub struct ExportedSvm {
    pub classes: Vec<String>,
    pub word_idf: Vec<f64>,
    pub word_vocab: HashMap<String, usize>,
    pub char_idf: Vec<f64>,
    pub char_vocab: HashMap<String, usize>,
    pub n_word: usize,
    pub n_char: usize,
    #[allow(dead_code)]
    pub n_struct: usize,
    pub intercept: Vec<f64>,
    pub coef: Vec<Vec<f64>>,
}

pub struct DecisionEngine {
    svm: Option<ExportedSvm>,
    path_bins: HashSet<String>,
}

fn known_bins() -> &'static HashSet<&'static str> {
    static SET: OnceLock<HashSet<&'static str>> = OnceLock::new();
    SET.get_or_init(|| {
        [
            "ls", "cd", "pwd", "cat", "head", "tail", "grep", "rg", "awk", "sed", "cut", "sort",
            "uniq", "wc", "tr", "find", "fd", "cp", "mv", "rm", "mkdir", "rmdir", "touch", "chmod",
            "chown", "ln", "tar", "gzip", "gunzip", "zip", "unzip", "curl", "wget", "ssh", "scp",
            "rsync", "ping", "dig", "ss", "netstat", "ip", "ufw", "iptables", "ps", "top", "htop",
            "free", "df", "du", "uptime", "kill", "pkill", "killall", "systemctl", "journalctl",
            "dmesg", "apt", "apt-get", "dpkg", "snap", "docker", "podman", "kubectl", "git", "gh",
            "make", "cmake", "cargo", "rustc", "go", "python", "python3", "pip", "uv", "node",
            "npm", "npx", "bun", "pytest", "vim", "nvim", "nano", "less", "more", "echo", "printf",
            "export", "env", "alias", "which", "whereis", "man", "sudo", "su", "whoami", "id",
            "uname", "lsb_release", "lscpu", "lsblk", "mount", "umount", "crontab", "tmux",
            "screen", "convert", "ffmpeg", "xdg-open", "open", "file", "stat", "diff", "patch",
            "jq", "yq", "openssl", "base64", "sha256sum", "md5sum", "tree", "watch", "xargs",
            "tee", "claude", "codex", "gemini", "ugpt", "bash", "zsh", "sh", "source", "history",
            "clear", "exit", "true", "false", "sleep", "date", "hostname",
        ]
        .into_iter()
        .collect()
    })
}

fn file_image_cmds() -> &'static HashSet<&'static str> {
    static SET: OnceLock<HashSet<&'static str>> = OnceLock::new();
    SET.get_or_init(|| {
        [
            "cp", "mv", "rm", "ls", "stat", "file", "chmod", "chown", "scp", "rsync", "tar",
            "zip", "convert", "magick", "ffmpeg", "xdg-open", "open", "sha256sum", "md5sum", "du",
            "ln", "git",
        ]
        .into_iter()
        .collect()
    })
}

fn ambiguous_words() -> &'static HashSet<&'static str> {
    static SET: OnceLock<HashSet<&'static str>> = OnceLock::new();
    SET.get_or_init(|| {
        [
            "find", "kill", "top", "free", "watch", "file", "open", "head", "tail", "sort", "cut",
            "cat", "diff", "patch", "man", "id", "env", "clear", "exit", "which", "history",
            "mount", "test", "sleep",
            // Common English verbs that collide with /usr/bin POSIX utilities (e.g. /usr/bin/install, look, write, time, what)
            "install", "look", "read", "write", "script", "time", "what", "who", "users", "groups",
            "yes", "reset", "split", "join", "paste", "link", "wait", "sync", "make", "info",
            "help", "show", "check", "clean", "start", "stop", "restart", "update", "upgrade",
            "fix", "debug", "create", "delete", "remove", "run",
        ]
        .into_iter()
        .collect()
    })
}

fn word_re() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"(?u)\b\w+\b").unwrap())
}

fn env_assign_re() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"^[A-Za-z_][A-Za-z0-9_]*=.*$").unwrap())
}

fn flag_re() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"^-[A-Za-z0-9-]").unwrap())
}

fn scan_path_bins() -> HashSet<String> {
    let mut set = HashSet::new();
    if let Ok(path_var) = std::env::var("PATH") {
        for dir in path_var.split(':') {
            if let Ok(entries) = std::fs::read_dir(dir) {
                for entry in entries.flatten() {
                    if let Ok(name) = entry.file_name().into_string() {
                        set.insert(name);
                    }
                }
            }
        }
    }
    set
}

fn shell_split(s: &str) -> Vec<String> {
    let mut out = Vec::new();
    let mut cur = String::new();
    let mut in_single = false;
    let mut in_double = false;
    for ch in s.chars() {
        match ch {
            '\'' if !in_double => {
                in_single = !in_single;
                cur.push(ch);
            }
            '"' if !in_single => {
                in_double = !in_double;
                cur.push(ch);
            }
            c if c.is_whitespace() && !in_single && !in_double => {
                if !cur.is_empty() {
                    out.push(std::mem::take(&mut cur));
                }
            }
            c => cur.push(c),
        }
    }
    if !cur.is_empty() {
        out.push(cur);
    }
    out
}

impl DecisionEngine {
    pub fn load(svm_path: Option<&Path>) -> Self {
        let svm = svm_path.and_then(|p| {
            std::fs::read_to_string(p)
                .ok()
                .and_then(|s| serde_json::from_str::<ExportedSvm>(&s).ok())
        });
        Self {
            svm,
            path_bins: scan_path_bins(),
        }
    }

    pub fn has_svm(&self) -> bool {
        self.svm.is_some()
    }

    fn is_known_executable(&self, cmd_base: &str) -> bool {
        known_bins().contains(cmd_base) || self.path_bins.contains(cmd_base)
    }

    pub fn route(&self, raw_input: &str) -> RouteDecision {
        let t0 = Instant::now();
        let trimmed = raw_input.trim();
        let detected_images = extract_candidate_image_tokens(trimmed);
        let risk = classify_command(trimmed).label().to_string();

        // Explicit user overrides: `!` forces shell, `@` forces agent/multimodal
        if let Some(rest) = trimmed.strip_prefix('!') {
            return RouteDecision {
                intent: RouteIntent::ExecShell,
                confidence: 1.0,
                stage: "explicit_override_shell".into(),
                latency_ms: t0.elapsed().as_secs_f64() * 1000.0,
                detected_images: extract_candidate_image_tokens(rest),
                risk_tier: classify_command(rest).label().to_string(),
            };
        }
        if let Some(rest) = trimmed.strip_prefix('@') {
            let imgs = extract_candidate_image_tokens(rest);
            let intent = if !imgs.is_empty() {
                RouteIntent::MultimodalImage
            } else {
                RouteIntent::OsAgentRead
            };
            return RouteDecision {
                intent,
                confidence: 1.0,
                stage: "explicit_override_agent".into(),
                latency_ms: t0.elapsed().as_secs_f64() * 1000.0,
                detected_images: imgs,
                risk_tier: risk,
            };
        }

        // Stage 0: Fast Deterministic POSIX AST + PATH + Image-Path Check (<0.2ms)
        if let Some(intent) = self.stage0_fast_path(trimmed, &detected_images) {
            return RouteDecision {
                intent,
                confidence: 0.99,
                stage: "stage0_deterministic".into(),
                latency_ms: t0.elapsed().as_secs_f64() * 1000.0,
                detected_images,
                risk_tier: risk,
            };
        }

        // Stage 1: Native Rust Linear SVM (TF-IDF char/word + 17 POSIX/Image AST features)
        if let Some(svm) = &self.svm {
            let (intent, conf) = self.predict_svm(svm, trimmed, &detected_images);
            return RouteDecision {
                intent,
                confidence: conf,
                stage: "stage1_rust_svm".into(),
                latency_ms: t0.elapsed().as_secs_f64() * 1000.0,
                detected_images,
                risk_tier: risk,
            };
        }

        // Fallback heuristic if SVM JSON was not provided
        let intent = Self::fallback_heuristic(trimmed, &detected_images);
        RouteDecision {
            intent,
            confidence: 0.72,
            stage: "stage1_heuristic_fallback".into(),
            latency_ms: t0.elapsed().as_secs_f64() * 1000.0,
            detected_images,
            risk_tier: risk,
        }
    }

    fn stage0_fast_path(&self, s: &str, imgs: &[String]) -> Option<RouteIntent> {
        let lower = s.to_lowercase();
        if lower.contains("exit=") && lower.contains("stderr=") {
            return Some(RouteIntent::GuideFix);
        }
        let toks = shell_split(s);
        if toks.is_empty() {
            return Some(RouteIntent::ExecShell);
        }
        let has_img = !imgs.is_empty();
        if has_img && toks.len() == 1 {
            return Some(RouteIntent::MultimodalImage);
        }

        let mut idx = 0;
        while idx < toks.len() && env_assign_re().is_match(&toks[idx]) {
            idx += 1;
        }
        let cmd = toks.get(idx).map(|x| x.as_str()).unwrap_or("");
        let mut cmd_base = Path::new(cmd)
            .file_name()
            .and_then(|x| x.to_str())
            .unwrap_or(cmd);
        if cmd_base == "sudo" && idx + 1 < toks.len() {
            let next = &toks[idx + 1];
            cmd_base = Path::new(next)
                .file_name()
                .and_then(|x| x.to_str())
                .unwrap_or(next);
        }

        // Never hijack file-manipulation commands on images (cp, mv, rm, ls, convert, ffmpeg, scp)
        if has_img && file_image_cmds().contains(cmd_base) && !s.contains('?') {
            if !ambiguous_words().contains(cmd_base) || toks.len() <= 3 {
                return Some(RouteIntent::ExecShell);
            }
        }
        if has_img {
            return Some(RouteIntent::MultimodalImage);
        }

        if (cmd.starts_with("./")
            || cmd.starts_with('/')
            || (self.is_known_executable(cmd_base) && !ambiguous_words().contains(cmd_base)))
            && !s.contains('?')
        {
            return Some(RouteIntent::ExecShell);
        }

        if ambiguous_words().contains(cmd_base) && !s.contains('?') {
            let has_flag = toks[idx + 1..].iter().any(|t| flag_re().is_match(t));
            if has_flag || toks.len() == 1 {
                return Some(RouteIntent::ExecShell);
            }
        }
        None
    }

    fn structural_features(&self, s: &str, imgs: &[String]) -> [f64; 17] {
        let lower = s.to_lowercase();
        let has_img = if imgs.is_empty() { 0.0 } else { 1.0 };
        let toks = shell_split(s);
        let first = toks.first().map(|x| x.as_str()).unwrap_or("");
        let mut idx = 0;
        let mut has_env_assign = 0.0;
        while idx < toks.len() && env_assign_re().is_match(&toks[idx]) {
            has_env_assign = 1.0;
            idx += 1;
        }
        let cmd = toks.get(idx).map(|x| x.as_str()).unwrap_or(first);
        let mut cmd_base = Path::new(cmd)
            .file_name()
            .and_then(|x| x.to_str())
            .unwrap_or(cmd);
        if cmd_base == "sudo" && idx + 1 < toks.len() {
            let next = &toks[idx + 1];
            cmd_base = Path::new(next)
                .file_name()
                .and_then(|x| x.to_str())
                .unwrap_or(next);
        }

        let is_known = if self.is_known_executable(cmd_base)
            || cmd.starts_with("./")
            || cmd.starts_with('/')
        {
            1.0
        } else {
            0.0
        };
        let is_file_img = if file_image_cmds().contains(cmd_base) { 1.0 } else { 0.0 };
        let is_ambig = if ambiguous_words().contains(cmd_base) { 1.0 } else { 0.0 };
        let has_flag = if toks.iter().skip(1).any(|t| flag_re().is_match(t)) {
            1.0
        } else {
            0.0
        };
        let has_pipe = if [" | ", " && ", " || ", " > ", " >> ", " 2>&1", "$(", "; "]
            .iter()
            .any(|op| s.contains(op))
        {
            1.0
        } else {
            0.0
        };
        let has_q = if s.contains('?') { 1.0 } else { 0.0 };
        let has_exit = if lower.contains("exit=") && lower.contains("stderr=") {
            1.0
        } else {
            0.0
        };
        let bare_img = if has_img > 0.5 && toks.len() == 1 { 1.0 } else { 0.0 };
        let word_count = (toks.len().min(20) as f64) / 20.0;

        let f_low = first.to_lowercase();
        let has_nl = if matches!(
            f_low.as_str(),
            "why" | "how" | "what" | "which" | "where" | "when" | "show" | "check" | "explain"
                | "tell" | "inspect" | "summarize" | "analyze" | "compare" | "read" | "look"
                | "debug" | "parse" | "extract" | "install" | "uninstall" | "restart" | "clean"
                | "enable" | "disable" | "update" | "upgrade" | "create" | "configure" | "set"
                | "add" | "remove" | "fix" | "spawn" | "delegate" | "launch" | "start" | "fork"
                | "spin" | "open" | "hand" | "offload" | "allocate" | "run" | "can" | "is"
                | "kiểm" | "xem" | "cài" | "dọn" | "đọc" | "tạo" | "mở"
        ) {
            1.0
        } else {
            0.0
        };

        let has_del = if [
            "spawn", "delegate", "sub-session", "subsession", "sub-agent", "child session",
            "child agent", "worker session", "worker agent", "parallel", "background agent",
            "background session", "new session", "session agent", "agent phụ", "offload", "fork a",
        ]
        .iter()
        .any(|k| lower.contains(k))
        {
            1.0
        } else {
            0.0
        };

        let has_mut = if [
            "install", "uninstall", "restart", "stop and disable", "clean up", "enable ufw",
            "update all", "upgrade", "increase", "rotate", "reload", "change timezone",
            "fix permissions", "remove dangling", "configure", "set up", "create a", "terminate",
            "mount ", "generate a", "cài đặt", "dọn dẹp", "clear stale", "kill the",
            "kill whatever",
        ]
        .iter()
        .any(|k| lower.contains(k))
        {
            1.0
        } else {
            0.0
        };

        let likely_typo = if cmd_base.chars().all(|c| c.is_ascii_alphabetic())
            && cmd_base.len() >= 2
            && is_known < 0.5
            && has_nl < 0.5
            && toks.len() <= 5
        {
            1.0
        } else {
            0.0
        };

        let has_unix_path = if toks
            .iter()
            .skip(1)
            .any(|t| t.starts_with('/') || t.starts_with("./") || t.starts_with("~/"))
        {
            1.0
        } else {
            0.0
        };
        let has_non_ascii = if s.chars().any(|c| (c as u32) > 127) {
            1.0
        } else {
            0.0
        };

        [
            has_img, is_known, is_file_img, is_ambig, has_flag, has_pipe, has_q, has_exit,
            bare_img, word_count, has_nl, has_del, has_mut, likely_typo, has_unix_path,
            has_env_assign, has_non_ascii,
        ]
    }

    fn predict_svm(&self, svm: &ExportedSvm, s: &str, imgs: &[String]) -> (RouteIntent, f32) {
        let lower = s.to_lowercase();

        // 1. Word 1-2 gram TF-IDF (sublinear tf + L2 norm)
        let words: Vec<&str> = word_re().find_iter(&lower).map(|m| m.as_str()).collect();
        let mut word_tf: HashMap<usize, f64> = HashMap::new();
        for i in 0..words.len() {
            if let Some(&idx) = svm.word_vocab.get(words[i]) {
                *word_tf.entry(idx).or_insert(0.0) += 1.0;
            }
            if i + 1 < words.len() {
                let bg = format!("{} {}", words[i], words[i + 1]);
                if let Some(&idx) = svm.word_vocab.get(&bg) {
                    *word_tf.entry(idx).or_insert(0.0) += 1.0;
                }
            }
        }
        let mut word_vec: Vec<(usize, f64)> = word_tf
            .into_iter()
            .map(|(i, c)| (i, (1.0 + c.ln()) * svm.word_idf[i]))
            .collect();
        let w_norm = word_vec.iter().map(|(_, v)| v * v).sum::<f64>().sqrt();
        if w_norm > 0.0 {
            for (_, v) in &mut word_vec {
                *v /= w_norm;
            }
        }

        // 2. Char_wb 3-4 gram TF-IDF (sublinear tf + L2 norm)
        let mut char_tf: HashMap<usize, f64> = HashMap::new();
        for tok in lower.split_whitespace() {
            let padded: Vec<char> = format!(" {} ", tok).chars().collect();
            for n in 3..=4 {
                if padded.len() >= n {
                    for w in padded.windows(n) {
                        let gram: String = w.iter().collect();
                        if let Some(&idx) = svm.char_vocab.get(&gram) {
                            *char_tf.entry(idx).or_insert(0.0) += 1.0;
                        }
                    }
                }
            }
        }
        let mut char_vec: Vec<(usize, f64)> = char_tf
            .into_iter()
            .map(|(i, c)| (i, (1.0 + c.ln()) * svm.char_idf[i]))
            .collect();
        let c_norm = char_vec.iter().map(|(_, v)| v * v).sum::<f64>().sqrt();
        if c_norm > 0.0 {
            for (_, v) in &mut char_vec {
                *v /= c_norm;
            }
        }

        // 3. Structural features
        let struct_feats = self.structural_features(s, imgs);

        // LinearSVC scores per class
        let mut scores = vec![0.0f64; svm.classes.len()];
        for (ci, score) in scores.iter_mut().enumerate() {
            let row = &svm.coef[ci];
            let mut acc = svm.intercept[ci];
            for &(wi, wv) in &word_vec {
                acc += row[wi] * wv;
            }
            for &(gi, gv) in &char_vec {
                acc += row[svm.n_word + gi] * gv;
            }
            let base = svm.n_word + svm.n_char;
            for (si, &sv) in struct_feats.iter().enumerate() {
                if base + si < row.len() {
                    acc += row[base + si] * sv;
                }
            }
            *score = acc;
        }

        let mut best_i = 0;
        let mut best_s = f64::NEG_INFINITY;
        let mut second_s = f64::NEG_INFINITY;
        for (i, &sc) in scores.iter().enumerate() {
            if sc > best_s {
                second_s = best_s;
                best_s = sc;
                best_i = i;
            } else if sc > second_s {
                second_s = sc;
            }
        }
        let margin = (best_s - second_s).max(0.0);
        let conf = (1.0 / (1.0 + (-margin * 2.0).exp())) as f32;
        (parse_intent(&svm.classes[best_i]), conf)
    }

    fn fallback_heuristic(s: &str, imgs: &[String]) -> RouteIntent {
        if !imgs.is_empty() {
            return RouteIntent::MultimodalImage;
        }
        let low = s.to_lowercase();
        if ["spawn", "delegate", "parallel", "child ", "sub-session", "background"]
            .iter()
            .any(|k| low.contains(k))
        {
            RouteIntent::DelegateSubsession
        } else if ["install", "restart", "clean", "enable", "configure", "kill "]
            .iter()
            .any(|k| low.contains(k))
        {
            RouteIntent::OsAgentMutate
        } else if s.contains('?')
            || ["why ", "how ", "what ", "which ", "show ", "check ", "explain "]
                .iter()
                .any(|w| low.starts_with(w))
        {
            RouteIntent::OsAgentRead
        } else {
            RouteIntent::GuideFix
        }
    }
}

fn parse_intent(s: &str) -> RouteIntent {
    match s {
        "EXEC_SHELL" => RouteIntent::ExecShell,
        "GUIDE_FIX" => RouteIntent::GuideFix,
        "OS_AGENT_READ" => RouteIntent::OsAgentRead,
        "OS_AGENT_MUTATE" => RouteIntent::OsAgentMutate,
        "MULTIMODAL_IMAGE" => RouteIntent::MultimodalImage,
        "DELEGATE_SUBSESSION" => RouteIntent::DelegateSubsession,
        _ => RouteIntent::OsAgentRead,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_stage0_protects_image_shell_commands() {
        let eng = DecisionEngine::load(None);
        assert_eq!(eng.route("cp ./err.png /tmp/b.png").intent, RouteIntent::ExecShell);
        assert_eq!(eng.route("./err.png").intent, RouteIntent::MultimodalImage);
        assert_eq!(eng.route("./err.png why did nginx fail?").intent, RouteIntent::MultimodalImage);
        assert_eq!(eng.route("ls -la /var/log").intent, RouteIntent::ExecShell);
        assert_eq!(eng.route("!echo hello").intent, RouteIntent::ExecShell);
        assert_eq!(eng.route("@why is cpu high").intent, RouteIntent::OsAgentRead);
    }

    #[test]
    fn test_exported_rust_svm_loads_and_routes() {
        let svm_path = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../models/decision_svm.json");
        let eng = DecisionEngine::load(Some(&svm_path));
        assert!(eng.has_svm(), "Expected models/decision_svm.json to load");
        assert_eq!(eng.route("why is my cpu at 100% right now?").intent, RouteIntent::OsAgentRead);
        assert_eq!(eng.route("install nginx and start it on boot").intent, RouteIntent::OsAgentMutate);
        assert_eq!(eng.route("spawn 2 parallel worker sessions for log audit").intent, RouteIntent::DelegateSubsession);
        assert_eq!(eng.route("gti status").intent, RouteIntent::GuideFix);
    }
}
