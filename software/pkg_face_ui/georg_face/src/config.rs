//! Tunable values from `config/config.yaml` (in pkg_face_ui).
//!
//! Read at start from `$FACE_CONFIG`, otherwise `/config/config.yaml` (mounted in Docker).
//! If that file is missing or invalid, the app exits with an error.

use std::sync::OnceLock;

use serde::Deserialize;

const DEFAULT_PATH: &str = "/config/config.yaml";

#[derive(Deserialize, Debug)]
#[serde(deny_unknown_fields)]
pub struct Config {
    pub camera: Camera,
    pub eyes: Eyes,
    pub blink: Blink,
    pub idle: Idle,
}

/// Camera -> eyes conversion (gaze.rs).
#[derive(Deserialize, Debug)]
#[serde(deny_unknown_fields)]
pub struct Camera {
    pub invert_x: bool,
    pub invert_y: bool,
    /// Camera position relative to the middle between the eyes (mm).
    pub offset_x_mm: f32,
    pub offset_y_mm: f32,
    /// Used when the message has no z (mm).
    pub assumed_distance_mm: f32,
    /// Face at this angle -> eyes at the edge.
    pub max_gaze_angle_deg: f32,
}

/// Eye movement (face.rs).
#[derive(Deserialize, Debug)]
#[serde(deny_unknown_fields)]
pub struct Eyes {
    /// Max eye shift in canvas units (limits on 1024x600: 190 / 140).
    pub gaze_max_x: f32,
    pub gaze_max_y: f32,
    /// PT1 time constant (s), smaller = faster.
    pub time_constant_s: f32,
    /// Back to idle after this long without a face (s).
    pub timeout_s: f32,
}

/// Blinking (face.rs).
#[derive(Deserialize, Debug)]
#[serde(deny_unknown_fields)]
pub struct Blink {
    pub duration_s: f32,
    /// Pause between blinks: min + random part (s).
    pub interval_min_s: f32,
    pub interval_random_s: f32,
}

/// Idle drift without a face (face.rs).
#[derive(Deserialize, Debug)]
#[serde(deny_unknown_fields)]
pub struct Idle {
    /// Drift distance in canvas units.
    pub amplitude_x: f32,
    pub amplitude_y: f32,
    /// Drift speed (rad/s of the sine wave).
    pub speed_x: f32,
    pub speed_y: f32,
}

static CONFIG: OnceLock<Config> = OnceLock::new();

/// The config, loaded on first use.
pub fn get() -> &'static Config {
    CONFIG.get_or_init(load)
}

fn load() -> Config {
    let path = std::env::var("FACE_CONFIG").unwrap_or_else(|_| DEFAULT_PATH.to_string());

    let file = std::fs::read_to_string(&path)
        .map_err(|err| err.to_string())
        .and_then(|text| serde_yaml::from_str::<Config>(&text).map_err(|err| err.to_string()));

    match file {
        Ok(config) => {
            eprintln!("config: loaded {path}");
            config
        }
        Err(err) => {
            eprintln!("config: {path}: {err}");
            std::process::exit(1);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// The shipped config.yaml (only read by the tests).
    const BUILT_IN: &str = include_str!("../../config/config.yaml");

    #[test]
    fn shipped_config_is_valid() {
        serde_yaml::from_str::<Config>(BUILT_IN).unwrap();
    }

    #[test]
    fn missing_or_misspelled_values_are_errors() {
        let missing: String = BUILT_IN
            .lines()
            .filter(|line| !line.trim_start().starts_with("timeout_s:"))
            .map(|line| format!("{line}\n"))
            .collect();
        assert!(serde_yaml::from_str::<Config>(&missing).is_err());

        let typo = BUILT_IN.replace("timeout_s:", "timeout:");
        assert!(serde_yaml::from_str::<Config>(&typo).is_err());
    }
}
