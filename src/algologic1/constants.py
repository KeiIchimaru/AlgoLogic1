from typing import Final


class AlgoLogic1Constant:
    CELL_BLANK: Final[int] = 0
    CELL_FLAG: Final[int] = 1
    CELL_OUTSIDE: Final[int] = -1

    CMD_FORWARD: Final[str] = "forward"
    CMD_LEFT: Final[str] = "left"
    CMD_RIGHT: Final[str] = "right"
    CMD_TURN: Final[str] = "turn"
    CMD_LOOP: Final[str] = "loop"
    CMD_LOOP_END: Final[str] = "loop-end"

    CMD_FORWARD_FORWARD: Final[str] = "forward-forward"
    CMD_FORWARD_LEFT: Final[str] = "forward-left"
    CMD_FORWARD_RIGHT: Final[str] = "forward-right"
    CMD_LEFT_LEFT: Final[str] = "left-left"
    CMD_RIGHT_RIGHT: Final[str] = "right-right"

    ARG_N: Final[tuple[int, ...]] = (1, 2, 3, 4, 8)
    ARG_NN: Final[tuple[int, ...]] = (5, 6, 7, 9, 10, 11, 12, 16)
    ARG_L: Final[tuple[int, ...]] = (2, 3, 4, 8)
    ARG_T: Final[tuple[int, ...]] = (0, 45, 90, 135, 180, 225, 270, 315)
