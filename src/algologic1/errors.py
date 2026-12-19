class UserOutOfBoardError(Exception):
    """移動先がボードの範囲外に出た場合に送出する。"""


class UserCellOutsideError(Exception):
    """移動先のセルがボード外領域の場合に送出する。"""


class UserSteppedOutsideError(Exception):
    """移動途中にボード外領域を通過した場合に送出する。"""
