import { useState } from 'react'
import { t } from '../../locales/t'
import { Card } from '../../components/Card'
import { Button } from '../../components/Button'
import { Input } from '../../components/Input'
import type { RecapThemeSummary } from '../../api/recap'

type RecapThemeEditCardProps = {
  themeName: string
  mergeCandidates: RecapThemeSummary[]
  isSaving: boolean
  onRename: (name: string) => void
  onMerge: (targetThemeId: number) => void
  onRebuild: () => void
  //: 今日の復習は資格試験目標に限るため、読書目標ではクイズ作成UIを出さない
  //: （仕様変更2026-12-03）。
  canGenerateQuiz: boolean
  quizQuestionCount: number
  isGeneratingQuiz: boolean
  onGenerateQuiz: () => void
}

/** テーマの改名・統合・再構築・復習クイズの作成（仕様書6.1.3・6.1.6）。統合・再構築・
 * クイズの作り直しは確認を挟む（統合元の削除、未出題クイズの削除を伴うため）。 */
export function RecapThemeEditCard({
  themeName,
  mergeCandidates,
  isSaving,
  onRename,
  onMerge,
  onRebuild,
  canGenerateQuiz,
  quizQuestionCount,
  isGeneratingQuiz,
  onGenerateQuiz,
}: RecapThemeEditCardProps) {
  const [nameDraft, setNameDraft] = useState<string | null>(null)
  const [mergeTargetId, setMergeTargetId] = useState<number | ''>('')
  const currentName = nameDraft ?? themeName

  return (
    <Card className="flex flex-col gap-3">
      <label className="flex flex-col gap-1 text-sm text-text-secondary">
        {t('recapTheme.renameLabel')}
        <div className="flex gap-2">
          <Input
            value={currentName}
            onChange={(e) => setNameDraft(e.target.value)}
            className="flex-1"
          />
          <Button
            disabled={isSaving || currentName.trim() === '' || currentName === themeName}
            onClick={() => {
              onRename(currentName)
              setNameDraft(null)
            }}
          >
            {t('recapTheme.renameButton')}
          </Button>
        </div>
      </label>
      <label className="flex flex-col gap-1 text-sm text-text-secondary">
        {t('recapTheme.mergeLabel')}
        <div className="flex gap-2">
          <select
            className="flex-1 rounded-md border border-border-strong p-2 text-sm"
            value={mergeTargetId}
            onChange={(e) => setMergeTargetId(e.target.value === '' ? '' : Number(e.target.value))}
          >
            <option value="">{t('recapTheme.mergePlaceholder')}</option>
            {mergeCandidates.map((item) => (
              <option key={item.id} value={item.id}>
                {item.name}
              </option>
            ))}
          </select>
          <Button
            variant="secondary"
            disabled={isSaving || mergeTargetId === ''}
            onClick={() => {
              if (mergeTargetId !== '' && window.confirm(t('recapTheme.mergeConfirm'))) {
                onMerge(mergeTargetId)
              }
            }}
          >
            {t('recapTheme.mergeButton')}
          </Button>
        </div>
      </label>
      <div className="flex justify-end gap-2">
        <Button
          variant="secondary"
          disabled={isSaving}
          onClick={() => {
            if (window.confirm(t('recapTheme.rebuildConfirm'))) {
              onRebuild()
            }
          }}
        >
          {t('recapTheme.rebuildButton')}
        </Button>
        {canGenerateQuiz && (
          <Button
            variant="secondary"
            disabled={isSaving || isGeneratingQuiz}
            onClick={() => {
              if (
                quizQuestionCount === 0 ||
                window.confirm(t('recapTheme.quizRegenerateConfirm'))
              ) {
                onGenerateQuiz()
              }
            }}
          >
            {quizQuestionCount === 0
              ? t('recapTheme.quizGenerateButton')
              : t('recapTheme.quizRegenerateButton')}
          </Button>
        )}
      </div>
    </Card>
  )
}
