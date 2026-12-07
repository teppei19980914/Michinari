import { useMemo } from 'react'
import { useQuery } from '@tanstack/react-query'
import { getHolidayCoverage } from '../../api/resources'
import { QUERY_KEYS } from '../../constants/queryKeys'
import { computeDisplayRange } from './scheduleGanttGeometry'
import { ganttRelevantSignature, toGanttItems } from './scheduleGanttItemAdapter'
import type { ScheduleDraftItem } from './scheduleDraftTypes'

/**
 * スケジュールタブが使う祝日情報（D-45）。表示期間（全行の予定・実績と本日を含む日数）に
 * 対して`GET /holidays`を呼び、個別の祝日の集合と収録範囲（年）を返す。`ScheduleTab`から
 * 分離（複雑度対策）。
 */
export function useScheduleHolidays(items: ScheduleDraftItem[], today: string | null, enabled: boolean) {
  const ganttRelevantKey = ganttRelevantSignature(items)
  const range = useMemo(() => {
    return computeDisplayRange(toGanttItems(items), today ?? '1970-01-01')
    // eslint-disable-next-line react-hooks/exhaustive-deps -- ganttRelevantKeyが実質的な依存値
  }, [ganttRelevantKey, today])

  const holidayQuery = useQuery({
    queryKey: QUERY_KEYS.holidayCoverage(range.startIso, range.endIso),
    queryFn: () => getHolidayCoverage(range.startIso, range.endIso),
    enabled,
  })

  const holidayData = holidayQuery.data?.holidays
  const holidayIsoDates = useMemo(
    () => new Set((holidayData ?? []).map((h) => h.holiday_date)),
    [holidayData],
  )

  return {
    holidayIsoDates,
    holidayYearFrom: holidayQuery.data?.year_from ?? null,
    holidayYearTo: holidayQuery.data?.year_to ?? null,
  }
}
