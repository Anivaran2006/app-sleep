//! When may an app sleep? Nothing here talks to Windows, so every rule can be tested.

use std::time::Duration;

/// How long an app must be out of use before it may sleep.
pub const UNUSED: Duration = Duration::from_secs(10 * 60);
/// How long its internet use must have been low.
pub const QUIET: Duration = Duration::from_secs(60);
/// More than this counts as downloading. An idle Chrome with three sites used about 40 KB/s, a slow download 138 KB/s.
// shortcut: a download slower than this is missed, use per-connection counters if someone reports it
pub const BUSY_BYTES_PER_SECOND: u64 = 60 * 1024;

/// What we know about one open app.
#[derive(Debug, Clone)]
pub struct Facts {
    /// Its file says that it may sleep.
    pub allowed: bool,
    /// It has a window that is open or minimized, so there is something to click.
    pub has_window: bool,
    /// Some of a window can be seen on a screen right now, or it is in front.
    pub in_view: bool,
    /// It plays sound or uses the microphone.
    pub sound: bool,
    /// A program it started that is not part of it, such as a build in a terminal.
    pub runs_others: Option<String>,
    /// Processes that could sleep.
    pub helpers: usize,
    pub unused: Duration,
    pub quiet: Duration,
}

impl Facts {
    /// Why it must stay awake whatever happens to memory.
    pub fn must_stay_awake(&self) -> Option<String> {
        let others = self.runs_others.as_ref().map(|p| format!("awake, running {p}"));
        let why = [
            (!self.allowed, "always awake"),
            (!self.has_window, "awake, no window to wake it with"),
            (self.in_view, "awake, on screen"),
            (self.sound, "awake, using sound or the microphone"),
            (others.is_some(), others.as_deref().unwrap_or_default()),
            (self.quiet < QUIET, "awake, using the internet"),
            (self.helpers == 0, "awake, nothing in it can sleep"),
        ]
        .into_iter()
        .find_map(|(yes, why)| yes.then(|| why.into()));
        why
    }
}

/// Less than a fifth of the memory is free.
pub fn memory_is_short(free: u64, total: u64) -> bool {
    free < total / 5
}

/// The app to put to sleep next: the one unused for longest. One at a time, so no more sleep than needed.
pub fn next_to_sleep<K: Copy>(apps: &[(K, Facts)], unused: Duration) -> Option<K> {
    apps.iter()
        .filter(|(_, f)| f.unused >= unused && f.must_stay_awake().is_none())
        .max_by_key(|(_, f)| f.unused)
        .map(|(k, _)| *k)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn idle(minutes: u64) -> Facts {
        let t = Duration::from_secs(minutes * 60);
        Facts {
            allowed: true,
            has_window: true,
            in_view: false,
            sound: false,
            runs_others: None,
            helpers: 5,
            unused: t,
            quiet: t,
        }
    }

    #[test]
    fn the_longest_unused_app_sleeps_first() {
        assert_eq!(next_to_sleep(&[(1, idle(11)), (2, idle(30)), (3, idle(12))], UNUSED), Some(2));
        assert_eq!(next_to_sleep(&[(1, idle(9))], UNUSED), None);
    }

    #[test]
    fn each_rule_alone_keeps_an_app_awake() {
        assert_eq!(idle(60).must_stay_awake(), None);
        let building = Facts { runs_others: Some("cargo.exe".into()), ..idle(60) };
        assert_eq!(building.must_stay_awake().as_deref(), Some("awake, running cargo.exe"));
        let rules: [fn(&mut Facts); 7] = [
            |f| f.allowed = false,
            |f| f.has_window = false,
            |f| f.in_view = true,
            |f| f.sound = true,
            |f| f.runs_others = Some("cargo.exe".into()),
            |f| f.quiet = Duration::from_secs(5),
            |f| f.helpers = 0,
        ];
        for (i, broken) in rules.iter().enumerate() {
            let mut f = idle(60);
            broken(&mut f);
            assert_eq!(next_to_sleep(&[(1, f)], UNUSED), None, "rule {i}");
        }
    }

    #[test]
    fn memory_is_short_below_a_fifth() {
        assert!(memory_is_short(1500, 8000));
        assert!(!memory_is_short(1600, 8000));
    }
}
