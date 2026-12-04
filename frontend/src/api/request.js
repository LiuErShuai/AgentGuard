import axios from 'axios'
import { normalizeError, RequestError } from '../utils/error.js'

export const apiPrefix = import.meta.env.AGENTGUARD_API_PREFIX

/**
 * The response interceptor unwraps the HTTP response for these methods.
 * @typedef {import('axios').AxiosRequestConfig} RequestConfig
 * @typedef {(url: string, config?: RequestConfig) => Promise<any>} Read
 * @typedef {(url: string, data?: unknown, config?: RequestConfig) => Promise<any>} Write
 * @typedef {Omit<import('axios').AxiosInstance, 'get' | 'delete' | 'post' | 'put' | 'patch'> &
 *   {get: Read, delete: Read, post: Write, put: Write, patch: Write}} PayloadClient
 */
/** @type {PayloadClient} */
export const request = axios.create({ baseURL: apiPrefix, timeout: 10_000 })

request.interceptors.request.use((config) => {
  if (!config.url?.startsWith('/') || config.url.startsWith('//') ||
    config.url.includes('\\')) {
    throw new RequestError('API 请求必须使用站内路径。', { code: 'INVALID_API_PATH' })
  }
  config.headers.set('Accept', 'application/json')
  return config
})

request.interceptors.response.use(
  (response) => response.data,
  (error) => Promise.reject(normalizeError(error)),
)
