use base64::Engine;
use regex::Regex;
use std::fs;
use std::io::Read;
use std::path::{Path, PathBuf};
use std::sync::OnceLock;

#[derive(Debug, Clone)]
pub struct VerifiedImage {
    pub raw_token: String,
    pub resolved_path: PathBuf,
    pub mime_type: &'static str,
    pub size_bytes: u64,
}

fn image_token_re() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| {
        Regex::new(
            r#"(?i)(?:file://)?(?:'[^']+\.(?:png|jpe?g|webp|gif|bmp|tiff?)'|"[^"]+\.(?:png|jpe?g|webp|gif|bmp|tiff?)"|(?:~|\.{1,2}|/)?[^\s'"]+\.(?:png|jpe?g|webp|gif|bmp|tiff?))"#,
        )
        .expect("valid image path regex")
    })
}

/// Detect real image magic bytes from file header rather than trusting file extension alone.
pub fn sniff_image_mime(path: &Path) -> Option<&'static str> {
    let mut file = fs::File::open(path).ok()?;
    let mut buf = [0u8; 12];
    let n = file.read(&mut buf).ok()?;
    if n < 4 {
        return None;
    }
    if buf.starts_with(&[0x89, b'P', b'N', b'G', 0x0D, 0x0A, 0x1A, 0x0A]) {
        return Some("image/png");
    }
    if buf[0] == 0xFF && buf[1] == 0xD8 && buf[2] == 0xFF {
        return Some("image/jpeg");
    }
    if buf.starts_with(b"GIF87a") || buf.starts_with(b"GIF89a") {
        return Some("image/gif");
    }
    if n >= 12 && &buf[0..4] == b"RIFF" && &buf[8..12] == b"WEBP" {
        return Some("image/webp");
    }
    if &buf[0..2] == b"BM" {
        return Some("image/bmp");
    }
    if (&buf[0..4] == b"II*\x00") || (&buf[0..4] == b"MM\x00*") {
        return Some("image/tiff");
    }
    None
}

/// Extract candidate image paths from terminal input (handles quotes, file:// URIs, ~ expansion).
pub fn extract_candidate_image_tokens(input: &str) -> Vec<String> {
    image_token_re()
        .find_iter(input)
        .map(|m| m.as_str().to_string())
        .collect()
}

pub fn resolve_token_to_path(token: &str, cwd: &Path) -> PathBuf {
    let mut s = token.trim().to_string();
    if let Some(rest) = s.strip_prefix("file://") {
        s = rest.to_string();
    }
    if (s.starts_with('\'') && s.ends_with('\'')) || (s.starts_with('"') && s.ends_with('"')) {
        s = s[1..s.len() - 1].to_string();
    }
    if let Some(rest) = s.strip_prefix("~/") {
        if let Ok(home) = std::env::var("HOME") {
            return PathBuf::from(home).join(rest);
        }
    }
    let p = PathBuf::from(&s);
    if p.is_absolute() {
        p
    } else {
        cwd.join(p)
    }
}

/// Extract and magic-byte verify existing image files referenced in a prompt.
pub fn find_verified_images(input: &str, cwd: &Path) -> Vec<VerifiedImage> {
    let mut out = Vec::new();
    for tok in extract_candidate_image_tokens(input) {
        let resolved = resolve_token_to_path(&tok, cwd);
        if let Ok(meta) = fs::metadata(&resolved) {
            if meta.is_file() && meta.len() <= 20 * 1024 * 1024 {
                if let Some(mime) = sniff_image_mime(&resolved) {
                    out.push(VerifiedImage {
                        raw_token: tok,
                        resolved_path: resolved,
                        mime_type: mime,
                        size_bytes: meta.len(),
                    });
                }
            }
        }
    }
    out
}

/// Encode verified image as data URI for OpenAI-compatible vision APIs (`mlx_vlm.server` / `llama-server`).
pub fn encode_image_data_uri(img: &VerifiedImage) -> anyhow::Result<String> {
    let bytes = fs::read(&img.resolved_path)?;
    let b64 = base64::engine::general_purpose::STANDARD.encode(bytes);
    Ok(format!("data:{};base64,{}", img.mime_type, b64))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_extract_image_tokens() {
        let toks = extract_candidate_image_tokens("'/home/u/Screen Shot.png' why did nginx fail?");
        assert_eq!(toks.len(), 1);
        assert!(toks[0].contains("Screen Shot.png"));
    }
}
