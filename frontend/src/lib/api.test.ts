/** 测试 api 模块的请求拦截器 */

import { describe, it, expect, vi, beforeEach } from 'vitest'

// Mock localStorage
const localStorageMock = (() => {
  let store: Record<string, string> = {}
  return {
    getItem: vi.fn((key: string) => store[key] || null),
    setItem: vi.fn((key: string, value: string) => { store[key] = value }),
    removeItem: vi.fn((key: string) => { delete store[key] }),
    clear: vi.fn(() => { store = {} }),
  }
})()

Object.defineProperty(window, 'localStorage', { value: localStorageMock })

// 动态导入以使用 mock
import api from '@/lib/api'

describe('API 客户端', () => {
  beforeEach(() => {
    localStorageMock.clear()
  })

  it('创建 axios 实例时设置正确的 baseURL', () => {
    expect(api.defaults.baseURL).toBe('/api/v1')
  })

  it('创建 axios 实例时设置 60 秒超时', () => {
    expect(api.defaults.timeout).toBe(60000)
  })

  it('请求拦截器自动附加 JWT Token', async () => {
    localStorageMock.setItem('access_token', 'test-token-123')

    const config = { headers: {} }
    // 手动触发请求拦截器
    const intercepted = (api.interceptors.request as any).handlers[0].fulfilled(config)

    expect(intercepted.headers.Authorization).toBe('Bearer test-token-123')
  })

  it('无 Token 时不添加 Authorization 头', async () => {
    const config = { headers: {} }
    const intercepted = (api.interceptors.request as any).handlers[0].fulfilled(config)

    expect(intercepted.headers.Authorization).toBeUndefined()
  })
})
