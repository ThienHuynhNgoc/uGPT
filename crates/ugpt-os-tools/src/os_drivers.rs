use crate::protocol::WatchdogAlert;
use crate::redact::redact_secrets;
use chrono::Utc;
use serde_json::{json, Value};
use std::process::Command;

/// Collect fast, zero-LLM OS telemetry (native /proc on Linux, ps/df/sysctl fallback on macOS).
pub fn collect_os_metrics() -> Value {
    let load_avg = read_loadavg();
    let mem = read_memory_info();
    let disk = read_disk_usage("/");
    let failed_services = read_failed_systemd_units();
    let os_name = std::env::consts::OS;
    let arch = std::env::consts::ARCH;

    json!({
        "os": os_name,
        "arch": arch,
        "timestamp": Utc::now().to_rfc3339(),
        "load_avg": load_avg,
        "memory": mem,
        "root_disk": disk,
        "failed_systemd_units": failed_services,
    })
}

/// Evaluate zero-LLM OS Watchdog thresholds; emits alerts ONLY when real anomalies exist.
pub fn evaluate_watchdog_alerts(metrics: &Value) -> Vec<WatchdogAlert> {
    let mut alerts = Vec::new();
    let now = Utc::now().to_rfc3339();

    if let Some(used_pct) = metrics["root_disk"]["used_pct"].as_f64() {
        if used_pct >= 90.0 {
            alerts.push(WatchdogAlert {
                severity: "CRITICAL".into(),
                component: "disk".into(),
                message: format!("Root filesystem is {:.1}% full", used_pct),
                suggested_prompt: "find which directory is filling disk and vacuum old logs safely".into(),
                timestamp: now.clone(),
            });
        }
    }

    if let Some(units) = metrics["failed_systemd_units"].as_array() {
        if !units.is_empty() {
            let names: Vec<String> = units
                .iter()
                .filter_map(|v| v.as_str().map(|s| s.to_string()))
                .take(3)
                .collect();
            alerts.push(WatchdogAlert {
                severity: "WARN".into(),
                component: "systemd".into(),
                message: format!("Failed systemd units: {}", names.join(", ")),
                suggested_prompt: format!("diagnose failed systemd unit {}", names[0]),
                timestamp: now.clone(),
            });
        }
    }

    if let Some(mem_pct) = metrics["memory"]["used_pct"].as_f64() {
        if mem_pct >= 92.0 {
            alerts.push(WatchdogAlert {
                severity: "WARN".into(),
                component: "memory".into(),
                message: format!("System RAM usage high at {:.1}%", mem_pct),
                suggested_prompt: "show top 5 processes eating memory".into(),
                timestamp: now,
            });
        }
    }

    alerts
}

/// Get RSS (in KB) of any PID via `ps -o rss= -p <pid>` (works on Linux & macOS).
pub fn get_pid_rss_kb(pid: u32) -> u64 {
    let out = Command::new("ps")
        .args(["-o", "rss=", "-p", &pid.to_string()])
        .output();
    if let Ok(o) = out {
        if o.status.success() {
            return String::from_utf8_lossy(&o.stdout)
                .trim()
                .parse::<u64>()
                .unwrap_or(0);
        }
    }
    0
}

pub fn run_typed_os_tool(tool: &str, args: &Value) -> Value {
    match tool {
        "os.metrics" => collect_os_metrics(),
        "os.top_procs" => {
            let sort = args["sort"].as_str().unwrap_or("cpu");
            let limit = args["limit"].as_u64().unwrap_or(5).clamp(1, 20) as usize;
            let sort_flag = if sort.starts_with("mem") { "-m" } else { "-r" };
            let out = if cfg!(target_os = "linux") {
                let key = if sort.starts_with("mem") { "--sort=-%mem" } else { "--sort=-%cpu" };
                Command::new("ps").args(["aux", key]).output()
            } else {
                Command::new("ps").args(["aux", sort_flag]).output()
            };
            match out {
                Ok(o) => {
                    let text = String::from_utf8_lossy(&o.stdout);
                    let lines: Vec<String> = text
                        .lines()
                        .filter(|l| !l.contains("ugpt-engine") && !l.contains("llama-server") && !l.contains("ugpt-core"))
                        .take(limit + 1)
                        .map(|l| redact_secrets(l))
                        .collect();
                    json!({"ok": true, "lines": lines})
                }
                Err(e) => json!({"ok": false, "error": e.to_string()}),
            }
        }
        "os.disk_usage" => {
            let path = args["path"].as_str().unwrap_or("/");
            read_disk_usage(path)
        }
        "os.ports" => {
            let port_filter = args["port"].as_u64();
            let out = if cfg!(target_os = "linux") {
                Command::new("ss").args(["-tulpn"]).output()
            } else {
                Command::new("lsof").args(["-nP", "-iTCP", "-sTCP:LISTEN"]).output()
            };
            match out {
                Ok(o) => {
                    let text = String::from_utf8_lossy(&o.stdout);
                    let lines: Vec<String> = text
                        .lines()
                        .filter(|l| !l.contains(":18081") && !l.contains("ugpt-engine") && !l.contains("llama-server"))
                        .filter(|l| {
                            if let Some(p) = port_filter {
                                l.contains(&format!(":{}", p)) || l.starts_with("COMMAND") || l.starts_with("Netid")
                            } else {
                                true
                            }
                        })
                        .take(25)
                        .map(|l| redact_secrets(l))
                        .collect();
                    json!({"ok": true, "lines": lines})
                }
                Err(e) => json!({"ok": false, "error": e.to_string()}),
            }
        }
        "os.journal" => {
            let unit = args["unit"].as_str().unwrap_or("");
            let limit = args["limit"].as_u64().unwrap_or(20).clamp(1, 100);
            if cfg!(target_os = "linux") {
                let mut cmd = Command::new("journalctl");
                cmd.args(["--no-pager", "-n", &limit.to_string()]);
                if !unit.is_empty() {
                    cmd.args(["-u", unit]);
                }
                match cmd.output() {
                    Ok(o) => {
                        let s = redact_secrets(&String::from_utf8_lossy(&o.stdout));
                        json!({"ok": o.status.success(), "untrusted_log_data": s.chars().take(2400).collect::<String>()})
                    }
                    Err(e) => json!({"ok": false, "error": e.to_string()}),
                }
            } else {
                json!({"ok": true, "note": "journalctl is Linux/Ubuntu-native; macOS dev host uses unified log", "unit": unit})
            }
        }
        "os.service_status" => {
            let unit = args["unit"].as_str().unwrap_or("nginx");
            if cfg!(target_os = "linux") {
                match Command::new("systemctl").args(["status", unit, "--no-pager"]).output() {
                    Ok(o) => json!({
                        "ok": o.status.success(),
                        "exit_code": o.status.code(),
                        "output": redact_secrets(&String::from_utf8_lossy(&o.stdout)).chars().take(2000).collect::<String>()
                    }),
                    Err(e) => json!({"ok": false, "error": e.to_string()}),
                }
            } else {
                json!({"ok": true, "note": "systemctl runs natively inside Ubuntu / Docker target", "unit": unit})
            }
        }
        _ => json!({"ok": false, "error": format!("Unsupported typed tool: {}", tool)}),
    }
}

fn read_loadavg() -> Value {
    if let Ok(s) = std::fs::read_to_string("/proc/loadavg") {
        let parts: Vec<&str> = s.split_whitespace().collect();
        if parts.len() >= 3 {
            return json!({"1m": parts[0], "5m": parts[1], "15m": parts[2]});
        }
    }
    if let Ok(o) = Command::new("sysctl").args(["-n", "vm.loadavg"]).output() {
        let txt = String::from_utf8_lossy(&o.stdout).trim().to_string();
        return json!({"raw": txt});
    }
    json!({})
}

fn read_memory_info() -> Value {
    if let Ok(s) = std::fs::read_to_string("/proc/meminfo") {
        let mut total_kb = 0u64;
        let mut avail_kb = 0u64;
        for line in s.lines() {
            if line.starts_with("MemTotal:") {
                total_kb = line.split_whitespace().nth(1).and_then(|v| v.parse().ok()).unwrap_or(0);
            } else if line.starts_with("MemAvailable:") {
                avail_kb = line.split_whitespace().nth(1).and_then(|v| v.parse().ok()).unwrap_or(0);
            }
        }
        if total_kb > 0 {
            let used_kb = total_kb.saturating_sub(avail_kb);
            let pct = (used_kb as f64 / total_kb as f64) * 100.0;
            return json!({"total_mb": total_kb / 1024, "avail_mb": avail_kb / 1024, "used_pct": (pct * 10.0).round() / 10.0});
        }
    }
    if let Ok(o) = Command::new("sysctl").args(["-n", "hw.memsize"]).output() {
        let bytes = String::from_utf8_lossy(&o.stdout).trim().parse::<u64>().unwrap_or(0);
        return json!({"total_mb": bytes / (1024 * 1024)});
    }
    json!({})
}

fn read_disk_usage(path: &str) -> Value {
    if let Ok(o) = Command::new("df").args(["-k", path]).output() {
        let s = String::from_utf8_lossy(&o.stdout);
        if let Some(line) = s.lines().nth(1) {
            let cols: Vec<&str> = line.split_whitespace().collect();
            if cols.len() >= 5 {
                let cap_str = cols[4].trim_end_matches('%');
                let used_pct = cap_str.parse::<f64>().unwrap_or(0.0);
                return json!({
                    "path": path,
                    "filesystem": cols[0],
                    "used_pct": used_pct,
                    "avail_kb": cols[3].parse::<u64>().unwrap_or(0),
                });
            }
        }
    }
    json!({"path": path})
}

fn read_failed_systemd_units() -> Vec<String> {
    if !cfg!(target_os = "linux") {
        return Vec::new();
    }
    let out = Command::new("systemctl")
        .args(["--failed", "--no-legend", "--plain"])
        .output();
    match out {
        Ok(o) if o.status.success() => String::from_utf8_lossy(&o.stdout)
            .lines()
            .filter_map(|l| l.split_whitespace().next().map(|s| s.to_string()))
            .collect(),
        _ => Vec::new(),
    }
}

