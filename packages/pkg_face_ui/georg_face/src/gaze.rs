//! Converts the face position from the camera (mm) into a gaze direction for the eyes.
//!
//! Input (`/face_center`, `std_msgs/Float32MultiArray`): `[x, y, z]` in mm in the camera frame.
//! - `x`: sideways from the camera's view
//! - `y`: up (+) / down (-)
//! - `z`: distance from the camera (forward)
//!
//! Output: normalized gaze for `face::set_gaze`, `-1..1` per axis
//! (`-1` = left/bottom edge of the eye, `+1` = right/top edge).
//!
//! The camera sits in the head, so the position is always relative to where the head
//! currently points. When the head turns towards the person, `x`/`y` shrink towards 0
//! and the eyes drift back to the centre on their own: eyes lead, head follows.
//!
//! Tunable values are in `config/config.yaml` (section `camera`).

use crate::config::{self, Camera};

/// `true`: use the measured distance `z` (variant A).
/// `false`: ignore `z` and assume a fixed distance (variant B).
pub const USE_DISTANCE: bool = true;

/// Converts a `/face_center` message into a gaze direction, using the variant selected by
/// [`USE_DISTANCE`]. Returns `None` for too few values or "no face" (`[0, 0, 0]`).
pub fn from_face_center(data: &[f32]) -> Option<(f32, f32)> {
    if is_no_face(data) {
        return None; // keep the last target, no jump to the centre
    }
    let cam = &config::get().camera;
    if USE_DISTANCE {
        with_distance(data, cam)
    } else {
        without_distance(data, cam)
    }
}

/// The publisher sends `[0, 0, 0]` when the face is lost for a moment.
fn is_no_face(data: &[f32]) -> bool {
    data.iter().all(|v| *v == 0.0)
}

/// Variant A: real angle to the face from the measured distance `z`.
///
/// Exact at any distance: a face 200 mm to the side at 0.5 m (~22°) gets a stronger
/// eye movement than one 200 mm to the side at 3 m (~4°).
/// The camera offset also gets its correct angle (bigger effect up close).
/// Falls back to `assumed_distance_mm` if `z` is missing or not positive.
pub fn with_distance(data: &[f32], cam: &Camera) -> Option<(f32, f32)> {
    let [x, y, ..] = *data else { return None };
    let z = data
        .get(2)
        .copied()
        .filter(|z| *z > 0.0)
        .unwrap_or(cam.assumed_distance_mm);
    Some(to_gaze(x, y, z, cam))
}

/// Variant B: ignores `z` and always assumes `assumed_distance_mm`.
///
/// Only correct when the person stands at about that distance. Closer people get too small
/// an eye movement, people further away too large a one (the eyes then look past them).
pub fn without_distance(data: &[f32], cam: &Camera) -> Option<(f32, f32)> {
    let [x, y, ..] = *data else { return None };
    Some(to_gaze(x, y, cam.assumed_distance_mm, cam))
}

/// Position in the camera frame (mm) -> angle seen from the eyes -> normalized gaze.
fn to_gaze(x: f32, y: f32, z: f32, cam: &Camera) -> (f32, f32) {
    // shift from the camera to the eyes: the camera sits below the eyes, so the
    // face appears lower by the offset when seen from the eyes
    let x = x + cam.offset_x_mm;
    let y = y + cam.offset_y_mm;

    let yaw = x.atan2(z);
    let pitch = y.atan2(z);

    // The camera looks forward, the display faces the person: the robot's right is
    // the viewer's left, hence invert_x.
    let sign = |invert: bool| if invert { -1.0 } else { 1.0 };
    let max = cam.max_gaze_angle_deg.to_radians();

    (
        sign(cam.invert_x) * yaw / max,
        sign(cam.invert_y) * pitch / max,
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    fn close(a: f32, b: f32) -> bool {
        (a - b).abs() < 1e-3
    }

    /// Fixed values, so the tests don't depend on config.yaml.
    fn cam() -> Camera {
        Camera {
            invert_x: true,
            invert_y: false,
            offset_x_mm: 0.0,
            offset_y_mm: -100.0,
            assumed_distance_mm: 1000.0,
            max_gaze_angle_deg: 30.0,
        }
    }

    #[test]
    fn too_few_values_are_ignored() {
        assert_eq!(with_distance(&[], &cam()), None);
        assert_eq!(with_distance(&[100.0], &cam()), None);
        assert_eq!(without_distance(&[100.0], &cam()), None);
    }

    #[test]
    fn face_in_front_of_eyes_looks_straight() {
        // face exactly at eye height, i.e. the camera offset above the camera
        let (gx, gy) = with_distance(&[0.0, 100.0, 800.0], &cam()).unwrap();
        assert!(close(gx, 0.0) && close(gy, 0.0));
    }

    #[test]
    fn lost_face_is_ignored() {
        assert!(is_no_face(&[0.0, 0.0, 0.0]));
        // a real face straight in front of the camera is still a target
        assert!(!is_no_face(&[0.0, 0.0, 1000.0]));
    }

    #[test]
    fn x_is_flipped_y_is_not() {
        let (gx, gy) = with_distance(&[200.0, 300.0, 1000.0], &cam()).unwrap();
        assert!(gx < 0.0, "x should be flipped");
        assert!(gy > 0.0, "y should not be flipped");
    }

    #[test]
    fn face_at_max_angle_reaches_the_edge() {
        let z = 1000.0;
        let x = z * 30f32.to_radians().tan();
        let (gx, _) = with_distance(&[x, 100.0, z], &cam()).unwrap();
        assert!(close(gx, -1.0));
    }

    #[test]
    fn distance_changes_the_angle() {
        // same sideways offset, closer person -> stronger eye movement
        let (near, _) = with_distance(&[200.0, 100.0, 500.0], &cam()).unwrap();
        let (far, _) = with_distance(&[200.0, 100.0, 3000.0], &cam()).unwrap();
        assert!(near.abs() > far.abs());

        // without distance both give the same value
        let (near_b, _) = without_distance(&[200.0, 100.0, 500.0], &cam()).unwrap();
        let (far_b, _) = without_distance(&[200.0, 100.0, 3000.0], &cam()).unwrap();
        assert!(close(near_b, far_b));
    }

    #[test]
    fn missing_or_invalid_z_falls_back() {
        let a = with_distance(&[200.0, 100.0], &cam()).unwrap();
        let b = with_distance(&[200.0, 100.0, 0.0], &cam()).unwrap();
        let c = without_distance(&[200.0, 100.0, 0.0], &cam()).unwrap();
        assert_eq!(a, c);
        assert_eq!(b, c);
    }
}
