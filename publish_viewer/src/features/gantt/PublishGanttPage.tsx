import { useMemo, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { computeLabelColumnWidthRem, useScheduleGridGeometry, useViewportWidthRem } from 'schedule-gantt-shared'
import { getGanttSnapshot } from '../../api/view'
import { getToday } from '../../api/today'
import { LoadingState } from '../../components/LoadingState'
import { ErrorState } from '../../components/ErrorState'
import { ROUTES } from '../../constants/routes'
import { t } from '../../locales/t'
import { PublishGanttChart } from './PublishGanttChart'
import { PublishGanttTable } from './PublishGanttTable'
import { GanttZoomControl, GANTT_ZOOM_DEFAULT } from './GanttZoomControl'
import { toScheduleGanttItems } from './ganttItemMapping'

//: ラベル列幅の下限。短い項目名のうちはローカル版の既定値と揃え、見た目の密度を保つ
//: （元はこの値のまま固定だったが、長い項目名が見切れる利用者指摘を受けて下限に変更し、
//: `computeLabelColumnWidthRem`で実際の項目名に応じて動的に広げるようにした）。
const LABEL_COLUMN_WIDTH_MIN_REM = 8
const LABEL_COLUMN_WIDTH_MAX_REM = 20
// ローカル版の既定値（backend/app/init/seed_data.py の app_setting
// schedule.gantt_day_width_min_rem/max_rem）と同じ値にして、見た目の密度を揃える。
// 公開ビューアには設定画面が無く、利用者ごとの変更はできない（D-06、閲覧専用）。
const DAY_WIDTH_MIN_REM = 1.75
const DAY_WIDTH_MAX_REM = 4.5
/** データ未取得時（ローディング中）の計算用フォールバック値。実際には描画されない
 * （フックはReactのルール上、早期returnより前で常に呼ぶ必要があるため便宜上渡す）。 */
const FALLBACK_TODAY_ISO = '1970-01-01'

/** ガント閲覧画面（単位3、D-06 閲覧専用）。土日祝の色分け・帯の位置計算は
 * `schedule-gantt-shared`（既存ロジックの再利用、D-05）。祝日の個別日付は公開時に
 * スナップショットへ同梱された一覧（`snapshot.holidays`）を使う。 */
export function PublishGanttPage() {
  const { snapshotId } = useParams<{ snapshotId: string }>()
  const viewportWidthRem = useViewportWidthRem()
  const [zoomLevel, setZoomLevel] = useState(GANTT_ZOOM_DEFAULT)
  const [showTable, setShowTable] = useState(false)
  const snapshotQuery = useQuery({
    queryKey: ['gantt-detail', snapshotId],
    queryFn: () => getGanttSnapshot(snapshotId ?? ''),
  })
  const todayQuery = useQuery({ queryKey: ['today'], queryFn: getToday })

  const snapshot = snapshotQuery.data
  const today = todayQuery.data?.logical_date ?? FALLBACK_TODAY_ISO
  const holidayIsoDates = new Set(snapshot?.holidays ?? [])
  const items = toScheduleGanttItems(snapshot?.items ?? [])
  const itemTitles = snapshot?.items.map((item) => item.title) ?? []
  const titlesKey = itemTitles.join('\n')
  const labelColumnOptions = { minRem: LABEL_COLUMN_WIDTH_MIN_REM, maxRem: LABEL_COLUMN_WIDTH_MAX_REM }
  // eslint-disable-next-line react-hooks/exhaustive-deps -- titlesKeyが実質的な依存値（項目名のみ）
  const labelColumnWidthRem = useMemo(() => computeLabelColumnWidthRem(itemTitles, labelColumnOptions), [titlesKey])
  // フックはReactのルール上、早期returnより前で常に同じ順序で呼ぶ必要がある（oxlint
  // react/rules-of-hooks）。データ未取得時はitems=[]のため計算結果は使われない。
  // ズーム（D-12）は1日あたりの幅の下限・上限に倍率を掛けるだけで実現する（データの
  // 追加・再取得は発生しない、表示のみの変更）。
  const geometry = useScheduleGridGeometry(
    items,
    today,
    DAY_WIDTH_MIN_REM * zoomLevel,
    DAY_WIDTH_MAX_REM * zoomLevel,
    holidayIsoDates,
    viewportWidthRem,
    labelColumnWidthRem,
  )

  const backLink = (
    <Link to={ROUTES.list()} className="text-sm text-accent underline">
      {t('gantt.backLink')}
    </Link>
  )

  if (snapshotQuery.isError) {
    return (
      <div className="flex flex-col gap-4">
        {backLink}
        <ErrorState error={snapshotQuery.error} onRetry={() => snapshotQuery.refetch()} />
      </div>
    )
  }
  if (todayQuery.isError) {
    return (
      <div className="flex flex-col gap-4">
        {backLink}
        <ErrorState error={todayQuery.error} onRetry={() => todayQuery.refetch()} />
      </div>
    )
  }
  if (!snapshot) {
    return (
      <div className="flex flex-col gap-4">
        {backLink}
        <LoadingState />
      </div>
    )
  }

  return (
    <div className="flex flex-col gap-4">
      {backLink}
      <h1 className="text-lg font-semibold text-text-primary">{snapshot.goal_name}</h1>
      {snapshot.items.length === 0 ? (
        <p className="text-sm text-text-muted">{t('gantt.emptyItems')}</p>
      ) : (
        <>
          <div className="flex flex-wrap items-center gap-4">
            <GanttZoomControl value={zoomLevel} onChange={setZoomLevel} />
            <label className="flex items-center gap-2 text-sm text-text-secondary">
              <input
                type="checkbox"
                checked={showTable}
                onChange={(e) => setShowTable(e.target.checked)}
              />
              {t('gantt.showTableLabel')}
            </label>
          </div>
          <PublishGanttChart
            snapshotItems={snapshot.items}
            items={items}
            range={geometry.range}
            dayWidthRem={geometry.dayWidthRem}
            ganttWidthRem={geometry.ganttWidthRem}
            dayTypeRuns={geometry.dayTypeRuns}
            todayLineLeftRem={geometry.todayLineLeftRem}
            today={today}
            labelColumnWidthRem={labelColumnWidthRem}
            holidayIsoDates={holidayIsoDates}
          />
          {showTable && <PublishGanttTable items={snapshot.items} />}
        </>
      )}
    </div>
  )
}
