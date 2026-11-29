// 実装は packages/schedule-gantt-shared/src/useScheduleGridGeometry.ts へ移動した（単位3、
// publish_viewer/ と共有するため。CODING_RULES.md「置き場所ルール」）。既存の呼び出し元の
// importを書き換えずに済ませるための再エクスポートのみ（このファイル自体に処理は無い）。
export { useScheduleGridGeometry } from 'schedule-gantt-shared'
