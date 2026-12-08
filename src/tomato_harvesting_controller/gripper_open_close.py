def command_gripper(self, position: float) -> bool:
        self.get_logger().info(f"Waiting for action server: {ACTION_NAME}")
        if not self._client.wait_for_server(timeout_sec=10.0):
            self.get_logger().error(
                "Action server not available. Check the gripper controller."
            )
            return False

        goal = GripperCommand.Goal()
        goal.command.position = position
        goal.command.max_effort = MAX_EFFORT

        self.get_logger().info(f"Sending gripper position: {position:.3f} m")
        send_goal_future = self._client.send_goal_async(goal)
        rclpy.spin_until_future_complete(self, send_goal_future)

        goal_handle = send_goal_future.result()
        if goal_handle is None or not goal_handle.accepted:
            self.get_logger().error("Gripper goal was rejected.")
            return False

        self.get_logger().info("Goal accepted; waiting for result...")
        result_future = goal_handle.get_result_async()
        rclpy.spin_until_future_complete(self, result_future)

        wrapped_result = result_future.result()
        if wrapped_result is None:
            self.get_logger().error("No result received.")
            return False

        result = wrapped_result.result
        self.get_logger().info(
            f"Finished. Reached goal: {result.reached_goal}; "
            f"stalled: {result.stalled}; "
            f"position: {result.position:.3f} m"
        )
        return bool(result.reached_goal)



def main(args=None):
    rclpy.init(args=args)

    node = GripperClient()

    try:
        # Step 1: Open gripper
        node.get_logger().info("Opening gripper...")
        success = node.command_gripper(0.08)

        if not success:
            return 1

        # Step 2: Wait 2 seconds
        import time
        node.get_logger().info("Waiting 2 seconds...")
        time.sleep(2)

        # Step 3: Close gripper
        node.get_logger().info("Closing gripper...")
        success = node.command_gripper(0.0)

        if success:
            node.get_logger().info("Open-close sequence completed!")

        return 0 if success else 1

    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    raise SystemExit(main())
