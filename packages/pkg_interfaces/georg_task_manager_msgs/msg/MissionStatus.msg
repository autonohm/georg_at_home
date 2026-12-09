# State of the task manager, published on every change.
uint8 IDLE=0
uint8 RUNNING=1
uint8 SUCCEEDED=2
uint8 FAILED=3
uint8 ABORTED=4
uint8 state
string mission_id
string current_task
uint16 step          # 1-based index of the current task in the mission
uint16 total_steps
string message
builtin_interfaces/Time stamp
