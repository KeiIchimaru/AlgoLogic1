from abc import ABC
from collections import Counter
from fractions import Fraction

from algologic1.constants import AlgoLogic1Constant as C
from algologic1.errors import (
    UserCellOutsideError,
    UserOutOfBoardError,
    UserSteppedOutsideError,
)
from algologic1.point import Point

Command = tuple[str, int | tuple[int, int] | None]

# 角度は北を0度として時計回りに増やし、各方向の移動量を定義する。
_DIRECTIONS: dict[int, tuple[int, int]] = {
    0: (0, -1),
    45: (1, -1),
    90: (1, 0),
    135: (1, 1),
    180: (0, 1),
    225: (-1, 1),
    270: (-1, 0),
    315: (-1, -1),
}
_BASE_COMMANDS = (C.CMD_FORWARD, C.CMD_LEFT, C.CMD_RIGHT, C.CMD_TURN, C.CMD_LOOP, C.CMD_LOOP_END)
_MOVING_COMMANDS = (
    C.CMD_FORWARD,
    C.CMD_LEFT,
    C.CMD_RIGHT,
    C.CMD_FORWARD_FORWARD,
    C.CMD_FORWARD_LEFT,
    C.CMD_FORWARD_RIGHT,
    C.CMD_LEFT_LEFT,
    C.CMD_RIGHT_RIGHT,
)


class AlgoLogic1VM(ABC):
    def __init__(self, board: tuple[str, ...], commands: tuple[tuple[str, int], ...]) -> None:
        if type(self) is AlgoLogic1VM:
            raise RuntimeError("AlgoLogic1VMは派生クラスを通してインスタンス化してください。")

        self.__load_board(board)
        if not commands:
            raise RuntimeError("使用可能なコマンドを1件以上指定してください。")

        available: dict[str, int] = {}
        
        # 使用可能コマンドの形式を検証し、使用可能数を集計する。
        for item in commands:
            if not isinstance(item, tuple) or len(item) != 2:
                raise RuntimeError(f"使用可能コマンドの形式が不正です: {item!r}")
            name, count = item
            if name not in _BASE_COMMANDS:
                raise RuntimeError(f"使用できない基本コマンドです: {name!r}")
            if name in available:
                raise RuntimeError(f"使用可能コマンドが重複しています: {name!r}")
            if not isinstance(count, int) or isinstance(count, bool) or count < 1:
                raise RuntimeError(f"コマンド数は1以上の整数で指定してください: {name!r}={count!r}")
            available[name] = count

        # 組み合わせコマンドの使用可能数を計算する。
        for name, count in (
            (C.CMD_FORWARD_FORWARD, available.get(C.CMD_FORWARD, 0) // 2),
            (
                C.CMD_FORWARD_LEFT,
                min(available.get(C.CMD_FORWARD, 0), available.get(C.CMD_LEFT, 0)),
            ),
            (
                C.CMD_FORWARD_RIGHT,
                min(available.get(C.CMD_FORWARD, 0), available.get(C.CMD_RIGHT, 0)),
            ),
            (C.CMD_LEFT_LEFT, available.get(C.CMD_LEFT, 0) // 2),
            (C.CMD_RIGHT_RIGHT, available.get(C.CMD_RIGHT, 0) // 2),
        ):
            if count:
                available[name] = count
        self.__commands = available
        self.__reset()

    def execute(self, commands: tuple[Command, ...]) -> bool:
        self.__reset()
        try:
            self.__execute_commands(commands)
        except (UserOutOfBoardError, UserCellOutsideError, UserSteppedOutsideError):
            return False
        return self.__flags_remaining == 0

    def get_commands(self) -> tuple[str, ...]:
        return tuple(sorted(name for name, count in self.__commands.items() for _ in range(count)))

    def get_command_args(
        self,
    ) -> dict[str, tuple[int, ...] | tuple[tuple[int, ...], tuple[int, ...]] | None]:
        longest_side = max(len(self.__initial_board), len(self.__initial_board[0]))
        args_n = tuple(value for value in C.ARG_N if value < longest_side)
        args_nn = tuple(value for value in C.ARG_NN if value < longest_side)
        result: dict[str, tuple[int, ...] | tuple[tuple[int, ...], tuple[int, ...]] | None] = {}

        for name in self.__commands:
            if name in (C.CMD_FORWARD, C.CMD_LEFT, C.CMD_RIGHT):
                if args_n:
                    result[name] = args_n
            elif name == C.CMD_TURN:
                result[name] = C.ARG_T
            elif name == C.CMD_LOOP:
                result[name] = C.ARG_L
            elif name == C.CMD_LOOP_END:
                result[name] = None
            elif name in (C.CMD_FORWARD_FORWARD, C.CMD_LEFT_LEFT, C.CMD_RIGHT_RIGHT):
                if args_nn:
                    result[name] = args_nn
            elif name in (C.CMD_FORWARD_LEFT, C.CMD_FORWARD_RIGHT) and args_n:
                result[name] = (args_n, args_n)
        return result

    def check_commands_c(self, commands: tuple[str, ...]) -> bool:
        self.__validate_command_names(commands)
        usage = Counter(commands)
        if usage[C.CMD_LOOP] != usage[C.CMD_LOOP_END]:
            return False
        if any(count > self.__commands.get(name, 0) for name, count in usage.items()):
            return False

        base_usage = Counter(
            {
                C.CMD_FORWARD: usage[C.CMD_FORWARD]
                + 2 * usage[C.CMD_FORWARD_FORWARD]
                + usage[C.CMD_FORWARD_LEFT]
                + usage[C.CMD_FORWARD_RIGHT],
                C.CMD_LEFT: usage[C.CMD_LEFT]
                + usage[C.CMD_FORWARD_LEFT]
                + 2 * usage[C.CMD_LEFT_LEFT],
                C.CMD_RIGHT: usage[C.CMD_RIGHT]
                + usage[C.CMD_FORWARD_RIGHT]
                + 2 * usage[C.CMD_RIGHT_RIGHT],
            }
        )
        return all(base_usage[name] <= self.__commands.get(name, 0) for name in base_usage)

    def check_commands_p(self, commands: tuple[str, ...]) -> bool:
        self.__validate_command_names(commands)
        if commands[-1] == C.CMD_TURN:
            return False

        stack: list[int] = []
        loop_pairs: list[tuple[int, int]] = []
        for index, name in enumerate(commands):
            if name == C.CMD_LOOP:
                stack.append(index)
            elif name == C.CMD_LOOP_END:
                if not stack:
                    return False
                loop_pairs.append((stack.pop(), index))
        if stack:
            return False

        for start, end in loop_pairs:
            body = commands[start + 1 : end]
            if not body or all(name == C.CMD_TURN for name in body):
                return False
        return True

    def __load_board(self, board: tuple[str, ...]) -> None:
        if not isinstance(board, tuple) or len(board) < 3:
            raise RuntimeError("ボードは3行以上必要です。")
        if any(not isinstance(row, str) for row in board):
            raise RuntimeError("ボードの各行は文字列で指定してください。")
        width = len(board[0])
        if width < 3 or any(len(row) != width for row in board):
            raise RuntimeError("ボードは3×3以上の長方形で指定してください。")

        allowed = {"＃": C.CELL_BLANK, "！": C.CELL_FLAG, "　": C.CELL_OUTSIDE}
        robot: tuple[int, int, int] | None = None
        flags = 0
        initial_board: list[list[int]] = []

        for y, row in enumerate(board):
            cells: list[int] = []
            for x, char in enumerate(row):
                if char in "０１２３４５６７":
                    if robot is not None:
                        raise RuntimeError("ボードにはロボットを1体だけ配置してください。")
                    robot = (x, y, int(char) * 45)
                    cells.append(C.CELL_BLANK)
                elif char == "！":
                    flags += 1
                    cells.append(C.CELL_FLAG)
                elif char in allowed:
                    cells.append(allowed[char])
                else:
                    raise RuntimeError(f"ボードに使用できない文字です ({x}, {y}): {char!r}")
            initial_board.append(cells)

        if robot is None:
            raise RuntimeError("ボードにはロボットを1体だけ配置してください。")
        if flags == 0:
            raise RuntimeError("ボードには旗を1つ以上配置してください。")

        x, y, direction = robot
        self.__initial_board = initial_board
        self.__initial_robot_position = Point(x, y)
        self.__initial_robot_direction = direction
        self.__initial_flags_remaining = flags

    def __reset(self) -> None:
        self.__board = [row.copy() for row in self.__initial_board]
        self.__robot_position = Point(
            self.__initial_robot_position.x, self.__initial_robot_position.y
        )
        self.__robot_direction = self.__initial_robot_direction
        self.__flags_remaining = self.__initial_flags_remaining

    def __execute_commands(self, commands: tuple[Command, ...]) -> None:
        index = 0
        while index < len(commands):
            name, argument = commands[index]
            if name == C.CMD_LOOP_END:
                raise RuntimeError("loop-endに対応するloopがありません。")
            if name != C.CMD_LOOP:
                self.__step((name, argument))
                index += 1
                continue

            end = self.__find_loop_end(commands, index)
            if not isinstance(argument, int):
                raise TypeError(f"loopの回数は整数で指定してください: {argument!r}")
            body = commands[index + 1 : end]
            for _ in range(argument):
                self.__execute_commands(body)
            index = end + 1

    def __find_loop_end(self, commands: tuple[Command, ...], start: int) -> int:
        # 深さを数えて、ネストしたloopを飛ばし対応するloop-endを探す。
        depth = 0
        for index in range(start, len(commands)):
            name = commands[index][0]
            if name == C.CMD_LOOP:
                depth += 1
            elif name == C.CMD_LOOP_END:
                depth -= 1
                if depth == 0:
                    return index
        raise RuntimeError("loopに対応するloop-endがありません。")

    def __step(self, cmd: Command) -> None:
        name, argument = cmd
        if name not in _MOVING_COMMANDS + (
            C.CMD_TURN,
            C.CMD_LOOP,
            C.CMD_LOOP_END,
        ):
            raise RuntimeError(f"未定義のコマンドです: {name!r}")
        if name in (C.CMD_LOOP, C.CMD_LOOP_END):
            raise RuntimeError(f"{name!r}コマンドは単独ステップとして実行できません。")
        if name == C.CMD_TURN:
            if not isinstance(argument, int):
                raise RuntimeError(f"turnの引数は整数で指定してください: {argument!r}")
            self.__robot_direction = argument
            return

        start = (self.__robot_position.x, self.__robot_position.y)
        if name == C.CMD_FORWARD:
            dx, dy = _DIRECTIONS[self.__robot_direction]
            distance = self.__require_distance(argument)
            end = (start[0] + dx * distance, start[1] + dy * distance)
            self.__move(start, end, check_intermediate=True)
        elif name == C.CMD_LEFT:
            dx, dy = _DIRECTIONS[(self.__robot_direction - 90) % 360]
            distance = self.__require_distance(argument)
            end = (start[0] + dx * distance, start[1] + dy * distance)
            self.__move(start, end, check_intermediate=True)
        elif name == C.CMD_RIGHT:
            dx, dy = _DIRECTIONS[(self.__robot_direction + 90) % 360]
            distance = self.__require_distance(argument)
            end = (start[0] + dx * distance, start[1] + dy * distance)
            self.__move(start, end, check_intermediate=True)
        else:
            end = self.__composite_destination(name, argument, start)
            self.__move(start, end, check_intermediate=False)

    def __require_distance(self, argument: int | tuple[int, int] | None) -> int:
        if not isinstance(argument, int):
            raise TypeError(f"移動距離は整数で指定してください: {argument!r}")
        return argument

    def __composite_destination(
        self, name: str, argument: int | tuple[int, int] | None, start: tuple[int, int]
    ) -> tuple[int, int]:
        if name in (C.CMD_FORWARD_FORWARD, C.CMD_LEFT_LEFT, C.CMD_RIGHT_RIGHT):
            distance = self.__require_distance(argument)
            if name == C.CMD_FORWARD_FORWARD:
                direction = self.__robot_direction
            elif name == C.CMD_LEFT_LEFT:
                direction = (self.__robot_direction - 90) % 360
            else:
                direction = (self.__robot_direction + 90) % 360
            dx, dy = _DIRECTIONS[direction]
            return (start[0] + dx * distance, start[1] + dy * distance)

        if not isinstance(argument, tuple) or len(argument) != 2:
            raise RuntimeError(f"複合移動コマンドの引数は2つの距離で指定してください: {argument!r}")
        first, second = argument
        if not isinstance(first, int) or not isinstance(second, int):
            raise TypeError(f"複合移動コマンドの距離は整数で指定してください: {argument!r}")
        forward = _DIRECTIONS[self.__robot_direction]
        if name == C.CMD_FORWARD_LEFT:
            turn = _DIRECTIONS[(self.__robot_direction - 90) % 360]
        else:
            turn = _DIRECTIONS[(self.__robot_direction + 90) % 360]
        return (start[0] + forward[0] * first + turn[0] * second,
                start[1] + forward[1] * first + turn[1] * second)

    def __move(
        self, start: tuple[int, int], end: tuple[int, int], *, check_intermediate: bool
    ) -> None:
        x, y = end
        height = len(self.__board)
        width = len(self.__board[0])
        if not (0 <= x < width and 0 <= y < height):
            raise UserOutOfBoardError(f"ボードの範囲外へ移動しました: ({x}, {y})")
        if self.__board[y][x] == C.CELL_OUTSIDE:
            raise UserCellOutsideError(f"移動先がボード外のセルです: ({x}, {y})")

        path = list(_cells_crossed(start, end))
        if check_intermediate:
            path = path[:-1]
        for path_x, path_y in path:
            if self.__board[path_y][path_x] == C.CELL_OUTSIDE:
                raise UserSteppedOutsideError(
                    f"移動経路にボード外のセルがあります: ({path_x}, {path_y})"
                )

        self.__robot_position = Point(x, y)
        if self.__board[y][x] == C.CELL_FLAG:
            self.__board[y][x] = C.CELL_BLANK
            self.__flags_remaining -= 1

    def __validate_command_names(self, commands: tuple[str, ...]) -> None:
        if not isinstance(commands, tuple) or not commands:
            raise RuntimeError("コマンドを1件以上指定してください。")
        for name in commands:
            if name not in self.__commands:
                raise RuntimeError(f"使用可能なコマンドではありません: {name!r}")


def _cells_crossed(
    start: tuple[int, int], end: tuple[int, int]
) -> list[tuple[int, int]]:
    x, y = start
    dx, dy = end[0] - x, end[1] - y
    step_x = (dx > 0) - (dx < 0)
    step_y = (dy > 0) - (dy < 0)
    abs_dx, abs_dy = abs(dx), abs(dy)
    max_x = Fraction(1, 2 * abs_dx) if abs_dx else None
    max_y = Fraction(1, 2 * abs_dy) if abs_dy else None
    delta_x = Fraction(1, abs_dx) if abs_dx else None
    delta_y = Fraction(1, abs_dy) if abs_dy else None
    cells: list[tuple[int, int]] = []

    while (x, y) != end:
        if max_y is None or (max_x is not None and max_x < max_y):
            x += step_x
            max_x += delta_x
        elif max_x is None or max_y < max_x:
            y += step_y
            max_y += delta_y
        else:
            # 角を同時に横切る場合、角で接するだけのセルは通過セルに含めない。
            x += step_x
            y += step_y
            max_x += delta_x
            max_y += delta_y
        cells.append((x, y))
    return cells
