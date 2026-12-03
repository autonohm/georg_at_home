use std::sync::Mutex;
use std::time::Instant;

use bevy::{camera::ScalingMode, prelude::*};

use crate::app_state::AppState;
use crate::config;
use crate::emotion::Emotion;
use crate::screen::{AppScreen, despawn_all};

// Canvas matching Georg's 7" display (1024x600, aspect 1.707): 1280x750 units,
// so 1 unit = 0.8 px on that display. Visible area: x = ±640, y = ±375.
// Eye geometry taken from animations/pib-eyes-animated.gif (1000x750 canvas, same height).
pub const DISPLAY_W: u32 = 1024;
pub const DISPLAY_H: u32 = 600;
const VIEW_H: f32 = 750.0;
const VIEW_W: f32 = VIEW_H * DISPLAY_W as f32 / DISPLAY_H as f32; // 1280
const EYE_OFFSET_X: f32 = 289.0; // eye centres at 211 / 789 of 1000 in the gif
const OUTER_HALF_W: f32 = 161.0;
const OUTER_HALF_H: f32 = 235.0;
const INNER_HALF_W: f32 = 106.0;
const INNER_HALF_H: f32 = 180.0;
const GAP_H: f32 = 45.0;
pub const EYE_COLOR: Color = Color::srgb(0.118, 0.608, 0.859); // #1E9BDB

/// Smoothing speed (1/s) for pose transitions.
const POSE_SPEED: f32 = 8.0;

#[derive(Resource, Clone)]
pub struct SharedAppState(pub AppState);

/// Shape parameters of both eyes.
#[derive(Clone, Copy)]
struct Pose {
    /// Vertical scale of the eye (1 = fully open, small = closed).
    open: f32,
    /// Horizontal scale of the eye.
    width: f32,
    /// Scale of the gap between upper and lower half.
    gap: f32,
}

impl Pose {
    fn lerp(self, target: Pose, t: f32) -> Pose {
        Pose {
            open: self.open + (target.open - self.open) * t,
            width: self.width + (target.width - self.width) * t,
            gap: self.gap + (target.gap - self.gap) * t,
        }
    }
}

fn pose_for(emotion: Emotion) -> Pose {
    match emotion {
        Emotion::Idle => Pose { open: 1.0, width: 1.0, gap: 1.0 },
        Emotion::Happy => Pose { open: 0.85, width: 1.05, gap: 1.4 },
        Emotion::Sleepy => Pose { open: 0.35, width: 1.0, gap: 0.6 },
        Emotion::Surprised => Pose { open: 1.15, width: 1.15, gap: 0.4 },
    }
}

#[derive(Resource)]
struct EyeAnimation {
    pose: Pose,
    emotion: Emotion,
    /// Seconds until the next blink starts.
    next_blink: f32,
    /// Seconds since the current blink started (None = not blinking).
    blink_t: Option<f32>,
    /// Current (smoothed) eye shift in canvas pixels.
    gaze: Vec2,
}

impl Default for EyeAnimation {
    fn default() -> Self {
        Self {
            gaze: Vec2::ZERO,
            pose: pose_for(Emotion::Idle),
            emotion: Emotion::Idle,
            next_blink: config::get().blink.interval_min_s,
            blink_t: None,
        }
    }
}

// Gaze, blink and idle values come from config/config.yaml (see config.rs).
// Eye shift limits on the 1024x600 display: x: 640 - 289 - 161 = 190, y: 375 - 235 = 140.

/// Latest person position (normalized -1..1) and when it arrived.
/// Set from outside the UI (ROS 2 thread in `ros2.rs`, or the mouse on non-Linux).
static GAZE_TARGET: Mutex<Option<(Vec2, Instant)>> = Mutex::new(None);

/// Report the position of the person to follow.
/// `x`: -1 = left edge of the camera image, +1 = right edge.
/// `y`: -1 = bottom edge, +1 = top edge. Values are clamped to that range.
pub fn set_gaze(x: f32, y: f32) {
    let pos = Vec2::new(x, y).clamp(Vec2::splat(-1.0), Vec2::splat(1.0));
    *GAZE_TARGET.lock().unwrap() = Some((pos, Instant::now()));
}

/// Current target, or None if there is none or it is outdated.
fn fresh_gaze() -> Option<Vec2> {
    match *GAZE_TARGET.lock().unwrap() {
        Some((pos, at)) if at.elapsed().as_secs_f32() < config::get().eyes.timeout_s => Some(pos),
        _ => None,
    }
}

/// Without ROS 2 (e.g. Windows) the mouse cursor stands in for the person.
#[cfg(not(target_os = "linux"))]
fn mouse_gaze(windows: Query<&Window, With<bevy::window::PrimaryWindow>>) {
    if let Ok(window) = windows.single()
        && let Some(cursor) = window.cursor_position()
    {
        let size = Vec2::new(window.width(), window.height());
        let n = cursor / size * 2.0 - Vec2::ONE;
        set_gaze(n.x, -n.y);
    }
}

#[derive(Component)]
struct Eye;

#[derive(Component)]
struct GapBar;

pub struct FacePlugin;

impl Plugin for FacePlugin {
    fn build(&self, app: &mut App) {
        #[cfg(not(target_os = "linux"))]
        app.add_systems(Update, mouse_gaze.run_if(in_state(AppScreen::Face)));

        app.insert_resource(ClearColor(Color::BLACK))
            .init_resource::<EyeAnimation>()
            .add_systems(Startup, setup_camera)
            .add_systems(OnEnter(AppScreen::Face), spawn_eyes)
            .add_systems(OnExit(AppScreen::Face), despawn_all::<Eye>)
            .add_systems(
                Update,
                (debug_keys, sync_emotion, animate_eyes)
                    .chain()
                    .run_if(in_state(AppScreen::Face)),
            );
    }
}

fn setup_camera(mut commands: Commands) {
    // Fixed virtual canvas that scales with the window.
    commands.spawn((
        Camera2d,
        Projection::from(OrthographicProjection {
            scaling_mode: ScalingMode::AutoMin {
                min_width: VIEW_W,
                min_height: VIEW_H,
            },
            ..OrthographicProjection::default_2d()
        }),
    ));
}

fn spawn_eyes(
    mut commands: Commands,
    mut meshes: ResMut<Assets<Mesh>>,
    mut materials: ResMut<Assets<ColorMaterial>>,
) {

    let blue = materials.add(EYE_COLOR);
    let black = materials.add(Color::BLACK);
    let outer = meshes.add(Ellipse::new(OUTER_HALF_W, OUTER_HALF_H));
    let inner = meshes.add(Ellipse::new(INNER_HALF_W, INNER_HALF_H));
    let bar = meshes.add(Rectangle::new(OUTER_HALF_W * 2.0 + 10.0, GAP_H));

    for side in [-1.0_f32, 1.0] {
        commands
            .spawn((
                Eye,
                Transform::from_xyz(side * EYE_OFFSET_X, 0.0, 0.0),
                Visibility::default(),
            ))
            .with_children(|eye| {
                eye.spawn((
                    Mesh2d(outer.clone()),
                    MeshMaterial2d(blue.clone()),
                    Transform::from_xyz(0.0, 0.0, 0.0),
                ));
                eye.spawn((
                    Mesh2d(inner.clone()),
                    MeshMaterial2d(black.clone()),
                    Transform::from_xyz(0.0, 0.0, 1.0),
                ));
                eye.spawn((
                    GapBar,
                    Mesh2d(bar.clone()),
                    MeshMaterial2d(black.clone()),
                    Transform::from_xyz(0.0, 0.0, 2.0),
                ));
            });
    }
}

/// Windows/dev helper: keys 1-4 select an emotion without ROS 2.
fn debug_keys(keys: Res<ButtonInput<KeyCode>>, state: Res<SharedAppState>) {
    let map = [
        (KeyCode::Digit1, Emotion::ALL[0]),
        (KeyCode::Digit2, Emotion::ALL[1]),
        (KeyCode::Digit3, Emotion::ALL[2]),
        (KeyCode::Digit4, Emotion::ALL[3]),
    ];
    for (key, emotion) in map {
        if keys.just_pressed(key) {
            state.0.set_emotion(emotion);
        }
    }
}

/// Happy is a short reaction (e.g. after the help answer), then back to idle.
const HAPPY_SECS: f32 = 4.0;

fn sync_emotion(
    time: Res<Time>,
    state: Res<SharedAppState>,
    mut anim: ResMut<EyeAnimation>,
    mut happy_for: Local<f32>,
) {
    let wanted = state.0.emotion();
    if wanted != anim.emotion {
        anim.emotion = wanted;
        *happy_for = 0.0;
    }
    if wanted == Emotion::Happy {
        *happy_for += time.delta_secs();
        if *happy_for > HAPPY_SECS {
            state.0.set_emotion(Emotion::Idle);
        }
    }
}

fn animate_eyes(
    time: Res<Time>,
    mut anim: ResMut<EyeAnimation>,
    mut eyes: Query<(&mut Transform, &Children), (With<Eye>, Without<GapBar>)>,
    mut bars: Query<&mut Transform, (With<GapBar>, Without<Eye>)>,
) {
    let dt = time.delta_secs();
    let t = time.elapsed_secs();
    let cfg = config::get();

    // Smooth transition toward the target pose.
    let target = pose_for(anim.emotion);
    let k = 1.0 - (-POSE_SPEED * dt).exp();
    anim.pose = anim.pose.lerp(target, k);

    // Blink scheduling: short, irregular blinks.
    match anim.blink_t {
        Some(bt) => {
            let bt = bt + dt;
            anim.blink_t = if bt >= cfg.blink.duration_s { None } else { Some(bt) };
        }
        None => {
            anim.next_blink -= dt;
            if anim.next_blink <= 0.0 {
                anim.blink_t = Some(0.0);
                // Pseudo-random pause from the clock, no rand dependency.
                let random = ((t * 12.9898).sin() * 43758.5453).fract().abs();
                anim.next_blink = cfg.blink.interval_min_s + random * cfg.blink.interval_random_s;
            }
        }
    }

    // Triangle wave: 1 -> 0 -> 1 over the blink.
    let blink = match anim.blink_t {
        Some(bt) => (2.0 * bt / cfg.blink.duration_s - 1.0).abs(),
        None => 1.0,
    };

    let pose = anim.pose;
    let open = (pose.open * (0.1 + 0.9 * blink)).max(0.05);

    // Follow the person if a fresh position is known, otherwise drift slightly.
    let wanted = match fresh_gaze() {
        Some(pos) => pos * Vec2::new(cfg.eyes.gaze_max_x, cfg.eyes.gaze_max_y),
        None => Vec2::new(
            (t * cfg.idle.speed_x).sin() * cfg.idle.amplitude_x,
            (t * cfg.idle.speed_y).cos() * cfg.idle.amplitude_y,
        ),
    };
    // PT1 filter, independent of the frame rate.
    let kg = 1.0 - (-dt / cfg.eyes.time_constant_s).exp();
    anim.gaze = anim.gaze.lerp(wanted, kg);
    let gaze = anim.gaze;

    // Gap disappears as the eye closes.
    let gap = pose.gap * ((open - 0.1) / 0.9).clamp(0.0, 1.0);

    for (mut tf, children) in &mut eyes {
        tf.scale = Vec3::new(pose.width, open, 1.0);
        tf.translation.y = gaze.y;
        // Preserve the horizontal side offset, add gaze on top.
        let side = tf.translation.x.signum();
        tf.translation.x = side * EYE_OFFSET_X + gaze.x;

        for child in children.iter() {
            if let Ok(mut bar) = bars.get_mut(child) {
                bar.scale.y = gap;
            }
        }
    }
}
