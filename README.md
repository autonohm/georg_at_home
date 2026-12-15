# Georg Dahoam

Software for the AutonOhm 'Georg' robot.

## Plan
A setup script is coming that will build all containers in parallel, and another one to configure system-level software on the main computer (Jetson Thor).

## docker_base_image
This folder builds a container that is used as the basis for all packages. It contains standard packages and message definitions.

## packages

This folder contains the build instructions for the individual subsystems. The implementation of these subsystems can be provided directly or be a reference to an external Github repo.


Each subsystem defines its own container so that dependencies are kept separate. It also includes a `launch-content` folder which is linked into the container at runtime, and contains everything that potentially needs quick changes (without rebuilding the container), e.g., parameters and Launch files.
The packages of a container are compiled and their dependencies installed during the build process. The plan is that the container only needs to be updated during software revisions so that a "production" version of the software can run on the robot.

## IP Addresses
Es gibt einen DHCP server.  
Jedoch benötigen viele Teilnehmer statische Addressen.  

- Alle Addressen sind im Subnet `192.168.2.0/24` unterbracht.  
- Subsysteme können durch pingen überprüft werden.
- Alle IPs haben DNS resolving: Namen können verwendet werden.  
  (entweder nur mit Namen `ping jetson` oder mit voller Domain `ping jetson.georg.net`)

There is a DHCP server. However, many participants require static addresses.

- All addresses are assigned in the subnet `192.168.2.0/24`.
- Subsystems can be checked by pinging them.
- All IPs have DNS resolving: names can be used. (either just with name `ping jetson` or with full domain `ping jetson.georg.net`).

### Overview
| IP Range              | Use                         		       | Type   |
|-----------------------|------------------------------------------|--------|
| 192.168.2.1 - ".20    | physical hardware                        | Static |
| 192.168.2.21 - ".50   | Container on Pib      	               | Static |
| 192.168.2.51 - ".80   | Container on the Jetson                  | Static |
| 192.168.2.100 - ".255 | External physical Hardware (Laptops) 	   | DHCP   |


### Detail
<details>

<summary>Vollständige Liste der IP addressen</summary>

| IP   | DNS                | Verwendung|
|------|--------------------|----------------------------------------------------------------|
| ".2  | jetson             | Jetson thor                                                    |
| ".20 | edu-motor-board    | EduArt Ethernet→CAN Motorcontroller adapter                    |
| ".21 | pib-rosbridge      | rosbridge (ROS→HTTP) container for Pib                          |
| ".22 | pib-flask          | Flask API container for Pib                                     |
| ".23 | pib-blockly        | Blockly server (block based programming) container for Pib |
| ".24 | pib-camera         | Luxonis camera node container at Pib                           |
| ".25 | pib-motors         | servo motor control node container at Pib                     |
| ".26 | pib-webots         | Webots Simulator container for Pib                              |
| ".27 | pib-voiceassistant | Voice assistant container for Pib                               |
| ".28 | pib-ros-programs   | Cerebra Program container for Pib                             |
| ".29 | pib-display        | Display container am Pib                                       |
| ".30 | pib-audio-io       | Audio I/O container for Pib                                     |
| ".40 | pib-cerebra        | Cerebra Webserver container for Pib                             |

</details>
