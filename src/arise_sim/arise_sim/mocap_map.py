#!/usr/bin/env python3
"""Live top-down ASCII map of the OptiTrack rigid bodies, in the terminal.

Usage:  ros2 run arise_sim mocap_map
        ros2 run arise_sim mocap_map --topic /mocap_rigid_bodies --quat

Works with the sim or the real OptiTrack. Robot names come from sim.yaml
($ARISE_SIM_CONFIG if set, else the packaged one); other IDs show as "id N".
Ctrl+C to quit.
"""
import argparse
import math
import os
import string
import sys
import threading
import time

import rclpy
import yaml
from ament_index_python.packages import get_package_share_directory
from rclpy.executors import ExternalShutdownException
from mocap_optitrack_interfaces.msg import RigidBodyArray

SYMBOLS = string.ascii_uppercase + string.digits
ARROWS = '→↗↑↖←↙↓↘'   # heading arrows, counter-clockwise from +x


def robot_names():
    """rigid_body_id -> robot name, from sim.yaml. Empty if it can't be read."""
    try:
        path = os.environ.get('ARISE_SIM_CONFIG') or os.path.join(
            get_package_share_directory('arise_sim'), 'config', 'sim.yaml')
        with open(path, 'r') as f:
            robots = (yaml.safe_load(f) or {}).get('robots') or {}
        return {int(r['rigid_body_id']): name for name, r in robots.items()
                if 'rigid_body_id' in r}
    except Exception:
        return {}


def fmt_orientation(q, mode):
    qx, qy, qz, qw = q
    if mode == 'quat':
        return f'qx={qx:6.3f}  qy={qy:6.3f}  qz={qz:6.3f}  qw={qw:6.3f}'
    roll = math.degrees(math.atan2(2 * (qw * qx + qy * qz), 1 - 2 * (qx * qx + qy * qy)))
    pitch = math.degrees(math.asin(max(-1.0, min(1.0, 2 * (qw * qy - qz * qx)))))
    yaw = math.degrees(math.atan2(2 * (qw * qz + qx * qy), 1 - 2 * (qy * qy + qz * qz)))
    arrow = ARROWS[int(round((yaw % 360) / 45.0)) % 8]
    return f'yaw={yaw:7.1f}° {arrow}  pitch={pitch:6.1f}°  roll={roll:6.1f}°'


class Map:
    def __init__(self, a, names):
        self.a = a
        self.names = names
        self.lock = threading.Lock()
        self.bodies = {}   # label -> (x, y, z, last_seen, valid, quat)
        self.symbols = {}

    def on_msg(self, msg):
        now = time.monotonic()
        with self.lock:
            for rb in msg.rigid_bodies:
                label = self.names.get(int(rb.id), f'id {rb.id}')
                p, q = rb.pose_stamped.pose.position, rb.pose_stamped.pose.orientation
                self.bodies[label] = (p.x, p.y, p.z, now, rb.valid, (q.x, q.y, q.z, q.w))
                if label not in self.symbols:
                    self.symbols[label] = SYMBOLS[len(self.symbols) % len(SYMBOLS)]

    def to_cell(self, x, y):
        a = self.a
        col = int((x - a.x_min) / (a.x_max - a.x_min) * (a.width - 1) + 0.5)
        row = int((a.y_max - y) / (a.y_max - a.y_min) * (a.height - 1) + 0.5)
        inside = 0 <= col < a.width and 0 <= row < a.height
        return min(max(col, 0), a.width - 1), min(max(row, 0), a.height - 1), inside

    def render(self):
        a = self.a
        now = time.monotonic()
        grid = [[' '] * a.width for _ in range(a.height)]
        c, r, ok = self.to_cell(0.0, 0.0)
        if ok:
            grid[r][c] = '+'

        legend = []
        with self.lock:
            items = sorted(self.bodies.items())
        for label, (x, y, z, seen, valid, quat) in items:
            sym = self.symbols[label]
            if now - seen > a.timeout:
                legend.append(f' {sym}  {label:<12} (lost)')
                continue
            if not valid:
                legend.append(f' {sym}  {label:<12} (not tracked)')
                continue
            c, r, inside = self.to_cell(x, y)
            grid[r][c] = '*' if grid[r][c] not in (' ', '+') else sym
            flag = '' if inside else '  [out of bounds]'
            legend.append(f' {sym}  {label:<12} x={x:6.2f}  y={y:6.2f}  z={z:5.2f}  '
                          f'{fmt_orientation(quat, a.orientation)}{flag}')

        border = '+' + '-' * a.width + '+'
        lines = [border] + ['|' + ''.join(row) + '|' for row in grid] + [border]
        lines.append(f' x: [{a.x_min}, {a.x_max}]  y: [{a.y_min}, {a.y_max}]  '
                     f'(+ = origin, x right, y up)  {a.topic}')
        lines += legend or [' waiting for data ...']
        return '\n'.join(lines)


def main(args=None):
    argv = rclpy.utilities.remove_ros_args(sys.argv if args is None else args)[1:]
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--topic', default='/mocap_rigid_bodies')
    # Defaults cover the ARISE cage floor (about x -2..2, y -4.2..4).
    p.add_argument('--x-min', dest='x_min', type=float, default=-2.2)
    p.add_argument('--x-max', dest='x_max', type=float, default=2.2)
    p.add_argument('--y-min', dest='y_min', type=float, default=-4.4)
    p.add_argument('--y-max', dest='y_max', type=float, default=4.2)
    p.add_argument('--height', type=int, default=26, help='map rows')
    p.add_argument('--width', type=int, default=0,
                   help='map columns (default: matches the area, as characters are ~2x taller than wide)')
    p.add_argument('--rate', type=float, default=10.0, help='redraws per second')
    p.add_argument('--timeout', type=float, default=1.0,
                   help='seconds without updates before a body shows as lost')
    p.add_argument('--quat', dest='orientation', action='store_const', const='quat', default='rpy',
                   help='show raw quaternions instead of yaw/pitch/roll')
    a = p.parse_args(argv)
    if a.width <= 0:
        a.width = max(10, round(a.height * 2 * (a.x_max - a.x_min) / (a.y_max - a.y_min)))

    rclpy.init(args=args)
    node = rclpy.create_node('mocap_map')
    m = Map(a, robot_names())
    node.create_subscription(RigidBodyArray, a.topic, m.on_msg, 10)

    def draw():
        sys.stdout.write('\033[H\033[J' + m.render() + '\n')
        sys.stdout.flush()

    node.create_timer(1.0 / a.rate, draw)
    sys.stdout.write('\033[?25l')  # hide cursor
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        sys.stdout.write('\033[?25h\n')
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
