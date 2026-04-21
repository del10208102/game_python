"""字典形态 Boss 弹的对象池：与 patterns._append_bullet 配合。"""


class EnemyBulletObjectPool:
    def __init__(self, size: int = 1200) -> None:
        self._free: list[dict] = [{} for _ in range(size)]
        self._lock = False

    def acquire(self) -> dict:
        if self._free:
            return self._free.pop()
        return {}

    def release(self, bullet: dict) -> None:
        bullet.clear()
        self._free.append(bullet)
