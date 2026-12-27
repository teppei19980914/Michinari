/** 資格ウィザードのテストで繰り返し使う`PassingScoreFormState`の既定値（CODING_RULES.md
 * ①DRYの原則）。examWizard配下の複数テストファイルがそれぞれ同じ形のリテラルを
 * 書いていたため、ここへ集約する。 */
import type { PassingScoreFormState } from '../passingScore'

export const PERCENT_60: PassingScoreFormState = {
  type: 'PERCENTAGE',
  percentValue: '60',
  rawScoreValue: '',
  rawMaxValue: '',
}
