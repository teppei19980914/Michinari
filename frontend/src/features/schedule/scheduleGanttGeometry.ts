// 実装は packages/schedule-gantt-shared/src/scheduleGanttGeometry.ts へ移動した（単位3、
// publish_viewer/ と共有するため。CODING_RULES.md「置き場所ルール」）。既存の呼び出し元の
// importを書き換えずに済ませるための再エクスポートのみ（このファイル自体に処理は無い）。
export type { BandRem, DateRangeIso, DayTypeRun, ScheduleGanttItemInput } from 'schedule-gantt-shared'
export {
  computeActualBandRange,
  computeBandRem,
  computeDayTypeRuns,
  computeDayWidthRem,
  computeDelayMarkLeftRem,
  computeDisplayRange,
  computeInitialScrollLeftRem,
  computeTodayLineLeftRem,
  countDaysInclusive,
} from 'schedule-gantt-shared'
