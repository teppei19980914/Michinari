"""duration（分→時間の表示用換算）のテスト。

仕様書6.3「時間の単位と表示規則」のとおり、小数第2位以下は切り捨てる
（四捨五入しない）ことを検証する。
"""

import pytest

from app.services import duration


@pytest.mark.parametrize(
    "minutes, expected",
    [
        (0, 0.0),
        (50, 0.8),  # 50/60 = 0.8333... → 四捨五入なら0.8、切り捨ても0.8（区別がつく例は次項）
        (60, 1.0),
        (119, 1.9),  # 119/60 = 1.9833... 四捨五入なら2.0になるが切り捨てで1.9
        (42, 0.7),  # 42/60 = 0.7 ちょうど
        (41, 0.6),  # 41/60 = 0.6833... 四捨五入なら0.7になるが切り捨てで0.6
    ],
)
def test_to_display_hours_truncates(minutes, expected):
    assert duration.to_display_hours(minutes) == expected
