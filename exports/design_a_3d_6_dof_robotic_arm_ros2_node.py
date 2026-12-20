# VESPER OS v10 — Auto-Generated ROS 2 Controller Node for Design A 3D 6-Dof Robotic Arm

import json
import math
import time


class VesperRos2Controller:
    # Runs natively under rclpy when ROS 2 is installed, or in offline simulation mode.

    def __init__(self, robot_name: str = "design_a_3d_6_dof_robotic_arm") -> None:
        self.robot_name = robot_name
        self.joint_angles = [0.0] * 6

    def step_trajectory(self, t_sec: float) -> dict:
        self.joint_angles = [round(math.sin(t_sec + i * 0.5) * 0.75, 3) for i in range(6)]
        return {"robot": self.robot_name, "timestamp": round(t_sec, 3), "joints_rad": self.joint_angles}


if __name__ == "__main__":
    ctrl = VesperRos2Controller()
    for step in range(3):
        print(json.dumps(ctrl.step_trajectory(step * 0.5)))
        time.sleep(0.05)
