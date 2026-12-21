# Georg system setup

Choose the script for your machine and run it from `system-files/`. The scripts use relative paths such as `etc/udev/` to install files under `/etc/udev/`.

| Machine | Script | Changes |
|---|---|---|
| Development PC | [setup-PC.sh](setup-PC.sh) | Joystick rules, shell completion and Docker group |
| Robot Jetson | [setup-robot.sh](setup-robot.sh) | Hardware rules, networking, DNS, access point and Docker |

## Development PC

With Git and Docker installed, clone into your preferred workspace (for example `~/Code`).

```bash
git clone https://github.com/autonohm/georg_at_home.git
cd georg_at_home/system-files
bash setup-PC.sh
```

Open a new shell if group membership or completion has not updated. Continue with [simulation setup](../README.md#usage).

## Robot Jetson

**Robot only.** Review [the network configuration](etc/) before running the script. It changes active network services and can interrupt remote access.

```bash
sudo apt update && sudo apt install ca-certificates curl git
mkdir -p ~/app && cd ~/app
git clone https://github.com/autonohm/georg_at_home.git
cd georg_at_home/system-files
bash setup-robot.sh
```

[Robot network and IP addresses](../README.md#ip-addresses)
