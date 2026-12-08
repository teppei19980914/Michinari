import { useState } from 'react'

/** ガントパネルの表示・非表示（チェックボックス、D-02改訂）と「今日へ」のスクロール信号を
 * まとめた状態。`ScheduleTab`を1関数100行以内に収めるための分離
 * （CODING_RULES.md「保守性（複雑度）」）。 */
export function useScheduleGanttDisplayState() {
  const [showGantt, setShowGantt] = useState(true)
  const [goToTodaySignal, setGoToTodaySignal] = useState(0)
  return {
    showGantt,
    goToTodaySignal,
    onToggleShowGantt: setShowGantt,
    onGoToToday: () => setGoToTodaySignal((signal) => signal + 1),
  }
}
