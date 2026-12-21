# CallPanel.tsx

@trtc/calls-uikit-react@4.6.0 · 按[开发环境隔离](../../../playbooks/dev-only.md)加载，仅在明确选择 quick-test 后使用，按需删去未选择的按钮，采用宿主表单和按钮样式，不作为官方 Demo 或业务默认界面，本地模式必须保留常驻警告，正式业务接入不复制调试面板。将[双语文案和操作列表](../quick-test.ts)与 call.ts 放在同一目录。仅保留所需 actions 条目，保留两种语言的警告。没有设计系统时将[调试样式](../quick-test.css)复制到同级并保留样式导入。使用宿主组件时移除该导入。根组件已有挂载时省略重复部分。

```tsx
import './quick-test.css'
import { accountLabel, actions, hasGroup, copy, type Message } from './quick-test'
import { useState } from 'react'
import { TUICallKit } from '@trtc/calls-uikit-react'
import { login, logout, dial, RecipientError, type Identity } from './call'

export default function CallPanel({ getIdentity }: { getIdentity: () => Promise<Identity> }) {
  const [lang, setLang] = useState<'en' | 'zh'>('en')
  const t = copy[lang]
  const [me, setMe] = useState('')
  const [ids, setIds] = useState('')
  const [message, setMessage] = useState<Message>('')
  const [pending, setPending] = useState(false)
  async function run(task: () => Promise<void>) {
    if (pending) return
    setPending(true)
    setMessage('')
    try { await task() }
    catch (error) { setMessage(error instanceof RecipientError ? error.code : 'failed') }
    finally { setPending(false) }
  }
  async function toggle() {
    if (me) { await logout(); setMe(''); return }
    const identity = await getIdentity()
    await login(identity)
    setMe(identity.userID)
  }
  return <>
    <TUICallKit style={{ position: 'fixed', inset: 0, margin: 'auto', width: '100%', maxWidth: 950, height: '100%', zIndex: 1000 }} />
    <section className="trtc-quick-test" lang={lang}>
      <div className="test-heading">
        <h2>{t.title}</h2>
        <label className="trtc-language" lang="en">
          <span aria-hidden="true">Language</span>
          <select aria-label="Language" value={lang} onChange={e => setLang(e.currentTarget.value === 'zh' ? 'zh' : 'en')}>
            <option value="en" lang="en">English</option>
            <option value="zh" lang="zh">中文</option>
          </select>
        </label>
      </div>
      <p role="note" data-call-test-warning="true">{t.warning}</p>
      <fieldset disabled={pending}>
        <div className="test-account">
          {me && <div><strong>{accountLabel(me, t)}</strong><small>ID: <bdi>{me}</bdi></small></div>}
          <button type="button" onClick={() => run(toggle)}>{me ? t.logout : t.login}</button>
        </div>
        {me && <>
          <p>{hasGroup ? t.hint : t.singleHint}</p>
          <input aria-label={t.label} value={ids} onChange={e => setIds(e.target.value)} placeholder={hasGroup ? t.placeholder : t.singlePlaceholder} />
          {actions.map(action =>
            <button type="button" key={action.key} onClick={() => run(() => dial(ids.split(/[,，]/), action.video, action.group))}>{t[action.key]}</button>)}
        </>}
        <output aria-live="polite">{message ? t.errors[message] : ''}</output>
      </fieldset>
    </section>
  </>
}
```
