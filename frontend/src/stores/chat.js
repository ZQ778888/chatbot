import { defineStore } from 'pinia'
import * as api from '../api/client'

export const useChatStore = defineStore('chat', {
  state: () => ({
    sessions: [],
    messages: [],
    loading: false,
    error: '',
    steps: [],
    sources: [],
    activeSessionId: '',
  }),

  actions: {
    // 拉取会话列表
    async loadSessions() {
      const data = await api.listSessions()
      this.sessions = data.sessions || []
    },

    // 拉取某个会话的历史消息
    async loadMessages(sessionId) {
      this.activeSessionId = sessionId
      this.loading = true
      this.error = ''
      try {
        const data = await api.listMessages(sessionId)
        this.messages = data.messages || []
      } catch (e) {
        this.error = e.message
      } finally {
        this.loading = false
      }
    },

    // 发送消息；useAgent 为 true 时走 /agent 接口
    async send(message, useAgent = false) {
      if (!message.trim()) return
      this.loading = true
      this.error = ''
      this.steps = []
      this.sources = []
      try {
        const sessionId = this.activeSessionId || `s-${Date.now()}`
        this.activeSessionId = sessionId
        const fn = useAgent ? api.agent : api.chat
        const data = await fn(sessionId, message)

        this.messages.push({ role: 'user', content: message })
        this.messages.push({ role: 'assistant', content: data.reply })

        if (useAgent) {
          this.steps = data.steps || []
          this.sources = data.sources || []
        }
        await this.loadSessions()
      } catch (e) {
        this.error = e.message
      } finally {
        this.loading = false
      }
    },

    // 删除会话并刷新列表
    async removeSession(sessionId) {
      await api.deleteSession(sessionId)
      if (this.activeSessionId === sessionId) {
        this.activeSessionId = ''
        this.messages = []
      }
      await this.loadSessions()
    },
  },
})
