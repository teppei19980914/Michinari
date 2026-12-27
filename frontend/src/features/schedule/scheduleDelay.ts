// 実装は packages/schedule-gantt-shared/src/scheduleDelay.ts へ移動した（開発Todo_Web版
// 問題集・ガント充実_v1.0 D-11、publish_viewer/ と共有するため。CODING_RULES.md「置き場所
// ルール」）。既存の呼び出し元のimportを書き換えずに済ませるための再エクスポートのみ
// （このファイル自体に処理は無い、dateRange.tsと同じ前例）。
export {
  computeDelayInfo,
  computeDelayDays,
  isDelayed,
  type ScheduleDelayInput,
  type ScheduleDelayKind,
  type ScheduleDelayInfo,
} from 'schedule-gantt-shared'
