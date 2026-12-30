/** 日種別の既定設定（DayTypeDefaultsCard.tsx）の選択肢。
 *
 * コンポーネントと同じファイルに置くと Fast Refresh が効かなくなるため
 * （oxlint react/only-export-components）、値だけをこのファイルへ分ける。 */

/** 0=月 始まりの曜日番号（`resources.weekdays.*` のキーに対応）。 */
export const WEEKDAYS = [0, 1, 2, 3, 4, 5, 6] as const
