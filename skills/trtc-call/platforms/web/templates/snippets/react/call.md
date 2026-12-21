# call.ts

@trtc/calls-uikit-react@4.6.0 · 由业务登录与联系人按钮调用。

```ts
import { TUICallKitAPI, CallMediaType } from '@trtc/calls-uikit-react'

export type Identity = { SDKAppID: number; userID: string; userSig: string }
let current = ''
let busy = false

export async function login(identity: Identity) {
  if (!identity.SDKAppID || !identity.userID.trim() || !identity.userSig.trim()) throw Error('missing identity')
  if (busy || current) throw Error('already signed in')
  busy = true
  try {
    await TUICallKitAPI.init(identity)
    current = identity.userID
  } finally { busy = false }
}

export class RecipientError extends Error {
  constructor(readonly code: 'self' | 'empty' | 'group' | 'single') {
    super('Invalid recipient list: ' + code)
  }
}

export async function dial(ids: string[], video: boolean, group: boolean) {
  const userIDList = [...new Set(ids.map(id => id.trim()))]
  if (!current || busy) throw Error('not ready')
  if (userIDList.includes(current)) throw new RecipientError('self')
  if (userIDList.includes('')) throw new RecipientError('empty')
  if (group && userIDList.length < 2) {
    throw new RecipientError('group')
  }
  if (!group && userIDList.length !== 1) throw new RecipientError('single')
  busy = true
  try {
    await TUICallKitAPI.calls({ userIDList, type: video ? CallMediaType.VIDEO : CallMediaType.AUDIO })
  } finally { busy = false }
}

export async function logout() {
  if (busy) throw Error('operation pending')
  if (!current) return
  busy = true
  try {
    await TUICallKitAPI.destroyed()
    current = ''
  } finally { busy = false }
}
```
