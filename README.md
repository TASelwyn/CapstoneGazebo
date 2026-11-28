# ARISE Lab Simulation

Gazebo simulation of the ARISE drone cage (Carleton) with the lab's two ground robots, a **Clearpath Jackal** (`clearpath`) and a **Waveshare Wave Rover** (`waveshare`), positioned by a **simulated OptiTrack**.

The real-robot control code, `lab_controllers`, lives in its own repo ([apCarleton/diffGamesCapstone2026](https://github.com/apCarleton/diffGamesCapstone2026/tree/main/src/lab_controllers)). Copy its folder into `run/workspace/` and the same code drives the sim robots.

**Versions:** ROS 2 Jazzy + Gazebo Harmonic.

There are two ways to run the sim:
- **Native Linux** (Ubuntu 24.04): fastest, and Gazebo opens as a normal window. [Jump there.](#native-linux-ubuntu-2404)
- **Docker**: Gazebo shows in your web browser. [Jump there.](#docker-windows-mac-linux)

---

## Contents

```
src/
  arise_sim/                 Simulation only (never goes on a robot)
    config/sim.yaml            default sim settings: robots (name, model, topic, spawn, ID), simulated OptiTrack
    launch/sim.launch.py       starts Gazebo, robots, bridge, simulated OptiTrack
    worlds/, models/           the cage world (floor, walls, logos, QR panels, obstacles)
    urdf/                      robot models: clearpath, wave_rover
    reset                      puts sim robots back at their start positions
  external/                  OptiTrack message definitions (copied from TU Delft's driver)
run/                         EVERYTHING A USER NEEDS to run the sim with Docker
  compose.yaml                 starts the sim from the published image
  compose.x11.yaml             optional, Linux or WSL: Gazebo in a normal window instead of the browser
  README.md                    short how-to
  workspace/                   drop extra packages here; ignored by git
    lab_controllers/             copied in by you from its own repo
      config/robots.yaml           real-robot settings: IDs, topics, speeds, follower
      teleop, wander               WASD driving window / random driving
      target_follower              the lab's follower script
  config/sim.yaml              created on first start: the sim's settings (ignored by git)
  logs/                        created on first start: build logs (ignored by git)
scripts/setup_native.sh        Native sim: one-time install + build (Ubuntu 24.04)
lab_env.sh                     Native sim: run "source lab_env.sh" in each new terminal
compose.yaml, Dockerfile       Developers: build the image from this repo
```

**To run the sim with Docker, you only need the `run/` folder.** Copy or zip it and send it on. The sim's code is built into the image, so there's no need for the rest of this repo.

Or download just the `run/` folder by pasting these lines into a terminal. They create `run/` (with `run/workspace/`) in the current folder and start the sim:

```bash
# Linux, Mac, WSL
mkdir -p run/workspace && cd run
B=https://raw.githubusercontent.com/TASelwyn/CapstoneGazebo/master/run
curl -fsSL --remote-name-all $B/compose.yaml $B/compose.x11.yaml $B/README.md
curl -fsSL $B/workspace/README.md -o workspace/README.md
docker compose up
```

```powershell
# Windows PowerShell
mkdir run\workspace -Force | Out-Null; cd run
$B = "https://raw.githubusercontent.com/TASelwyn/CapstoneGazebo/master/run"
foreach ($f in "compose.yaml", "compose.x11.yaml", "README.md", "workspace/README.md") { iwr -UseBasicParsing "$B/$f" -OutFile $f }
docker compose up
```

To update later, run the same lines again from the folder that contains `run/` (stop before `docker compose up` if it's already running). Only the compose files and READMEs are replaced, so `config/` and anything in `workspace/` stay.

---

## Getting lab_controllers

The sim runs without it, but you need it to drive the robots with `teleop` / `wander` / `target_follower`.

1. **Copy the `lab_controllers` folder into `run/workspace/`.** Take it from your clone of [diffGamesCapstone2026](https://github.com/apCarleton/diffGamesCapstone2026/tree/main/src/lab_controllers) (`src/lab_controllers`), or from that repo's "Download ZIP". The result should be `run/workspace/lab_controllers/package.xml`.
2. **Start the sim:** `docker compose up` inside `run/`. If it's already running, stop it and start it again. It builds everything in `run/workspace/` on every start.
3. **Run it with `docker compose exec`** in a second terminal, e.g. `docker compose exec sim teleop`. See [Commands](#commands).

Docker mounts `run/workspace/` into the container at `/ws/src` and builds it on top of the sim, which is already built into the image. The container always uses your copy. To update, copy the newer folder over it and restart. Copy only `lab_controllers`, not the whole `diffGamesCapstone2026` repo: its `mobile_robot_measurement` folder has a second copy of `mocap_optitrack_interfaces`, which breaks the build.

Everything in `run/workspace/` except its README is ignored by this repo's git. Make and commit changes to `lab_controllers` in its own repo.

Native sim: the same `run/workspace/` folder works. Run `colcon build --symlink-install` after copying.

---

## Commands

| What | Sim (Docker) | Sim (native) | Real robots |
|---|---|---|---|
| Start | `docker compose up` | `ros2 launch arise_sim sim.launch.py` | (turn the robots on) |
| Drive (WASD)* | `docker compose exec sim teleop` | `ros2 run lab_controllers teleop` | `ros2 run lab_controllers teleop` |
| Drive randomly* | `docker compose exec sim wander` | `ros2 run lab_controllers wander` | `ros2 run lab_controllers wander` |
| Follow | see [Following](#following) | see [Following](#following) | see [Following](#following) |
| Back to start | `docker compose exec sim reset` | `ros2 run arise_sim reset` | (by hand!) |
| Any other ROS command | `docker compose exec sim ros-env <command>` | `<command>` | `<command>` |

\* Needs `lab_controllers` (see [Getting lab_controllers](#getting-lab_controllers)). The sim has no driving window of its own: in Docker, `teleop` and `wander` are shortcuts for `ros-env ros2 run lab_controllers teleop` / `wander`, and fail with `package 'lab_controllers' not found` until it's in `run/workspace/`. `reset` is part of the sim and always works.

Each command goes in its **own terminal**. Run the Docker commands inside `run/`, or in the repo root if you're building the image yourself. The sim starts with nothing moving. In Docker, `lab_controllers` runs inside the sim's container, so every command goes through `docker compose exec sim ...` while `docker compose up` is running. Native sim users run `source lab_env.sh` first in every terminal; for real robots see [Using the real robots](#using-the-real-robots).

### Driving (teleop)

`teleop` is part of `lab_controllers` (`lab_controllers/teleop.py`), so copy that in first. It opens a small window. Click it, then **hold** keys:

| Keys | Robot does |
|---|---|
| **W** / **S** | forward / back |
| **A** / **D** | turn left / right |
| **Space** | stop |

- By default it drives the robot that **isn't** the follower. Add a name to choose: `teleop clearpath`.
- Speeds come from the `teleop` section of `robots.yaml`. Override them for one session with `--ros-args -p linear_speed:=0.1`.
- Closing the window or pressing Ctrl+C stops the robot.
- When no key is held, the window sends nothing, so it never fights the follower.

Neither robot can slide sideways (both are skid-steer), so A and D turn instead of strafing.

In Docker, the window appears inside the browser view, next to Gazebo. With `compose.x11.yaml` (Linux, or WSL on Windows) it opens as a normal window on your desktop instead.

### Following

`lab_controllers` lists a `follow` command, but `follow.py` isn't in its repo yet, so `ros2 run lab_controllers follow` fails. Until it's added, start `target_follower` directly and pass in the values from `robots.yaml`. For example, `waveshare` (ID 2) following `clearpath` (ID 3):

```bash
docker compose exec sim ros-env ros2 run lab_controllers target_follower --ros-args -p robot_id:=2 -p target_id:=3 -p cmd_vel_topic:=/waveshare/cmd_vel -p angular_sign:=1.0
```

Native sim or real robots: the same command without `docker compose exec sim ros-env`.

**Ctrl+C does not stop the robot when you run `target_follower` directly** (see [About target_follower.py](#about-target_followerpy)). Publish a zero command afterwards, or run `reset` in the sim.

### Resetting (sim only)

`reset` puts both sim robots back at their start positions (from `sim.yaml`) without restarting; `reset clearpath` does just one. If the follower is running, it starts following again right away.

### Driving without lab_controllers

Any ROS 2 tool can drive the sim robots on the topics set in `sim.yaml`, for example:

```bash
ros2 topic pub -r 10 /clearpath/cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.2}, angular: {z: 0.5}}"
```

### Sim launch options

| Option | Default | What it does |
|---|---|---|
| `gui:=false` | `true` | Run Gazebo without its window (lighter; topics still work) |
| `obstacles:=true` | `false` | Add the original drone-world boxes and landmarks |
| `sim_config:=/path/file.yaml` | Docker: `run/config/sim.yaml`; native: `src/arise_sim/config/sim.yaml` | Use a different sim settings file |

---

## Settings

There are two files, one in each repo.
- **`robots.yaml`** (in `run/workspace/lab_controllers/`): edits take effect the next time you start a command, with no rebuild.
- **`sim.yaml`**: edits take effect the next time you start the sim, with no rebuild.

**`sim.yaml`** is everything the sim uses. The sim never reads `robots.yaml`.
- **Docker:** use `run/config/sim.yaml`. The first start copies the default there. To go back to the defaults, delete it and restart.
- **Native:** use `src/arise_sim/config/sim.yaml`.

Both `reset` and the launch read the file named by `ARISE_SIM_CONFIG`; compose sets it to `run/config/sim.yaml`.
- **Robots:** each entry's key is the robot's name in Gazebo. It also sets the model (`clearpath` or `wave_rover`), `cmd_vel_topic`, `Twist` vs `TwistStamped`, start position, and the rigid-body ID the simulated OptiTrack reports.
- **Simulated OptiTrack:** topic, rate, noise and coordinate frame.

**`robots.yaml`** (in `lab_controllers`) is what `teleop`, `wander` and `target_follower` use, both in the sim and on the real robots. To use a different copy of the file, run `export LAB_ROBOTS_CONFIG=/path/to/robots.yaml`.

For the controllers to work in the sim, the two files must agree on these settings:
- robot names
- each robot's `cmd_vel_topic`, `cmd_vel_stamped` and `rigid_body_id`
- the mocap topic
- `angular_sign` vs `mirror_y`; see [the angular_sign section](#2-angular_sign-coordinate-frame)

When `lab_controllers` is installed, the sim compares the two files at start-up. It prints a **WARNING** listing anything that doesn't match, or a line saying they match.

Current values (the same in both files):

| | clearpath | waveshare |
|---|---|---|
| Model | `clearpath` | `wave_rover` |
| Rigid-body ID | 3 | 2 |
| Command topic | `/clearpath/cmd_vel` | `/waveshare/cmd_vel` |
| Message type | `Twist` | `Twist` |

`robots.yaml` sets the `clearpath` teleop turn speed to `-0.5`. That's negative, presumably because the real robot turns backwards, so in the sim A and D turn the `clearpath` robot the opposite way.

---

## Using the real robots

The real-robot commands are the same as the sim's, reading the same `robots.yaml`.

1. **Check the topics** in `robots.yaml` match the real robots (`ros2 topic list` on each robot).
2. **Use a terminal that has NOT run `source lab_env.sh`.** That file deliberately blocks network traffic, which would stop you reaching the robots. Instead run:
   ```bash
   source /opt/ros/jazzy/setup.bash
   source install/setup.bash
   export ROS_DOMAIN_ID=<the robots' domain ID>
   ros2 topic list          # check you can see the robots' topics
   ```
3. **Teleop:** run it from a laptop on the lab network, not over SSH. The window needs a screen, and an SSH terminal can't report held key combinations. The laptop publishes straight to the robot over ROS 2.
4. **Follow:** run `target_follower` on the robot (e.g. over SSH on the Wave Rover's Pi, as the lab did) or from the laptop. Both work, since it only needs the OptiTrack topic and the robot's `cmd_vel`.

**Start slow** (`--ros-args -p linear_speed:=0.1` for teleop, `-p v_max:=0.1` for the follower) and keep the e-stop within reach.

**Wi-Fi drops:** if the connection drops mid-command, a robot only stops if its own driver has a command timeout. Check that both robots stop by themselves when commands stop arriving, before relying on this.

---

## Native Linux (Ubuntu 24.04)

This is the recommended way to run the sim on a Linux laptop. Gazebo opens as a normal window, with no browser or VNC involved, and it uses your graphics card directly. Integrated graphics are fine for this world.

**One-time setup** (installs ROS 2 Jazzy if needed, plus Gazebo Harmonic, then builds, including anything in `run/workspace/`; takes a while the first time):

```bash
cd Capstone_SIM
./scripts/setup_native.sh
```

**Every new sim terminal:**

```bash
cd Capstone_SIM
source lab_env.sh
```

Only **new** files need a rebuild: `colcon build --symlink-install`. Rebuild after copying `lab_controllers` into `run/workspace/` too.

**On Windows**, you can get the same native experience through WSL2. Install "Ubuntu 24.04" from the Microsoft Store, then follow these steps inside it. Windows 11, and Windows 10 with WSL from the Microsoft Store, show Linux windows directly.

---

## Docker (Windows, Mac, Linux)

You need **Docker Desktop** (Windows/Mac) or **Docker Engine** (Linux).

```bash
cd Capstone_SIM/run        # or wherever run/ is (see "you only need the run/ folder" above to download it)
docker compose up
```

To drive the robots, first copy the `lab_controllers` folder into `run/workspace/` (see [Getting lab_controllers](#getting-lab_controllers)).

The first run downloads the prebuilt image (several GB). After that it starts in under a minute. When the terminal shows `Open http://localhost:6080/...`, open:

**http://localhost:6080/vnc.html?autoconnect=1&resize=remote**

You'll see the cage, the **yellow Clearpath** and the **blue Wave Rover**. The small dark strip on each robot marks its front. To stop, press **Ctrl+C**.

Other handy commands:

```bash
docker compose exec sim ros-env ros2 topic echo /mocap_rigid_bodies --once
docker compose run --rm --service-ports sim ros2 launch arise_sim sim.launch.py obstacles:=true
```

**The sim's code (`src/`) is built into the image**, along with the helper commands (`teleop`, `wander`, `reset`, ...). `teleop` and `wander` are only shortcuts that run `lab_controllers`, which comes from `run/workspace/`. Docker mounts only `run/config/`, `run/workspace/` and `run/logs/`, and edits to `run/config/sim.yaml` or `run/workspace/` are picked up on the next start.

**Developers:** after changing `src/`, `docker/` or the `Dockerfile`, run `docker compose up --build` in the **repo root**. The root `compose.yaml` reuses `run/compose.yaml` and only adds the build, so it uses the same `run/` folders. Changing the default `src/arise_sim/config/sim.yaml` doesn't touch an existing `run/config/sim.yaml`. The published image updates on its own whenever master changes; get it with `docker compose pull`.

**Docker with a normal window instead of the browser (Linux, or Windows via WSL):** Gazebo and the teleop window open on your desktop. It's faster than the browser view.

On Linux:

```bash
xhost +local:docker
docker compose -f compose.yaml -f compose.x11.yaml up      # inside run/
```

On Windows, Docker Desktop plus WSLg draws Linux windows on the Windows desktop. You need Windows 11, or Windows 10 with WSL from the Microsoft Store (`wsl --version` should list a WSLg version). Run everything from a **WSL terminal** (e.g. Ubuntu), not PowerShell:

```bash
cd /mnt/c/Users/<you>/Desktop/Capstone_SIM/run      # wherever run/ is
docker compose -f compose.yaml -f compose.x11.yaml up
docker compose exec sim teleop                       # second WSL terminal
```

No `xhost` is needed on WSL. Run `docker compose exec` from WSL too.

---

## Matching the real lab

The sim is only useful if it behaves like the lab. These are the things to confirm on the real setup.

### 1. Topics and IDs
Check each robot's **Streaming ID** in Motive and its real `cmd_vel` topic. Set them in `robots.yaml`, then copy the same values into `sim.yaml`. The sim's start-up check flags anything you miss.

### 2. `angular_sign` (coordinate frame)
`target_follower.py` and `wander` multiply every turn command by `angular_sign`. The lab originally used `-1.0`, and the most likely reason was that the OptiTrack frame is **mirrored** relative to ROS conventions. `robots.yaml` now uses `1.0`.

The sim's `mirror_y` has to match:

| `robots.yaml` `angular_sign` | `sim.yaml` `mirror_y` |
|---|---|
| `1.0` (current) | `false` (current) |
| `-1.0` | `true` |

In testing, `-1.0` with the mirror follows correctly, and `-1.0` without it spins the wrong way. The sim warns at start-up if the two don't match.

**To confirm, in the lab:**

1. With the OptiTrack driver running, run `ros2 topic echo /mocap_rigid_bodies` and watch one robot.
2. **Rotate the robot counter-clockwise by hand, as seen from above.** Compute yaw from the quaternion the same way the script does: `atan2(2(wz+xy), 1-2(y²+z²))`.
   - If yaw **increases**, the frame is normal: use `angular_sign: 1.0` and `mirror_y: false`.
   - If yaw **decreases**, the frame is mirrored: use `angular_sign: -1.0` and `mirror_y: true`.
3. **Push the robot forward.** Of `x`, `y` and `z`, the one that stays constant is the up axis. If it's `y`, Motive streams Y-up; set `up_axis: y` in `sim.yaml`. (`target_follower.py` assumes Z-up, though, since it uses `x` and `y` as floor position.)

The `origin` / `origin_yaw` settings in `sim.yaml` let you move the OptiTrack origin, if it isn't at the cage centre.

### 3. Wave Rover dimensions
Waveshare doesn't publish the wheelbase or track (the distance between left and right wheels). Both are estimates in `src/arise_sim/urdf/wave_rover.urdf.xacro`. Measure the real robot and update them if its turning in the sim doesn't match.

### 4. Arena
`wander` turns back at the edges of `arena` in `robots.yaml` (currently ±1 m). The sim cage is about x −2..2, y −4.2..4, so in the sim, wander keeps to the middle of the cage.

---

## About `target_follower.py`

`target_follower.py` (in `lab_controllers`) is the lab script with **one addition**: a `cmd_vel_stamped` parameter. When `false` (the default), it behaves exactly like the original. When `true`, it publishes `TwistStamped`, which some robots need on ROS 2 Jazzy.

Notes from testing:

- **On Ctrl+C, the script's own final "stop" command is never sent.** ROS has already shut down when it tries, and you'll see a `publisher's context is invalid` error. The `follow` wrapper used to send the stop for it, but `follow.py` isn't in the repo right now. Until it's back, stop the robot yourself after Ctrl+C.
- `k_theta` is `0.01`, so heading corrections while driving are very weak. Turning mostly happens at the fixed `w_min` speed.

---

## Safety

The simulated OptiTrack publishes on **`/mocap_rigid_bodies`**, and the sim robots use the **real robots' topic names**. If a sim and a real robot ever share a network, they'd mix: real robots could react to fake positions, or sim commands could drive real robots.

- **Docker:** already isolated. ROS traffic stays inside the container.
- **Native sim:** `source lab_env.sh` sets `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST`, which keeps ROS traffic on your computer. **Always use it for the sim**, and never in a terminal meant for real robots.

---

## How it works

```
Gazebo (cage + robots, from sim.yaml)
  ├─ DiffDrive plugin          ← <robot's cmd_vel topic>  (via ros_gz_bridge)
  └─ OdometryPublisher plugin  → /sim/<robot>/ground_truth (true pose)
                                      ↓
                              mocap_sim node (IDs and frame from sim.yaml)
                                      ↓
                          /mocap_rigid_bodies  (RigidBodyArray, like the real driver)
                                      ↓
              lab_controllers (teleop / wander / target_follower, settings from robots.yaml)
                                      ↓
                              <robot's cmd_vel topic>
```

The world was adapted from the drone lab's `arise.world`, with these changes:

- The drone is removed.
- Gravity is restored. The original had it off, which only suits a drone.
- The QR panels are fixed in place, so they no longer fall over.
- The floor and walls use simple collision boxes, which work better for wheels than the thin cage mesh.
- There are no hard-coded paths.

---

## Troubleshooting

- **Docker: browser page is black or won't connect.** Wait until the terminal shows the `Open http://localhost:6080` line, then refresh. Gazebo can take 30+ s to appear the first time.
- **`package 'lab_controllers' not found`.** Copy the `lab_controllers` folder into `run/workspace/` (see [Getting lab_controllers](#getting-lab_controllers)), then restart (Docker) or rebuild (native). Check that the path is `run/workspace/lab_controllers/package.xml`, not one folder deeper.
- **Build fails with a duplicate package name.** You copied more than `lab_controllers` into `run/workspace/`, e.g. the whole `diffGamesCapstone2026` repo. Keep only the `lab_controllers` folder.
- **Start-up WARNING that sim.yaml and robots.yaml disagree.** Make the listed settings match in both files.
- **Teleop window doesn't react.** Click inside it first, since it only reads keys while it has focus.
- **`package 'arise_sim' not found` (native).** You forgot `source lab_env.sh` in that terminal.
- **teleop/wander do nothing in the sim.** Check the start-up WARNING first. Otherwise that terminal probably isn't set up the same as the sim's: use `source lab_env.sh` in both.
- **Follower turns away from the target.** `angular_sign` and `mirror_y` don't match; see [the angular_sign section](#2-angular_sign-coordinate-frame).
- **Docker: `port 6080 is already allocated`.** Another copy is running. Run `docker compose down`, then try again.
- **Windows x11 mode: `could not connect to display`.** You started the sim from PowerShell. Run `docker compose down`, then start it again from a WSL terminal. If `/dev/dri` errors, delete the `devices:` lines in `compose.x11.yaml`.
- **Windows: `bad interpreter` or `\r` errors.** Your clone converted line endings. Run `git config core.autocrlf false`, delete the folder and clone again.