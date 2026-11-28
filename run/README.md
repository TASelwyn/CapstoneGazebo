# ARISE Lab Simulation: run it

Everything you need to run the sim with Docker. Copy this folder anywhere, or
download just this folder by pasting these lines into a terminal:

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

You need **Docker Desktop** (Windows/Mac) or **Docker Engine** (Linux).

## Start

```
docker compose up
```

The first start downloads the sim (several GB). When the terminal shows
`Open http://localhost:6080/...`, open
**http://localhost:6080/vnc.html?autoconnect=1&resize=remote**.
Stop with **Ctrl+C**. Get a newer version with `docker compose pull`.

Gazebo (and the teleop window) in a normal window instead of the browser:

- **Linux:** `xhost +local:docker` then `docker compose -f compose.yaml -f compose.x11.yaml up`.
- **Windows:** open a WSL terminal (e.g. Ubuntu), `cd` to this folder (`/mnt/c/...`),
  then `docker compose -f compose.yaml -f compose.x11.yaml up`.
  Run it from WSL, not PowerShell: from PowerShell Gazebo can't reach the display
  and crashes with `could not connect to display`. Needs Windows 11, or Windows 10
  with WSL from the Microsoft Store (`wsl --version` lists a WSLg version).

## Folders

| Folder | What it's for |
|---|---|
| `config/` | `sim.yaml`: robots (name, model, `cmd_vel` topic, spawn point, rigid-body ID) and the simulated OptiTrack. Created from the defaults on first start. Edit it, then restart. Delete it to get the defaults back. |
| `workspace/` | Drop ROS 2 packages here, e.g. the `lab_controllers` folder. They're built on every start. |
| `logs/` | Build logs for `workspace/`. `build_output.log` has the full output. |

## Driving the robots (lab_controllers)

1. Copy the `lab_controllers` folder from
   [diffGamesCapstone2026](https://github.com/apCarleton/diffGamesCapstone2026/tree/main/src/lab_controllers)
   into `workspace/`, so you have `workspace/lab_controllers/`.
   Copy only that folder, not the whole repo.
2. Restart the sim (`docker compose up`).
3. Run these in a second terminal. `teleop` and `wander` are shortcuts for
   `ros2 run lab_controllers teleop` / `wander`, so they only work once step 1 is done.
   `reset` is part of the sim and always works.

| What | Command |
|---|---|
| WASD driving window, from `lab_controllers` (in the browser view, or its own window in x11 mode) | `docker compose exec sim teleop` (or `... teleop clearpath`) |
| Drive randomly, from `lab_controllers` | `docker compose exec sim wander` |
| Robots back to start | `docker compose exec sim reset` |
| Any ROS command | `docker compose exec sim ros-env <command>` |

At start-up the sim compares `config/sim.yaml` with `lab_controllers`'
`robots.yaml` and prints a **WARNING** if robot names, topics, IDs or
`angular_sign` / `mirror_y` don't match.

See the main README in the sim's repo for everything else.
