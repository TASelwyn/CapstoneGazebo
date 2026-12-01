# ARISE Lab Simulation: run it

Everything you need to run the sim with Docker. Copy this folder anywhere, or
download just this folder by pasting these lines into a terminal:

```bash
# Linux, Mac, WSL
mkdir -p run/workspace && cd run
B=https://raw.githubusercontent.com/TASelwyn/CapstoneGazebo/master/run
curl -fsSL --remote-name-all $B/compose.yaml $B/compose.vnc.yaml $B/README.md
curl -fsSL $B/workspace/README.md -o workspace/README.md
```

```powershell
# Windows PowerShell
mkdir run\workspace -Force | Out-Null; cd run
$B = "https://raw.githubusercontent.com/TASelwyn/CapstoneGazebo/master/run"
foreach ($f in "compose.yaml", "compose.vnc.yaml", "README.md", "workspace/README.md") { iwr -UseBasicParsing "$B/$f" -OutFile $f }
```

Then start it. To update later, run the same lines again from the folder that contains `run/`. Only the compose files and READMEs are replaced, so `config/` and anything in `workspace/` stay.

You need **Docker Desktop** (Windows/Mac) or **Docker Engine** (Linux).

## Start

> **Windows: run this in a WSL terminal (e.g. Ubuntu), not PowerShell or CMD.**

```bash
docker compose up
```

Gazebo and the teleop window open as normal windows on your desktop.

- **Windows:** open WSL,
  then `cd` to this folder through
  `cd /mnt/c/Users/<you>/Desktop/run`. Needs Windows 11, or Windows 10 with WSL
  from the Microsoft Store (`wsl --version` lists a WSLg version). Run the
  `docker compose exec` commands below from WSL too.
- **Linux:** run `xhost +local:docker` first (once per login).

The first start downloads the sim (several GB). After that, a start checks for a
newer version if the last check was over 3 days ago, and downloads only what
changed. Get the newest version right away with `docker compose pull`. Stop with
**Ctrl+C**.

**Mac, or no WSL:** use the browser view instead:
`docker compose -f compose.yaml -f compose.vnc.yaml up`, then open
**http://localhost:6080/vnc.html?autoconnect=1&resize=remote**. Add the same
`-f compose.yaml -f compose.vnc.yaml` to the `docker compose exec` commands below.

### Native Linux, headless
```bash
./scripts/setup_native.sh
source lab_env.sh
ros2 launch arise_sim sim.launch.py gui:=false
```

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
2. Restart the sim. `docker compose down && docker compose up` (in WSL)
3. Run these in a second terminal. `teleop` and `wander` are shortcuts for
   `ros2 run lab_controllers teleop` / `wander`, so they only work once step 1 is done.
   `reset` and `mocap-map` are part of the sim and always work.

| What | Command |
|---|---|
| Live map positions in CLI | `docker compose exec sim mocap-map` |
| Robots back to start | `docker compose exec sim reset` |
| WASD driving window, from `lab_controllers` (its own window, or inside the browser view) | `docker compose exec sim teleop` (or `... teleop clearpath`) |
| Drive randomly, from `lab_controllers` | `docker compose exec sim wander` |
| Any ROS command | `docker compose exec sim ros-env <command>` |

Any program in a `workspace/` package runs the same way, with no shortcut needed:

```bash
docker compose exec sim ros-env ros2 run <package> <executable> [args]
# e.g. docker compose exec sim ros-env ros2 run lab_controllers target_follower
```

```bash
# No internet
docker compose up --pull never
```

See the main README in the sim's repo for everything else.
