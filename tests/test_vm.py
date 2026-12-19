import unittest

from algologic1 import AlgoLogic1Constant as C
from algologic1 import (
    AlgoLogic1VM,
    Point,
)


class VM(AlgoLogic1VM):
    pass


class PointTests(unittest.TestCase):
    def test_coordinates_are_read_only(self) -> None:
        point = Point(-1, 10)
        self.assertEqual((point.x, point.y), (-1, 10))
        with self.assertRaises(AttributeError):
            point.x = 2  # type: ignore[misc]


class VMTests(unittest.TestCase):
    def vm(
        self,
        board: tuple[str, ...] = ("＃＃＃＃＃", "＃！＃＃＃", "＃＃０＃＃", "＃＃＃＃＃", "＃＃＃＃＃"),
        commands: tuple[tuple[str, int], ...] = ((C.CMD_FORWARD, 4), (C.CMD_LEFT, 2),
                                                (C.CMD_RIGHT, 2), (C.CMD_TURN, 1),
                                                (C.CMD_LOOP, 1), (C.CMD_LOOP_END, 1)),
    ) -> VM:
        return VM(board, commands)

    def test_abstract_base_rejects_direct_instantiation(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "派生クラス"):
            AlgoLogic1VM(
                ("＃＃＃", "！０＃", "＃＃＃"),
                ((C.CMD_FORWARD, 1),),
            )

    def test_invalid_command_inventory_message_is_japanese(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "使用可能なコマンド"):
            VM(
                ("＃＃＃", "！０＃", "＃＃＃"),
                (),
            )

    def test_command_inventory_and_argument_limits(self) -> None:
        vm = self.vm()
        self.assertIn(C.CMD_FORWARD_FORWARD, vm.get_commands())
        self.assertEqual(vm.get_command_args()[C.CMD_FORWARD], (1, 2, 3, 4))

        small = self.vm(
            board=("＃＃＃＃", "＃！＃＃", "＃＃０＃", "＃＃＃＃"),
            commands=((C.CMD_FORWARD, 2), (C.CMD_LEFT, 1)),
        )
        self.assertEqual(small.get_command_args()[C.CMD_FORWARD], (1, 2, 3))
        self.assertNotIn(C.CMD_FORWARD_FORWARD, small.get_command_args())

    def test_execute_resets_state_and_collects_only_destination_flag(self) -> None:
        vm = self.vm(
            board=("＃＃＃＃＃", "＃＃！＃！", "＃＃０＃＃", "＃＃＃＃＃", "＃＃＃＃＃"),
            commands=((C.CMD_FORWARD, 4), (C.CMD_TURN, 1)),
        )
        self.assertFalse(vm.execute(((C.CMD_FORWARD, 1),)))
        self.assertTrue(
            vm.execute(
                (
                    (C.CMD_FORWARD, 1),
                    (C.CMD_TURN, 90),
                    (C.CMD_FORWARD, 2),
                )
            )
        )

        middle_flag = self.vm(
            board=("＃＃＃＃＃", "＃＃＃＃＃", "＃＃０＃＃", "＃＃！＃＃", "＃＃＃＃＃"),
            commands=((C.CMD_FORWARD, 4), (C.CMD_TURN, 1)),
        )
        self.assertFalse(middle_flag.execute(((C.CMD_TURN, 180), (C.CMD_FORWARD, 2))))

    def test_composite_same_direction_commands_and_unavailable_turn(self) -> None:
        for command, board in (
            (
                C.CMD_FORWARD_FORWARD,
                ("＃＃＃＃＃＃＃", "＃＃＃！＃＃＃", "＃＃＃＃＃＃＃",
                 "＃＃＃０＃＃＃", "＃＃＃＃＃＃＃", "＃＃＃＃＃＃＃",
                 "＃＃＃＃＃＃＃"),
            ),
            (
                C.CMD_LEFT_LEFT,
                ("＃＃＃＃＃＃＃", "＃＃＃＃＃＃＃", "＃＃＃＃＃＃＃",
                 "＃！＃０＃＃＃", "＃＃＃＃＃＃＃", "＃＃＃＃＃＃＃",
                 "＃＃＃＃＃＃＃"),
            ),
            (
                C.CMD_RIGHT_RIGHT,
                ("＃＃＃＃＃＃＃", "＃＃＃＃＃＃＃", "＃＃＃＃＃＃＃",
                 "＃＃＃０＃！＃", "＃＃＃＃＃＃＃", "＃＃＃＃＃＃＃",
                 "＃＃＃＃＃＃＃"),
            ),
        ):
            with self.subTest(command=command):
                vm = self.vm(
                    board=board,
                    commands=((C.CMD_FORWARD, 2), (C.CMD_LEFT, 2), (C.CMD_RIGHT, 2)),
                )
                self.assertTrue(vm.execute(((command, 2),)))

        no_turn_inventory = self.vm(
            board=("＃＃＃＃＃", "＃＃＃＃＃", "＃＃０！＃", "＃＃＃＃＃", "＃＃＃＃＃"),
            commands=((C.CMD_FORWARD, 1),),
        )
        self.assertTrue(
            no_turn_inventory.execute(((C.CMD_TURN, 90), (C.CMD_FORWARD, 1)))
        )

    def test_move_failures_are_reported_as_false(self) -> None:
        end_outside = self.vm(
            board=("＃＃＃＃＃", "＃！＃＃＃", "＃０　＃＃", "＃＃＃＃＃", "＃＃＃＃＃"),
            commands=((C.CMD_FORWARD, 2), (C.CMD_TURN, 1)),
        )
        self.assertFalse(end_outside.execute(((C.CMD_TURN, 90), (C.CMD_FORWARD, 1))))

        crossed_outside = self.vm(
            board=("＃＃＃＃＃", "＃！＃＃＃", "＃０　＃＃", "＃＃＃＃＃", "＃＃＃＃＃"),
            commands=((C.CMD_FORWARD, 2), (C.CMD_TURN, 1)),
        )
        self.assertFalse(crossed_outside.execute(((C.CMD_TURN, 90), (C.CMD_FORWARD, 2))))

        edge = self.vm(
            board=("０＃＃", "＃！＃", "＃＃＃"),
            commands=((C.CMD_FORWARD, 1),),
        )
        self.assertFalse(edge.execute(((C.CMD_FORWARD, 1),)))

    def test_loop_execution_and_pair_validation(self) -> None:
        vm = self.vm(
            board=("＃＃＃＃＃", "＃＃！！＃", "＃＃０＃＃", "＃＃＃＃＃", "＃＃＃＃＃"),
            commands=((C.CMD_FORWARD, 2), (C.CMD_TURN, 1), (C.CMD_LOOP, 2),
                      (C.CMD_LOOP_END, 2)),
        )
        self.assertTrue(
            vm.execute(
                (
                    (C.CMD_LOOP, 2),
                    (C.CMD_FORWARD, 1),
                    (C.CMD_LOOP, 2),
                    (C.CMD_TURN, 90),
                    (C.CMD_LOOP_END, None),
                    (C.CMD_LOOP_END, None),
                )
            )
        )
        with self.assertRaises(RuntimeError):
            vm.execute(((C.CMD_LOOP, 2), (C.CMD_FORWARD, 1)))

    def test_composite_move_uses_line_trace_and_skips_corner_neighbors(self) -> None:
        vm = self.vm(
            board=("＃＃＃＃＃", "＃！　＃＃", "＃　０＃＃", "＃＃＃＃＃", "＃＃＃＃＃"),
            commands=((C.CMD_FORWARD, 1), (C.CMD_LEFT, 1)),
        )
        self.assertTrue(vm.execute(((C.CMD_FORWARD_LEFT, (1, 1)),)))

        blocking = self.vm(
            board=("＃！＃＃＃", "＃　＃＃＃", "＃＃＃＃＃", "＃＃０＃＃", "＃＃＃＃＃"),
            commands=((C.CMD_FORWARD, 1), (C.CMD_LEFT, 1), (C.CMD_TURN, 1)),
        )
        self.assertFalse(blocking.execute(((C.CMD_FORWARD_LEFT, (3, 1)),)))

    def test_command_list_validators(self) -> None:
        vm = self.vm()
        self.assertTrue(vm.check_commands_c((C.CMD_FORWARD_LEFT, C.CMD_FORWARD)))
        self.assertFalse(
            vm.check_commands_c(
                (
                    C.CMD_FORWARD_LEFT,
                    C.CMD_FORWARD_LEFT,
                    C.CMD_FORWARD,
                    C.CMD_FORWARD,
                    C.CMD_FORWARD,
                )
            )
        )
        self.assertTrue(
            vm.check_commands_p(
                (C.CMD_LOOP, C.CMD_FORWARD, C.CMD_TURN, C.CMD_LOOP_END, C.CMD_FORWARD)
            )
        )
        self.assertFalse(vm.check_commands_p((C.CMD_FORWARD, C.CMD_TURN)))

    def test_bad_board_and_inventory_are_rejected(self) -> None:
        with self.assertRaises(RuntimeError):
            VM(("###", "！０＃", "＃＃＃"), ((C.CMD_FORWARD, 1),))
        with self.assertRaises(RuntimeError):
            VM(("＃＃＃", "！０＃", "＃＃＃"), ((C.CMD_FORWARD, 0),))
        with self.assertRaisesRegex(RuntimeError, "使用できない文字"):
            VM(("＃＃＃＃", "！０ ＃", "＃＃＃＃"), ((C.CMD_FORWARD, 1),))


if __name__ == "__main__":
    unittest.main()
