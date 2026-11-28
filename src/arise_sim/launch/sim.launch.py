"""Start the lab simulation (sim-only parts).

    ros2 launch arise_sim sim.launch.py

Options (all optional):
    gui:=false                run Gazebo without its window (faster, no display needed)
    obstacles:=true           add the original drone-world boxes and landmarks
    sim_config:=/path/to.yaml use a different sim.yaml (default: $ARISE_SIM_CONFIG
                              if set, as in Docker, else the packaged one)

What it starts:
    Gazebo (ARISE cage) -> the robots -> ROS<->Gazebo bridge
    -> simulated OptiTrack (/mocap_rigid_bodies)

Robot names, models, topics and IDs all come from sim.yaml. The sim runs
without lab_controllers; if it's installed (copied into workspace/), the sim
only compares sim.yaml with its robots.yaml and warns about anything
that would stop teleop / follow / wander from working in the sim.
"""
import os

import xacro
import yaml
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (AppendEnvironmentVariable, DeclareLaunchArgument,
                            IncludeLaunchDescription, LogInfo, OpaqueFunction)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

WORLD_NAME = 'arise_lab'


def _truthy(value):
    return str(value).strip().lower() in ('1', 'true', 'yes', 'on')


def _check_lab_controllers(sim_cfg, sim_config):
    """Compare sim.yaml with lab_controllers' robots.yaml, if it's installed.

    Returns log lines. Never fails the launch: the sim works without it.
    """
    try:
        from lab_controllers.robot_config import config_path, load_config
        path = config_path()
        lab = load_config(path)
    except Exception:  # not downloaded/built, or robots.yaml unreadable
        return ['lab_controllers not found; the sim runs without it. '
                'To drive with teleop/wander: copy the lab_controllers folder into workspace/, then restart.']

    problems = []
    lab_robots = lab.get('robots') or {}
    for name, sim_r in sim_cfg['robots'].items():
        lab_r = lab_robots.get(name)
        if lab_r is None:
            problems.append(f'robot "{name}" is not in robots.yaml')
            continue
        for key, default in (('cmd_vel_topic', None), ('cmd_vel_stamped', False),
                             ('rigid_body_id', None)):
            if sim_r.get(key, default) != lab_r.get(key, default):
                problems.append(f'{name}.{key}: sim.yaml {sim_r.get(key, default)!r}, '
                                f'robots.yaml {lab_r.get(key, default)!r}')
    for name in lab_robots:
        if name not in sim_cfg['robots']:
            problems.append(f'robot "{name}" in robots.yaml is not simulated')

    mocap = sim_cfg.get('mocap', {})
    sim_topic = mocap.get('topic', '/mocap_rigid_bodies')
    lab_topic = lab.get('mocap_topic', '/mocap_rigid_bodies')
    if sim_topic != lab_topic:
        problems.append(f'mocap topic: sim.yaml {sim_topic!r}, robots.yaml {lab_topic!r}')

    mirror = bool(mocap.get('frame', {}).get('mirror_y', False))
    sign = float(lab.get('angular_sign', -1.0))
    if (sign < 0) != mirror:
        problems.append(f'robots.yaml angular_sign is {sign:g} but sim.yaml mirror_y is '
                        f'{str(mirror).lower()}, so steering will turn the wrong way '
                        f'(use mirror_y: {str(sign < 0).lower()})')

    if not problems:
        return [f'lab_controllers settings ({path}) match {sim_config}.']
    return [f'WARNING: {sim_config} and {path} disagree:'] + [f'  - {p}' for p in problems]


def _setup(context):
    share = get_package_share_directory('arise_sim')

    sim_config = LaunchConfiguration('sim_config').perform(context)
    with open(sim_config, 'r') as f:
        sim_cfg = yaml.safe_load(f)
    for name, sim_r in sim_cfg['robots'].items():
        missing = [k for k in ('model', 'cmd_vel_topic') if k not in sim_r]
        if missing:
            raise RuntimeError(f'Robot "{name}" in {sim_config} is missing: {", ".join(missing)}')

    gui = _truthy(LaunchConfiguration('gui').perform(context))
    actions = [LogInfo(msg=f'Sim settings: {sim_config}')]
    actions += [LogInfo(msg=line) for line in _check_lab_controllers(sim_cfg, sim_config)]

    # --- Gazebo --------------------------------------------------------------
    world_file = os.path.join(share, 'worlds', 'arise_lab.sdf')
    gz_args = f'-r {"" if gui else "-s "}{world_file}'
    actions.append(IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(
            get_package_share_directory('ros_gz_sim'), 'launch', 'gz_sim.launch.py')),
        launch_arguments={'gz_args': gz_args, 'on_exit_shutdown': 'true'}.items()))

    # --- Robots ----------------------------------------------------------------
    bridge_args = ['/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock']
    for name, sim_r in sim_cfg['robots'].items():
        urdf = xacro.process_file(
            os.path.join(share, 'urdf', f'{sim_r["model"]}.urdf.xacro'),
            mappings={
                'name': name,
                'cmd_vel_topic': sim_r['cmd_vel_topic'],
                'ground_truth_topic': f'/sim/{name}/ground_truth',
                'ground_truth_rate': str(sim_cfg.get('mocap', {}).get('rate_hz', 120)),
            }).toxml()
        x, y, yaw = (float(v) for v in sim_r.get('spawn', [0.0, 0.0, 0.0]))
        actions.append(Node(
            package='ros_gz_sim', executable='create', name=f'spawn_{name}', output='screen',
            arguments=['-world', WORLD_NAME, '-name', name, '-string', urdf,
                       '-x', str(x), '-y', str(y), '-z', '0.02', '-Y', str(yaw)]))

        twist = 'TwistStamped' if sim_r.get('cmd_vel_stamped', False) else 'Twist'
        bridge_args += [
            f'{sim_r["cmd_vel_topic"]}@geometry_msgs/msg/{twist}]gz.msgs.Twist',
            f'/sim/{name}/ground_truth@nav_msgs/msg/Odometry[gz.msgs.Odometry',
        ]

    if _truthy(LaunchConfiguration('obstacles').perform(context)):
        actions.append(Node(
            package='ros_gz_sim', executable='create', name='spawn_obstacles', output='screen',
            arguments=['-world', WORLD_NAME, '-name', 'lab_obstacles', '-file',
                       os.path.join(share, 'models', 'lab_obstacles', 'model.sdf')]))

    actions.append(Node(
        package='ros_gz_bridge', executable='parameter_bridge', name='gz_bridge',
        output='screen', arguments=bridge_args))

    # --- Simulated OptiTrack ---------------------------------------------------
    actions.append(Node(
        package='arise_sim', executable='mocap_sim', name='mocap_sim', output='screen',
        parameters=[{'sim_config': sim_config, 'use_sim_time': True}]))

    actions.append(LogInfo(msg='Sim ready. Drive: ros2 run lab_controllers teleop | '
                               'Wander: ros2 run lab_controllers wander | '
                               'Reset: ros2 run arise_sim reset'))
    return actions


def generate_launch_description():
    share = get_package_share_directory('arise_sim')
    return LaunchDescription([
        DeclareLaunchArgument('gui', default_value='true',
                              description='Show the Gazebo window'),
        DeclareLaunchArgument('obstacles', default_value='false',
                              description='Add the original obstacle boxes and landmarks'),
        DeclareLaunchArgument('sim_config',
                              default_value=os.environ.get('ARISE_SIM_CONFIG')
                              or os.path.join(share, 'config', 'sim.yaml'),
                              description='Simulation settings file '
                                          '(default: $ARISE_SIM_CONFIG, else the packaged sim.yaml)'),
        AppendEnvironmentVariable('GZ_SIM_RESOURCE_PATH', os.path.join(share, 'models')),
        OpaqueFunction(function=_setup),
    ])
