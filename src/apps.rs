//! The app files in `apps/`. One JSON file describes one app.

use include_dir::{include_dir, Dir};
use serde::Deserialize;

static FILES: Dir = include_dir!("$CARGO_MANIFEST_DIR/apps");

#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct App {
    pub name: String,
    /// The program that owns the window, such as `Code.exe`.
    pub exe: String,
    /// Other programs that are part of the app and may sleep with it. Any other child program keeps the app awake.
    #[serde(default)]
    pub helpers: Vec<String>,
    pub sleep: Sleep,
    /// What stops working while it sleeps, or why it must stay awake.
    pub breaks: String,
    /// The app version someone tried. Needed when `sleep` is `yes`.
    pub tested: Option<String>,
}

#[derive(Debug, Clone, Copy, PartialEq, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum Sleep {
    Yes,
    No,
}

impl App {
    /// Is this program part of the app?
    pub fn owns(&self, exe: &str) -> bool {
        self.exe.eq_ignore_ascii_case(exe) || self.helpers.iter().any(|h| h.eq_ignore_ascii_case(exe))
    }
}

pub fn load() -> Vec<App> {
    FILES
        .files()
        .map(|f| parse(&f.path().to_string_lossy(), f.contents_utf8().unwrap_or_default()).expect("checked by tests"))
        .collect()
}

fn parse(file: &str, text: &str) -> Result<App, String> {
    let app: App = serde_json::from_str(text).map_err(|e| format!("apps/{file}: {e}"))?;
    let problem = if app.name.trim().is_empty() || app.breaks.trim().is_empty() {
        "\"name\" and \"breaks\" cannot be empty"
    } else if std::iter::once(&app.exe)
        .chain(&app.helpers)
        .any(|e| !e.to_lowercase().ends_with(".exe") || e.contains(['\\', '/']))
    {
        "\"exe\" and \"helpers\" need the program name only, such as \"Code.exe\""
    } else if app.sleep == Sleep::Yes && app.tested.as_deref().unwrap_or_default().trim().is_empty() {
        "\"sleep\": \"yes\" needs \"tested\" with the version you tried"
    } else {
        return Ok(app);
    };
    Err(format!("apps/{file}: {problem}"))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_app_file_is_valid() {
        let mut seen = std::collections::HashMap::new();
        for f in FILES.files() {
            let file = f.path().to_string_lossy().to_string();
            assert!(file.ends_with(".json"), "apps/{file}: the name must end in .json");
            let app = parse(&file, f.contents_utf8().expect("text")).unwrap_or_else(|e| panic!("{e}"));
            if let Some(other) = seen.insert(app.exe.to_lowercase(), file.clone()) {
                panic!("apps/{file}: {} is already in apps/{other}", app.exe);
            }
        }
    }

    #[test]
    fn mistakes_are_explained() {
        let file = |sleep: &str, exe: &str| {
            parse("x.json", &format!(r#"{{"name":"X","exe":"{exe}","sleep":"{sleep}","breaks":"None"}}"#))
        };
        assert!(file("no", "X.exe").is_ok());
        assert!(file("yes", "X.exe").unwrap_err().contains("tested"));
        assert!(file("no", "C:/X.exe").unwrap_err().contains("program name only"));
        assert!(file("maybe", "X.exe").is_err());
    }
}
