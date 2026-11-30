use anyhow::Result;
use serde_json::{json, Value};
use std::time::Duration;
use ugpt_os_tools::image_detect::{encode_image_data_uri, VerifiedImage};
use ugpt_os_tools::protocol::GuideCard;
use ugpt_os_tools::redact::redact_secrets;

#[derive(Clone)]
pub struct SharedLlmClient {
    http: reqwest::Client,
    pub base_url: String,
    pub model: String,
    pub max_tokens: u32,
}

impl SharedLlmClient {
    pub fn new(base_url: String, model: String, max_tokens: u32) -> Self {
        let http = reqwest::Client::builder()
            .timeout(Duration::from_secs(45))
            .build()
            .expect("http client");
        Self {
            http,
            base_url: base_url.trim_end_matches('/').to_string(),
            model,
            max_tokens,
        }
    }

    pub async fn chat(
        &self,
        system: &str,
        user_text: &str,
        images: &[VerifiedImage],
        max_tokens_override: Option<u32>,
    ) -> Result<String> {
        let user_clean = redact_secrets(user_text);
        let user_content: Value = if images.is_empty() {
            Value::String(user_clean)
        } else {
            let mut parts = vec![json!({"type": "text", "text": user_clean})];
            for img in images.iter().take(2) {
                if let Ok(uri) = encode_image_data_uri(img) {
                    parts.push(json!({
                        "type": "image_url",
                        "image_url": {"url": uri}
                    }));
                }
            }
            Value::Array(parts)
        };

        let body = json!({
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user_content}
            ],
            "temperature": 0.0,
            "max_tokens": max_tokens_override.unwrap_or(self.max_tokens),
            "repetition_penalty": 1.08,
            "chat_template_kwargs": {"enable_thinking": false}
        });

        let url = format!("{}/chat/completions", self.base_url);
        let resp = self.http.post(&url).json(&body).send().await?;
        let status = resp.status();
        let val: Value = resp.json().await?;
        if !status.is_success() {
            anyhow::bail!("LLM HTTP {}: {}", status, val);
        }
        let text = val["choices"][0]["message"]["content"]
            .as_str()
            .unwrap_or("")
            .trim()
            .to_string();
        Ok(strip_think_tags(&text))
    }

    pub async fn generate_error_guide(
        &self,
        cmd: &str,
        exit_code: i32,
        stderr_tail: &str,
        cwd: &str,
    ) -> GuideCard {
        let sys = "You are uGPT Smart Linux Learning Terminal. A command failed. \
                   Respond ONLY with ONE JSON object: \
                   {\"why\":\"1 short sentence\",\"fix_cmd\":\"exact fix command\",\"learn_tip\":\"1 short Linux lesson\",\"next_step\":\"short follow-up\"}.";
        let prompt = format!(
            "Command: `{}`\nExit code: {}\nCWD: {}\nstderr:\n{}",
            redact_secrets(cmd),
            exit_code,
            cwd,
            redact_secrets(stderr_tail).chars().take(600).collect::<String>()
        );
        if let Ok(raw) = self.chat(sys, &prompt, &[], Some(160)).await {
            if let Some(obj) = extract_json(&raw) {
                if let (Some(why), Some(fix)) = (obj["why"].as_str(), obj["fix_cmd"].as_str()) {
                    return GuideCard {
                        why: why.to_string(),
                        fix_cmd: fix.to_string(),
                        learn_tip: obj["learn_tip"]
                            .as_str()
                            .unwrap_or("Inspect command flags with `<cmd> --help` or `man <cmd>`.")
                            .to_string(),
                        next_step: obj["next_step"].as_str().unwrap_or("").to_string(),
                    };
                }
            }
        }
        deterministic_fallback_guide(cmd, exit_code, stderr_tail)
    }
}

pub fn strip_think_tags(raw: &str) -> String {
    let mut s = raw.to_string();
    if let (Some(a), Some(b)) = (s.find("<think>"), s.find("</think>")) {
        if b > a {
            s.replace_range(a..b + "</think>".len(), "");
        }
    } else if let Some(b) = s.find("</think>") {
        // Handle models like Qwen3.5-2B that emit an unpaired closing </think> tag
        s = s[b + "</think>".len()..].to_string();
    }
    let trimmed = s.trim();
    if let Some(rest) = trimmed.strip_prefix("```json") {
        if let Some(end) = rest.rfind("```") {
            return rest[..end].trim().to_string();
        }
    }
    if let Some(rest) = trimmed.strip_prefix("```") {
        if let Some(end) = rest.rfind("```") {
            return rest[..end].trim().to_string();
        }
    }
    trimmed.to_string()
}

pub fn extract_json(raw: &str) -> Option<Value> {
    let clean = strip_think_tags(raw);
    if let Ok(v) = serde_json::from_str::<Value>(&clean) {
        if v.is_object() {
            return Some(v);
        }
    }
    let start = clean.find('{')?;
    let mut depth = 0i32;
    for (idx, ch) in clean[start..].char_indices() {
        match ch {
            '{' => depth += 1,
            '}' => {
                depth -= 1;
                if depth == 0 {
                    let slice = &clean[start..start + idx + 1];
                    if let Ok(v) = serde_json::from_str::<Value>(slice) {
                        if v.is_object() {
                            return Some(v);
                        }
                    }
                    return None;
                }
            }
            _ => {}
        }
    }
    None
}

pub fn deterministic_fallback_guide(cmd: &str, exit_code: i32, stderr: &str) -> GuideCard {
    let low = stderr.to_lowercase();
    if exit_code == 127 || low.contains("command not found") {
        let bin = cmd.split_whitespace().next().unwrap_or("cmd");
        let fix = match bin {
            "gti" => cmd.replacen("gti", "git", 1),
            "pyhton3" => cmd.replacen("pyhton3", "python3", 1),
            "sl" => cmd.replacen("sl", "ls", 1),
            "dokcer" => cmd.replacen("dokcer", "docker", 1),
            "sytemctl" => cmd.replacen("sytemctl", "systemctl", 1),
            _ => format!("sudo apt update && sudo apt install -y {}", bin),
        };
        return GuideCard {
            why: format!("Executable `{}` was not found in $PATH (exit 127).", bin),
            fix_cmd: fix,
            learn_tip: "Exit 127 means the shell could not locate the command; check typos with `which <cmd>`.".into(),
            next_step: "echo $PATH".into(),
        };
    }
    if exit_code == 126 || low.contains("permission denied") {
        let target = cmd.split_whitespace().next().unwrap_or("./script.sh");
        return GuideCard {
            why: "Permission denied when executing or accessing the target path.".into(),
            fix_cmd: if target.starts_with("./") {
                format!("chmod +x {} && {}", target, cmd)
            } else {
                format!("sudo {}", cmd)
            },
            learn_tip: "Linux requires the execute (+x) permission bit for local scripts (`chmod +x`).".into(),
            next_step: format!("ls -la {}", target),
        };
    }
    GuideCard {
        why: format!("Command exited with non-zero code {}.", exit_code),
        fix_cmd: format!("{} --help", cmd.split_whitespace().next().unwrap_or("")),
        learn_tip: "Check stderr and `--help` flags; ask uGPT in plain English for deeper diagnosis.".into(),
        next_step: "ugpt watch".into(),
    }
}

pub fn suggest_next_step_on_success(cmd: &str) -> Option<String> {
    let low = cmd.trim().to_lowercase();
    if low.contains("apt install") && low.contains("nginx") {
        return Some("Next: systemctl status nginx · ss -tulpn | grep :80".into());
    }
    if low.contains("apt install") && low.contains("redis") {
        return Some("Next: systemctl is-active redis-server · redis-cli ping".into());
    }
    if low.starts_with("systemctl restart ") || low.starts_with("sudo systemctl restart ") {
        let unit = low.split_whitespace().last().unwrap_or("service");
        return Some(format!("Next: systemctl status {} --no-pager · journalctl -u {} -n 15", unit, unit));
    }
    if low.starts_with("git commit") {
        return Some("Next: git status -sb · git log -n 3 --oneline".into());
    }
    if low.starts_with("docker compose up") {
        return Some("Next: docker compose ps · docker compose logs --tail=20".into());
    }
    None
}
