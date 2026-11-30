use regex::Regex;
use std::sync::OnceLock;

/// Automatically scrub secrets/tokens/keys before persisting to SQLite ledger or sending to SLM.
pub fn redact_secrets(input: &str) -> String {
    static RULES: OnceLock<Vec<(Regex, &'static str)>> = OnceLock::new();
    let rules = RULES.get_or_init(|| {
        vec![
            (Regex::new(r"(?i)(bearer\s+)[A-Za-z0-9\-._~+/]+=*").unwrap(), "${1}[REDACTED]"),
            (Regex::new(r"(?i)((?:api|secret|access|auth|private|openai|anthropic|hf|github)[_-]?(?:key|token|secret)\s*[=:]\s*)['\x22]?[A-Za-z0-9_\-./+]{8,}['\x22]?").unwrap(), "${1}[REDACTED]"),
            (Regex::new(r"\b(sk-[A-Za-z0-9_\-]{16,}|ghp_[A-Za-z0-9]{20,}|hf_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})\b").unwrap(), "[REDACTED_SECRET]"),
        ]
    });
    let mut out = input.to_string();
    for (re, rep) in rules {
        out = re.replace_all(&out, *rep).to_string();
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_secret_redaction() {
        let raw = "export OPENAI_API_KEY=sk-proj-1234567890abcdef123456 && curl -H 'Authorization: Bearer abcdef123456789'";
        let clean = redact_secrets(raw);
        assert!(!clean.contains("sk-proj-1234567890abcdef"));
        assert!(!clean.contains("abcdef123456789"));
        assert!(clean.contains("[REDACTED"));
    }
}

