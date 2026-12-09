import { describe, expect, it, vi } from 'vitest'
import { buildFieldChangeHandler } from './scheduleFieldChangeHandler'

describe('buildFieldChangeHandler', () => {
  it('editor.updateItemへitemKeyと変更したフィールドだけの差分を渡す', () => {
    const updateItem = vi.fn()
    const onFieldChange = buildFieldChangeHandler({ updateItem })
    onFieldChange('id:1', 'title', '新しい作業項目')
    expect(updateItem).toHaveBeenCalledWith('id:1', { title: '新しい作業項目' })
  })
})
