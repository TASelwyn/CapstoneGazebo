#!/usr/bin/env bash
# Container start-up: build your workspace/ packages on top of the sim that's
# built into the image, start the display, then run the given command (by
# default: the simulation).
set -e
source /opt/ros/jazzy/setup.bash
source /opt/arise_ws/install/setup.bash
cd /ws

# sim.yaml lives outside the image (compose mounts ./config) so editing it
# never needs a rebuild. First start: copy in the default.
if [[ -n "${ARISE_SIM_CONFIG:-}" && ! -f "$ARISE_SIM_CONFIG" ]]; then
  mkdir -p "$(dirname "$ARISE_SIM_CONFIG")"
  cp /opt/arise_ws/install/arise_sim/share/arise_sim/config/sim.yaml "$ARISE_SIM_CONFIG"
  echo "==> Created config/sim.yaml with the default settings; edit it and restart to change them."
fi

if ! grep -rqs --include=package.xml '<name>lab_controllers</name>' /ws/src; then
  echo "==> lab_controllers not found in workspace/: the sim runs, but teleop/wander won't."
  echo "    Copy the lab_controllers folder into this repo's workspace/ folder, then restart."
fi

# colcon never deletes the build of a package that's been removed from
# workspace/, and the leftover breaks the launch. Drop those first.
keep=" $(colcon list --names-only 2>/dev/null | xargs) "
for d in /ws/install/*/ /ws/build/*/; do
  [[ -d "$d" ]] || continue
  pkg=$(basename "$d")
  [[ "$keep" == *" $pkg "* ]] || { echo "==> Removing old build of $pkg (no longer in workspace/)"; rm -rf "$d"; }
done

echo "==> Building workspace/ ..."
mkdir -p /ws/log
colcon build --symlink-install --event-handlers console_cohesion- >/ws/log/build_output.log 2>&1 \
  || { cat /ws/log/build_output.log; echo "Build failed (log above, also in logs/build_output.log)."; exit 1; }
source /usr/local/bin/ros-setup.sh

case "${GUI_MODE:-novnc}" in
  novnc)
    # Virtual screen -> VNC -> web page at http://localhost:6080 (compose.vnc.yaml)
    export DISPLAY=:1
    export LIBGL_ALWAYS_SOFTWARE=1   # software rendering; no GPU needed
    export QT_X11_NO_MITSHM=1
    # A restarted container keeps /tmp, including the last run's display lock,
    # which would stop Xvfb from starting. Clear it, then wait for the screen.
    rm -f /tmp/.X1-lock /tmp/.X11-unix/X1
    Xvfb :1 -screen 0 "${SCREEN_SIZE:-1600x900}x24" +extension GLX +render -noreset >/tmp/xvfb.log 2>&1 &
    for _ in $(seq 100); do [[ -S /tmp/.X11-unix/X1 ]] && break; sleep 0.1; done
    [[ -S /tmp/.X11-unix/X1 ]] || { cat /tmp/xvfb.log; echo "Virtual screen failed to start (log above)."; exit 1; }
    openbox >/tmp/openbox.log 2>&1 &
    x11vnc -display :1 -forever -shared -nopw -quiet -rfbport 5900 >/tmp/x11vnc.log 2>&1 &
    websockify --web /usr/share/novnc 6080 localhost:5900 >/tmp/novnc.log 2>&1 &
    echo "==> Open http://localhost:6080/vnc.html?autoconnect=1&resize=remote in your browser"
    ;;
  x11)
    # Draw on your own desktop (the default in compose.yaml).
    echo "==> Using your desktop's display ($DISPLAY)"
    ;;
  none)
    echo "==> No display; pass gui:=false to the launch command."
    ;;
  *)
    echo "Unknown GUI_MODE '$GUI_MODE' (use novnc, x11 or none)"; exit 1 ;;
esac

exec "$@"
