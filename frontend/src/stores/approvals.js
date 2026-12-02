import { defineStore } from 'pinia'
import { ref } from 'vue'
import * as api from '../api/approvals.js'

const credentialKey = 'agentguard-approval-session'

export const useApprovalStore = defineStore('approvals', () => {
  const session = ref(null)
  const selected = ref(null)
  const events = ref([])
  const notices = ref([])
  const error = ref('')
  const connection = ref('')
  let token = ''
  let revision = 0
  let controller
  let noticeController
  let cursor = 0
  let refreshing = false
  let dirty = false

  async function signIn(value) {
    const user = await api.profile(value)
    token = value
    session.value = user
    sessionStorage.setItem(credentialKey, value)
    followNotices()
  }

  function stop() {
    controller?.abort()
    revision += 1
    connection.value = ''
  }

  function signOut() {
    stop()
    noticeController?.abort()
    token = ''
    sessionStorage.removeItem(credentialKey)
    session.value = null
    selected.value = null
    events.value = []
    notices.value = []
    error.value = ''
  }

  async function followNotices() {
    noticeController?.abort()
    noticeController = new AbortController()
    const signal = noticeController.signal
    const credential = token
    let after = 0
    while (!signal.aborted) {
      try {
        await api.notificationsStream(credential, after, signal, (event) => {
          if (signal.aborted || event.id <= after) return
          after = event.id
          notices.value = [event, ...notices.value.filter((row) => row.id !== event.id)].slice(0, 30)
        })
      } catch {
        if (signal.aborted) return
      }
      if (!signal.aborted) await new Promise((resolve) => setTimeout(resolve, 1500))
    }
  }

  function disconnect() {
    stop()
    noticeController?.abort()
  }

  async function restore() {
    const saved = sessionStorage.getItem(credentialKey)
    if (saved) {
      try { await signIn(saved) }
      catch { signOut() }
    }
  }

  async function readNotices() {
    const current = token
    if (!current) return
    const reply = await api.get(current, '/notifications')
    if (current === token) notices.value = reply.items
  }

  async function refresh(id, version) {
    const current = await api.detail(token, id)
    if (version === revision) selected.value = current
  }

  async function follow(id) {
    stop()
    const version = revision
    selected.value = null
    events.value = []
    cursor = 0
    error.value = ''
    controller = new AbortController()
    const signal = controller.signal
    try {
      await refresh(id, version)
      if (signal.aborted) return
      connection.value = '已订阅'
      while (!signal.aborted) {
        await api.stream(token, id, cursor, signal, (event) => {
          if (signal.aborted || event.id <= cursor) return
          cursor = event.id
          events.value = [...events.value, event].slice(-160)
          dirty = true
          if (!refreshing) updateAfterEvents(id, version)
        })
        if (!signal.aborted) await new Promise((resolve) => setTimeout(resolve, 1000))
      }
    } catch (problem) {
      if (!signal.aborted) { error.value = problem.message; connection.value = '已断开' }
    }
  }

  async function updateAfterEvents(id, version) {
    refreshing = true
    try {
      while (dirty && version === revision) {
        dirty = false
        await Promise.all([refresh(id, version), readNotices()])
      }
    } catch (problem) {
      if (version === revision) error.value = problem.message
    } finally { refreshing = false }
  }

  const fetch = (path, params) => api.get(token, path, params)
  const fetchOwned = (path, params) => api.getOwned(token, path, params)
  const downloadOwned = (path, params) => api.downloadOwned(token, path, params)
  const post = (path, body) => api.post(token, path, body)
  const update = (path, body) => api.update(token, path, body)
  const list = (pending) => api.list(token, pending)
  const create = (body) => api.create(token, body)
  const postOwned = (path, body) => api.postOwned(token, path, body)
  const longPost = (path, body) => api.longPost(token, path, body)
  const download = (path) => api.download(token, path)
  const followStream = (path, after, signal, receive) => api.readStream(token, path, after, signal, receive)
  async function operate(operation, body) {
    const id = selected.value.id
    const version = revision
    const result = await api.operate(token, id, operation, body)
    if (version === revision) await refresh(id, version)
    return result
  }
  return { session, selected, events, notices, error, connection, restore, signIn, signOut,
    follow, stop, disconnect, readNotices, fetch, post, update, list, create, operate,
    postOwned, longPost, download, followStream, fetchOwned, downloadOwned }
})
