# ARISE Lab Simulation: run it

Everything you need to run the sim with Docker. Copy this folder anywhere, or
download just this folder by pasting these lines into a terminal:

```bash
# Linux, Mac, WSL
mkdir -p run/workspace && cd run
B=https://raw.githubusercontent.com/TASelwyn/CapstoneGazebo/master/run
curl -fsSL --remote-name-all $B/compose.yaml $B/compose.x11.yaml $B/README.md
curl -fsSL $B/workspace/README.md -o workspace/README.md
```

```powershell
# Windows PowerShell
mkdir run\workspace -Force | Out-Null; cd run
$B = "https://raw.githubusercontent.com/TASelwyn/CapstoneGazebo/master/run"
foreach ($f in "compose.yaml", "compose.x11.yaml", "README.md", "workspace/README.md") { iwr -UseBasicParsing "$B/$f" -OutFile $f }
```

Then start it (see [Start](#start)). To update later, run the same lines again from the folder that contains `run/`. Only the compose files and READMEs are replaced, so `config/` and anything in `workspace/` stay.

You need **Docker Desktop** (Windows/Mac) or **Docker Engine** (Linux).

## Start

```bash
docker compose -f compose.yaml -f compose.x11.yaml up
```

Gazebo and the teleop window open as normal windows on your desktop.

- **Linux:** run `xhost +local:docker` first (once per login).
- **Windows:** run it from a WSL terminal (e.g. Ubuntu), `cd`'d to this folder
  (`/mnt/c/...`), not PowerShell: from PowerShell Gazebo can't reach the display
  and crashes with `could not connect to display`. Needs Windows 11, or Windows 10
  with WSL from the Microsoft Store (`wsl --version` lists a WSLg version).
  Run `docker compose exec` from WSL too.

The first start downloads the sim (several GB). Stop with **Ctrl+C**. Get a
newer version with `docker compose pull`.

**Mac, or no WSL:** use the browser view instead: `docker compose up`, then
when the terminal shows `Open http://localhost:6080/...`, open
**http://localhost:6080/vnc.html?autoconnect=1&resize=remote**.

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
2. Restart the sim.
3. Run these in a second terminal. `teleop` and `wander` are shortcuts for
   `ros2 run lab_controllers teleop` / `wander`, so they only work once step 1 is done.
   `reset` is part of the sim and always works.

| What | Command |
|---|---|
| WASD driving window, from `lab_controllers` (its own window, or inside the browser view) | `docker compose exec sim teleop` (or `... teleop clearpath`) |
| Drive randomly, from `lab_controllers` | `docker compose exec sim wander` |
| Robots back to start | `docker compose exec sim reset` |
| Any ROS command | `docker compose exec sim ros-env <command>` |

The robot names, topics and IDs in `config/sim.yaml` must match
lab_controllers' config. With lab_controllers in `workspace/`, the sim checks
this at start-up and prints a **WARNING** listing anything that doesn't match.

Any program in a `workspace/` package runs the same way, with no shortcut needed:

```bash
docker compose exec sim ros-env ros2 run <package> <executable> [args]
# e.g. docker compose exec sim ros-env ros2 run lab_controllers target_follower
```

See the main README in the sim's repo for everything else.
