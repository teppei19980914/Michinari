"""API経由で時間枠（ResourceSlot）を用意するためのテスト共通処理。

読書目標（READING）はリソース配分（R-64）の対象として時間枠を使う。各テストファイルへ
同じ登録手順を書き写すのを避けるためここへ集約する（CLAUDE.md DRYの原則）。

資格試験目標（EXAM）向けの配分ヘルパー（旧 allocate/slot_minutes_payload）は、2026-12の
スロット配分撤廃でEXAMが配分を持てなくなったため削除した。
"""

#: 既定で作る時間枠（全曜日・机上・2時間）。個々のテストが枠の形に依存しない場合に使う。
_DEFAULT_SLOT = {
    "name": "テスト用時間枠",
    "start_time": "20:00:00",
    "end_time": "22:00:00",
    "environment": "PC",
    "weekdays": [0, 1, 2, 3, 4, 5, 6],
}


def create_slot(client, **overrides) -> dict:
    """時間枠を1件登録する。"""
    payload = {**_DEFAULT_SLOT, **overrides}
    response = client.post("/api/v1/resources/slots", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def ensure_slot(client, **overrides) -> dict:
    """時間枠が1件も無ければ登録し、既にあれば先頭を返す。"""
    existing = client.get("/api/v1/resources/slots").json()
    if existing and not overrides:
        return existing[0]
    return create_slot(client, **overrides)
