//! Persist the user's idle-time preference in their roaming application data folder.

use std::time::Duration;

const DEFAULT_SECONDS: u64 = 10 * 60;
const ALLOWED_SECONDS: [u64; 4] = [5 * 60, 10 * 60, 30 * 60, 60 * 60];

fn settings_path() -> Option<std::path::PathBuf> {
    std::env::var_os("APPDATA").map(|root| std::path::PathBuf::from(root).join("AppSleep").join("unused-seconds"))
}

fn allowed(seconds: u64) -> bool {
    ALLOWED_SECONDS.contains(&seconds)
}

fn parse_seconds(text: &str) -> Option<u64> {
    text.trim().parse::<u64>().ok().filter(|seconds| allowed(*seconds))
}

/// Read the saved preference. Missing, invalid or unreadable settings fall back to ten minutes.
pub fn load() -> Duration {
    let seconds = settings_path()
        .and_then(|path| std::fs::read_to_string(path).ok())
        .and_then(|text| parse_seconds(&text))
        .unwrap_or(DEFAULT_SECONDS);
    Duration::from_secs(seconds)
}

/// Save a supported idle duration.
pub fn save(seconds: u64) -> std::io::Result<()> {
    if !allowed(seconds) {
        return Err(std::io::Error::new(std::io::ErrorKind::InvalidInput, "unsupported idle duration"));
    }
    let path = settings_path().ok_or_else(|| {
        std::io::Error::new(std::io::ErrorKind::NotFound, "APPDATA is not available")
    })?;
    let parent = path.parent().expect("settings path has a parent");
    std::fs::create_dir_all(parent)?;
    std::fs::write(path, seconds.to_string())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_the_four_menu_durations_are_supported() {
        assert!(allowed(5 * 60));
        assert!(allowed(10 * 60));
        assert!(allowed(30 * 60));
        assert!(allowed(60 * 60));
        assert!(!allowed(5));
        assert!(!allowed(15 * 60));
    }

    #[test]
    fn missing_or_invalid_settings_use_the_default() {
        assert_eq!(parse_seconds("not a number"), None);
        assert_eq!(parse_seconds("900"), None);
        assert_eq!(parse_seconds("300"), Some(300));
        assert_eq!(Duration::from_secs(DEFAULT_SECONDS), Duration::from_secs(10 * 60));
    }
}
