# Twist unautorepeater

Passes through values from `twist_zero_unautorepeater/in` to `twist_zero_unautorepeater/out`, unless they are a repeating zero.

## Use case
Say you have automatic navigation running and want a manual override.  
However you joystick keeps sending zero values if there is no input.

By using this node with `twist-mux` you can easily make your controller override navigation!

## Tips
- remap the topics to something sensible: `ros2 run twist_zero_unautorepeater twist_zero_unautorepeater_node --ros-args -r twist_zero_unautorepeater/out:=/georg/cmd_vel`

---

Happy driving!
