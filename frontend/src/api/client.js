// 统一封装后端请求：BASE 可用环境变量 VITE_API_BASE 覆盖，开发态走 Vite 代理 /api
const BASE = import.meta.env.VITE_API_BASE || '/api'

async function request(path, options = {}) {
  const resp = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })

  if (!resp.ok) {
    let detail = ''
    try {
      detail = (await resp.json()).detail || ''
    } catch {
      // 响应不是 JSON 时忽略
    }
    throw new Error(detail || `请求失败：${resp.status}`)
  }

  return resp.json()
}

// 列出所有会话
export function listSessions() {
  return request('/sessions')
}

// 取某个会话的历史消息
export function listMessages(sessionId) {
  return request(`/sessions/${sessionId}/messages`)
}

// 删除会话
export function deleteSession(sessionId) {
  return request(`/sessions/${sessionId}`, { method: 'DELETE' })
}

// 普通对话
export function chat(sessionId, message) {
  return request('/chat', {
    method: 'POST',
    body: JSON.stringify({ session_id: sessionId, message }),
  })
}

// Agent 对话（带工具调用与联网搜索）
export function agent(sessionId, message) {
  return request('/agent', {
    method: 'POST',
    body: JSON.stringify({ session_id: sessionId, message }),
  })
}
