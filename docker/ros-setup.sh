# Sourced (not run) to set up ROS inside the container: ROS 2 Jazzy, then the
# sim built into the image, then your workspace/ packages if they're built.
source /opt/ros/jazzy/setup.bash
source /opt/arise_ws/install/setup.bash
if [ -f /ws/install/setup.bash ]; then
  source /ws/install/setup.bash
fi
