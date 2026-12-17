use std::time::Duration;

use bevy::{
    prelude::*,
    window::{MonitorSelection, PrimaryWindow, WindowMode},
    winit::{UpdateMode, WinitSettings},
};

use crate::app_state::AppState;
use crate::confirm_ui::ConfirmUiPlugin;
use crate::face::{DISPLAY_H, DISPLAY_W, FacePlugin, SharedAppState};
use crate::help_ui::HelpUiPlugin;
use crate::screen::{AppScreen, ScreenPlugin};

/// Time between frames: 30 fps is smooth enough for the eyes.
const FRAME_TIME: Duration = Duration::from_millis(33);

pub fn run(state: AppState) {
    App::new()
        .add_plugins(
            DefaultPlugins
                .set(WindowPlugin {
                    primary_window: Some(Window {
                        title: "pib face".into(),
                        // Fill the whole screen without a title bar or border.
                        mode: WindowMode::BorderlessFullscreen(MonitorSelection::Primary),
                        // Size in windowed mode (F11): same as Georg's display, for testing on a laptop.
                        resolution: (DISPLAY_W, DISPLAY_H).into(),
                        ..default()
                    }),
                    ..default()
                })
                // The face plays no sound. Bevy's audio plugin would still open the ALSA
                // device, which pib-backend's audio uses: rodio then logged "alsa::poll()
                // returned POLLERR" thousands of times per second (422 GB of logs).
                .disable::<bevy::audio::AudioPlugin>()
                // One worker per CPU core is far more than the face needs
                // (3 = the minimum: one each for the compute, async and IO pools).
                .set(TaskPoolPlugin {
                    task_pool_options: TaskPoolOptions::with_num_threads(3),
                }),
        )
        .insert_resource(SharedAppState(state))
        // Redraw at most ~30 times per second (touch/keys still wake it up at once).
        // UpdateMode::Continuous drew frames back to back with no limit, which with
        // the software renderer (llvmpipe, no GPU driver in the container) kept
        // every CPU core near 100 %.
        .insert_resource(WinitSettings {
            focused_mode: UpdateMode::reactive_low_power(FRAME_TIME),
            unfocused_mode: UpdateMode::reactive_low_power(FRAME_TIME),
        })
        .add_plugins((ScreenPlugin, FacePlugin, HelpUiPlugin, ConfirmUiPlugin))
        .add_systems(Update, toggle_fullscreen)
        // Only on the face: on the keyboard screen Esc means Cancel.
        .add_systems(Update, exit_on_escape.run_if(in_state(AppScreen::Face)))
        .run();
}

/// F11 switches between fullscreen and a normal window (handy during development).
fn toggle_fullscreen(
    keys: Res<ButtonInput<KeyCode>>,
    mut window: Single<&mut Window, With<PrimaryWindow>>,
) {
    if keys.just_pressed(KeyCode::F11) {
        window.mode = match window.mode {
            WindowMode::Windowed => WindowMode::BorderlessFullscreen(MonitorSelection::Primary),
            _ => WindowMode::Windowed,
        };
    }
}

/// Esc closes the app.
fn exit_on_escape(keys: Res<ButtonInput<KeyCode>>, mut exit: MessageWriter<AppExit>) {
    if keys.just_pressed(KeyCode::Escape) {
        exit.write(AppExit::Success);
    }
}
