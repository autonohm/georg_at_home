# Can a palm reach a target, and if not, why (inverse kinematics of the pib-sdk, motor limits).
uint8 REACHABLE=0
uint8 TOO_FAR=1        # beyond what the arm can reach from its shoulder
uint8 JOINT_LIMIT=2    # only with a joint outside its motor limits
uint8 BEHIND_BODY=3    # target behind the body
uint8 NO_SOLUTION=4    # the solver found no joint angles for this pose
uint8 NO_TRANSFORM=5   # the target frame is unknown to TF
uint8 code
string message
string[] motor_names     # pib-backend motor names of the arm
float64[] motor_positions   # motor angles [rad] of the solution, only if REACHABLE
