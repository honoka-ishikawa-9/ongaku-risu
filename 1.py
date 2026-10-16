"""
测试环境：Python 3.15 + attrs >= 23.2.0
验证：slotted 类中 cached_property 的缓存与刷新
"""

from functools import cached_property
import attrs

# 全局计数器，用于观察计算函数的调用次数
_compute_count = {}


def _track(name):
    """辅助函数：记录并打印计算次数"""
    _compute_count[name] = _compute_count.get(name, 0) + 1
    print(f"  [compute] {name} 第 {_compute_count[name]} 次调用")
    return _compute_count[name]


@attrs.define(slots=True)
class TrackInfo:
    # 两个“源”字段，用于模拟底层数据
    track_id: int
    source_path: str

    @cached_property
    def cover_path(self) -> str:
        """依赖 source_path 的派生属性"""
        _track("cover_path")
        return f"{self.source_path}/cover.jpg"

    @cached_property
    def track_paths(self) -> list[str]:
        """另一个派生属性"""
        _track("track_paths")
        return [f"{self.source_path}/track_{i}.mp3" for i in range(3)]

    @cached_property
    def metadata_state(self) -> dict:
        """更复杂的派生属性"""
        _track("metadata_state")
        return {"id": self.track_id, "valid": self.track_id > 0}

    def clear_cache(self) -> None:
        """
        清除所有 cached_property 的缓存。

        原理：attrs 将缓存值写入了 __slots__ 对应的槽位中，
        直接 delattr 即可删除该槽位的值，下次访问时重新计算。
        """
        # 方式一：显式列出所有缓存属性名（推荐，清晰可控）
        for name in ("cover_path", "track_paths", "metadata_state"):
            try:
                delattr(self, name)
            except AttributeError:
                pass  # 该属性尚未被访问过，无缓存，忽略

        # 方式二（可选）：如果属性名很多且不想手动维护，
        # 可以遍历 __mro__ 查找实例上真实存在的槽位。
        # 但注意：attrs 处理后类属性不再是 cached_property 对象，
        # 所以不能用 isinstance(v, cached_property) 判断。
        # 下面是一种基于“尝试删除”的通用写法：
        #
        # for base in self.__mro__:
        #     for name in getattr(base, "__attrs_cached_properties__", []):
        #         try:
        #             delattr(self, name)
        #         except AttributeError:
        #             pass


# ============================================================
# 测试
# ============================================================
def main():
    print("=" * 50)
    print("1. 验证缓存是否有效")
    print("=" * 50)

    obj = TrackInfo(track_id=42, source_path="/music/album")

    # 第一次访问 -> 触发计算
    v1 = obj.cover_path
    assert v1 == "/music/album/cover.jpg"
    assert _compute_count["cover_path"] == 1, "第一次应触发计算"

    # 第二次访问 -> 应命中缓存，不触发计算
    v2 = obj.cover_path
    assert v2 == v1
    assert _compute_count["cover_path"] == 1, "第二次不应触发计算"
    print("  ✓ 缓存生效：第二次访问未触发计算")

    print()
    print("=" * 50)
    print("2. 验证刷新缓存是否有效")
    print("=" * 50)

    # 修改源数据（注意：slotted 类直接赋值即可）
    obj.source_path = "/music/new_album"

    # 刷新缓存
    obj.clear_cache()
    print("  已调用 clear_cache()")

    # 再次访问 -> 应重新计算，且使用新的 source_path
    v3 = obj.cover_path
    assert v3 == "/music/new_album/cover.jpg", f"期望新路径，实际 {v3}"
    assert _compute_count["cover_path"] == 2, "刷新后应重新计算"
    print(f"  ✓ 刷新生效：新值 = {v3}，计算次数 = {_compute_count['cover_path']}")

    print()
    print("=" * 50)
    print("3. 验证其他缓存属性也正常")
    print("=" * 50)

    # 访问其他缓存属性
    _ = obj.track_paths
    _ = obj.metadata_state
    print(f"  track_paths 计算次数: {_compute_count['track_paths']}")
    print(f"  metadata_state 计算次数: {_compute_count['metadata_state']}")

    # 刷新所有
    obj.clear_cache()

    # 全部重新计算
    _ = obj.cover_path
    _ = obj.track_paths
    _ = obj.metadata_state
    print(f"  刷新后 cover_path 计算次数: {_compute_count['cover_path']}")
    print(f"  刷新后 track_paths 计算次数: {_compute_count['track_paths']}")
    print(f"  刷新后 metadata_state 计算次数: {_compute_count['metadata_state']}")

    print()
    print("=" * 50)
    print("全部测试通过 ✓")
    print("=" * 50)


if __name__ == "__main__":
    main()