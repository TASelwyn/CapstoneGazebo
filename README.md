# ARISE Lab Simulation

Gazebo sim of the ARISE drone cage (Carleton) with the lab's two ground robots, a **Clearpath Jackal** (`clearpath`) and a **Waveshare Wave Rover** (`waveshare`), tracked by a **simulated OptiTrack**. ROS 2 Jazzy + Gazebo Harmonic.

The robot control code, `lab_controllers`, lives in [apCarleton/diffGamesCapstone2026](https://github.com/apCarleton/diffGamesCapstone2026/tree/main/src/lab_controllers). The same code drives the sim and the real robots.

**To install and run the sim, see [run/README.md](run/README.md).** You only need the `run/` folder for that.

---

## How it works

```
Gazebo (cage + robots from sim.yaml)
  ├─ DiffDrive          ← <robot>/cmd_vel  (ros_gz_bridge)
  └─ OdometryPublisher  → /sim/<robot>/ground_truth
                              ↓
                        mocap_sim  →  /mocap_rigid_bodies  →  lab_controllers  →  <robot>/cmd_vel
```

The sim robots use the real robots' topic names, and the simulated OptiTrack publishes on the real `/mocap_rigid_bodies` topic, so lab_controllers can't tell the sim from the lab.

The world is the drone lab's `arise.world` without the drone, with gravity on, fixed QR panels and simple collision boxes.

## Settings

Everything the sim uses is in `sim.yaml`: robot models, topics, spawn points, OptiTrack IDs, noise and frame. Docker uses `run/config/sim.yaml`; native uses `src/arise_sim/config/sim.yaml`. Edits take effect on the next start, with no rebuild.

Its robot names, topics and IDs must match lab_controllers' config. If lab_controllers is installed, the sim warns at start-up when they don't.

| | clearpath | waveshare |
|---|---|---|
| Model | `clearpath` | `wave_rover` |
| Rigid-body ID | 3 | 2 |
| Command topic | `/clearpath/cmd_vel` | `/waveshare/cmd_vel` |

Speed limits and turn direction are per robot. On the real robots they live in each robot's `smooth_diffdrive_serial_bridge` config; in the sim, in the robot's URDF (`max_linear` / `max_angular`).

Sim launch options: `gui:=false` (no Gazebo window), `obstacles:=true` (original drone-world boxes), `sim_config:=/path/file.yaml`.

## Matching the real lab

- **IDs and topics:** check each robot's Streaming ID in Motive and its `cmd_vel` topic, and set them in `sim.yaml`.
- **Frame:** the controllers assume yaw increases counter-clockwise (seen from above), so keep `mirror_y: false`. To check, run `ros2 topic echo /mocap_rigid_bodies`, rotate a robot counter-clockwise by hand, and confirm yaw (`atan2(2(wz+xy), 1-2(y²+z²))`) increases. If it decreases, the frame is mirrored and the controllers need fixing. If one robot turns the wrong way for a positive `angular.z`, set `invert_angular: true` in its serial_bridge config.
- **Up axis:** push a robot forward; the coordinate that stays constant is up. If it's `y`, set `up_axis: y` in `sim.yaml` (though `target_follower` assumes Z-up). `origin` / `origin_yaw` move the OptiTrack origin.
- **Wave Rover size:** the wheelbase and track in `urdf/wave_rover.urdf.xacro` are estimates; measure the real robot.
## Safety

**Keep the sim off the robots' network.** Because it uses the real topic names, a sim sharing a network with real robots could drive them, or feed them fake positions. Docker is already isolated. For native, `source lab_env.sh` keeps ROS traffic on localhost: always use it for the sim, and never in a terminal meant for real robots.

**On the real robots,** start slow and keep the e-stop in reach. Teleop drives at the robot's max speed, so check each robot's serial_bridge limits first, and use `-p v_max:=0.1` for the follower. Run teleop from a laptop on the lab network (it needs a screen), with `ROS_DOMAIN_ID` set to the robots'. The serial bridge stops a robot if commands stop for 0.3 s; check this works before relying on it.

## Following

`follow.py` isn't in lab_controllers yet, so run `target_follower` directly. For example, `waveshare` (ID 2) following `clearpath` (ID 3):

```bash
docker compose exec sim ros-env ros2 run lab_controllers target_follower --ros-args -p robot_id:=2 -p target_id:=3 -p cmd_vel_topic:=/waveshare/cmd_vel
```

**Ctrl+C doesn't stop the robot** when it's run this way, because its final stop is sent after ROS has shut down. Stop it yourself afterwards, or `reset` in the sim.

Teleop keys: hold **W/S** (forward/back), **A/D** (turn), **Space** (stop), after clicking the window.

## Troubleshooting

- **Browser page is black:** wait for the `Open http://localhost:6080` line, then refresh. Gazebo can take 30+ s.
- **`package 'lab_controllers' not found` / duplicate package name:** `run/workspace/` must contain exactly `lab_controllers/package.xml`, not the whole diffGamesCapstone2026 repo.
- **Teleop window ignores keys:** click inside it first.
- **`port 6080 is already allocated`:** run `docker compose down`, then retry.
- **x11 mode: `could not connect to display`:** start from a WSL terminal, not PowerShell. If `/dev/dri` errors, delete the `devices:` lines in `compose.x11.yaml`.
- **Follower turns away from the target:** see the frame check in [Matching the real lab](#matching-the-real-lab).

---

## Native Linux and development

Native (Ubuntu 24.04, or WSL2 with Ubuntu 24.04) is faster, and Gazebo opens as a normal window:

```bash
./scripts/setup_native.sh     # once: installs ROS 2 Jazzy + Gazebo, builds src/ and run/workspace/
source lab_env.sh             # in every new sim terminal
ros2 launch arise_sim sim.launch.py
```

Commands are the same as in [run/README.md](run/README.md), without `docker compose exec sim` (e.g. `ros2 run lab_controllers teleop`, `ros2 run arise_sim reset`). Rebuild with `colcon build --symlink-install` after adding files or copying in lab_controllers.

**Docker image:** after changing `src/`, `docker/` or the `Dockerfile`, run `docker compose up --build` in the repo root (it reuses `run/`). The published image updates when master changes.

**Native troubleshooting:** `package 'arise_sim' not found`, or teleop doing nothing, means that terminal hasn't run `source lab_env.sh`. `bad interpreter` or `\r` errors mean your clone converted line endings: run `git config core.autocrlf false` and re-clone.
