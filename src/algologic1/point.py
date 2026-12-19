class Point:
    __slots__ = ("__x", "__y")

    def __init__(self, x: int, y: int) -> None:
        self.__x = x
        self.__y = y

    @property
    def x(self) -> int:
        return self.__x

    @property
    def y(self) -> int:
        return self.__y

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Point):
            return NotImplemented
        return self.__x == other.__x and self.__y == other.__y

    def __repr__(self) -> str:
        return f"Point(x={self.__x}, y={self.__y})"
