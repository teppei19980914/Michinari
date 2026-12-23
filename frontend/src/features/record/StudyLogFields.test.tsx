/** 実績入力欄（SC-06 日次報告・SC-07 進捗のみ登録で共用）の見え方と、入力が呼び出し元へ
 * どう伝わるかを固定する回帰テスト（Phase 36）。
 *
 * 1関数100行の上限（CODING_RULES.md「保守性（複雑度）」）への対応で教材カードを切り出す
 * にあたり、先に現状の振る舞いを固定しておくための安全網である。
 *
 * この部品は品質指標の方式で入力欄の形が3通りに変わり、複数目標の教材が1つの一覧に
 * 混ざる。取り違えても「何かの入力欄が並んでいる」状態になり、画面を見ても気づけない。
 *
 * 判定そのものは qualityInput.test.ts・groupByGoal.test.ts が担うため、ここでは
 * 「画面に何が出るか」「どの教材の変更として通知されるか」に絞る。
 *
 * 投下時間は2026-12（開発Todo_資格目標スロット撤廃_v1.0）より教材ごとの単一入力欄
 * （minutes）となり、時間枠別の内訳はREADING専用として残る（SlotMinutesFields.test.tsx等）。
 * 分量・周回の入力欄は教材分量廃止（開発Todo_資格試験教材分量廃止・スケジュール統合_v1.0
 * D-04）により撤廃した。 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithProviders } from '../../test/renderWithProviders'
import { t } from '../../locales/t'
import type { ActiveExamMaterial } from '../../api/goals'
import type { StudyLogFormValue } from './studyLogForm'
import { StudyLogFields } from './StudyLogFields'

const GOAL_A = { id: 1, name: '目標A' }
const GOAL_B = { id: 2, name: '目標B' }
const MATERIAL_A_ID = 11
const MATERIAL_B_ID = 12

function makeExamMaterial(overrides: Partial<ActiveExamMaterial> = {}): ActiveExamMaterial {
  return {
    material_id: MATERIAL_A_ID,
    material_name: '教材A',
    quality_metric_type: 'NONE',
    goal_id: GOAL_A.id,
    goal_name: GOAL_A.name,
    ...overrides,
  }
}

function makeValue(overrides: Partial<StudyLogFormValue> = {}): StudyLogFormValue {
  return { minutes: '', qualityValue: '', ...overrides }
}

const onChangeField = vi.fn()

function renderFields({
  examMaterials = [makeExamMaterial()],
  values = { [MATERIAL_A_ID]: makeValue() } as Record<number, StudyLogFormValue>,
  showMinutesOptionalNotice = false,
} = {}) {
  return renderWithProviders(
    <StudyLogFields
      examMaterials={examMaterials}
      values={values}
      onChangeField={onChangeField}
      showMinutesOptionalNotice={showMinutesOptionalNotice}
    />,
  )
}

const minutesInput = () => screen.getByLabelText(t('dailyReport.studyLog.minutesLabel'))

beforeEach(() => {
  vi.clearAllMocks()
})

afterEach(() => {
  cleanup()
})

describe('StudyLogFields', () => {
  it('tells the user there is nothing to record when no material is due', () => {
    renderFields({ examMaterials: [] })
    expect(screen.getByText(t('dailyReport.studyLog.empty'))).toBeTruthy()
  })

  it('shows the material name', () => {
    renderFields()
    expect(screen.getByText('教材A')).toBeTruthy()
  })

  it('skips a material that has no form value yet', () => {
    // 値が未初期化の教材を描画すると入力欄が非制御になるため、カードごと出さない。
    renderFields({ values: {} })
    expect(screen.queryByText('教材A')).toBe(null)
  })

  it('reports the typed minutes for the material it belongs to', async () => {
    const user = userEvent.setup()
    renderFields()
    await user.type(minutesInput(), '4')
    expect(onChangeField).toHaveBeenCalledWith(MATERIAL_A_ID, 'minutes', '4')
  })

  it('hides the quality input when the material has no quality metric', () => {
    renderFields()
    expect(
      screen.queryByLabelText(t('dailyReport.studyLog.qualityShortLabel.PERCENT')),
    ).toBe(null)
    expect(
      screen.queryByLabelText(t('dailyReport.studyLog.qualityShortLabel.SUBJECTIVE_SCALE')),
    ).toBe(null)
  })

  it('offers a percentage input for an objective quality metric', async () => {
    const user = userEvent.setup()
    renderFields({ examMaterials: [makeExamMaterial({ quality_metric_type: 'OBJECTIVE' })] })
    const input = screen.getByLabelText(t('dailyReport.studyLog.qualityShortLabel.PERCENT'))
    expect(input.getAttribute('type')).toBe('number')
    expect(input.getAttribute('max')).toBe('100')
    await user.type(input, '8')
    expect(onChangeField).toHaveBeenCalledWith(MATERIAL_A_ID, 'qualityValue', '8')
  })

  it('offers the five-step scale for a subjective quality metric', async () => {
    const user = userEvent.setup()
    renderFields({ examMaterials: [makeExamMaterial({ quality_metric_type: 'SUBJECTIVE' })] })
    const select = screen.getByLabelText(
      t('dailyReport.studyLog.qualityShortLabel.SUBJECTIVE_SCALE'),
    )
    // 未選択の選択肢＋1〜5の5段階。
    expect(within(select).getAllByRole('option').length).toBe(6)
    expect(within(select).getByText(t('dailyReport.studyLog.qualityUnselected'))).toBeTruthy()
    await user.selectOptions(select, '4')
    expect(onChangeField).toHaveBeenCalledWith(MATERIAL_A_ID, 'qualityValue', '4')
  })

  it('does not head the list with a goal name while every material shares one goal', () => {
    renderFields()
    expect(screen.queryByRole('heading', { name: GOAL_A.name })).toBe(null)
  })

  it('heads each group with its goal name once two goals are mixed', () => {
    renderFields({
      examMaterials: [
        makeExamMaterial(),
        makeExamMaterial({
          material_id: MATERIAL_B_ID,
          material_name: '教材B',
          goal_id: GOAL_B.id,
          goal_name: GOAL_B.name,
        }),
      ],
      values: { [MATERIAL_A_ID]: makeValue(), [MATERIAL_B_ID]: makeValue() },
    })
    expect(screen.getByRole('heading', { name: GOAL_A.name })).toBeTruthy()
    expect(screen.getByRole('heading', { name: GOAL_B.name })).toBeTruthy()
  })

  it('reports the change against the material the input belongs to when goals are mixed', async () => {
    const user = userEvent.setup()
    renderFields({
      examMaterials: [
        makeExamMaterial(),
        makeExamMaterial({
          material_id: MATERIAL_B_ID,
          material_name: '教材B',
          goal_id: GOAL_B.id,
          goal_name: GOAL_B.name,
        }),
      ],
      values: { [MATERIAL_A_ID]: makeValue(), [MATERIAL_B_ID]: makeValue() },
    })
    const minutesInputs = screen.getAllByLabelText(t('dailyReport.studyLog.minutesLabel'))
    await user.type(minutesInputs[1], '3')
    expect(onChangeField).toHaveBeenCalledWith(MATERIAL_B_ID, 'minutes', '3')
  })

  it('notes that the minutes are optional only when the caller asks for it', () => {
    // SC-07（進捗のみ登録）専用の案内。SC-06 では出さない。
    renderFields()
    expect(screen.queryByText(t('progressOnly.minutesOptionalNotice'))).toBe(null)
    cleanup()
    renderFields({ showMinutesOptionalNotice: true })
    expect(screen.getByText(t('progressOnly.minutesOptionalNotice'))).toBeTruthy()
  })
})
