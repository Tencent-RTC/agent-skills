// Local test panel only. Keep the host application's locale unchanged.
export const copy = {
  en: {
    title: 'Test a call',
    warning: '⚠️ This test UserSig is for local development only. Never use it in production.',
    user: 'User', account: 'Signed in', login: 'Sign in', logout: 'Sign out',
    singleHint: 'Enter the user ID of the person you want to call.', singlePlaceholder: 'Recipient ID',
    hint: 'For group calls, enter at least two different user IDs separated by commas. Leave out your own ID.',
    label: 'Recipient IDs', placeholder: 'User IDs, e.g. alex, sam',
    voice: 'Voice call', video: 'Video call', groupVoice: 'Group voice', groupVideo: 'Group video',
    errors: {
      self: 'Remove your own ID from the list.',
      empty: 'Enter a user ID and remove any empty entries.',
      group: 'Group calls require at least two different recipients. Enter two or more IDs separated by commas.',
      single: 'Enter just one user ID for a one-to-one call.',
      failed: 'Something went wrong. Check your account settings, recipient IDs and device permissions.'
    }
  },
  zh: {
    title: '通话测试',
    warning: '⚠️ 当前使用本地测试签名，仅供开发调试，请勿用于生产环境。',
    user: '用户', account: '当前账号', login: '登录通话', logout: '退出',
    singleHint: '请输入对方的用户 ID。', singlePlaceholder: '对端 ID',
    hint: '群通话请填至少两个不同的被叫 ID，用逗号分隔，勿填自己。',
    label: '对端 ID', placeholder: '输入被叫 ID，多个用逗号分隔',
    voice: '单人语音', video: '单人视频', groupVoice: '群语音', groupVideo: '群视频',
    errors: {
      self: '请移除自己的 ID，只填写被叫。',
      empty: '请输入对端 ID，逗号之间不能留空。',
      group: '群通话至少需要两个不同的被叫 ID，请用逗号分隔。',
      single: '单人通话只能填写一个被叫 ID。',
      failed: '操作失败，请检查账号配置、联系人及权限。'
    }
  }
}
export type Message = keyof typeof copy.en.errors | ''
export const actions = [
  { key: 'voice', video: false, group: false },
  { key: 'video', video: true, group: false },
  { key: 'groupVoice', video: false, group: true },
  { key: 'groupVideo', video: true, group: true }
] as const

// Only give the sample identities a friendly label. Never change the SDK userID.
export function accountLabel(id: string, t: typeof copy.en) {
  const sample = /^(?:call_)?([abc])$/i.exec(id)
  return sample ? t.user + ' ' + sample[1].toUpperCase() : t.account
}

export const hasGroup = actions.some(action => action.group)
