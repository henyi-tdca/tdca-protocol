import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { ChannelPortalPage } from '@/pages/ChannelPortal'
import quickstart from '../../public/agent-quickstart.md?raw'

// USAP2-001 P0-3：Quickstart 挂既有 /channel；不新增路由、不扩大接口开放范围。
describe('USAP2 P0-3 智能体公开读取 Quickstart', () => {
  it('既有 /channel 给出发现顺序、最小 GET、重试边界与完整指南入口', () => {
    render(<MemoryRouter><ChannelPortalPage /></MemoryRouter>)
    const region = screen.getByTestId('agent-quickstart')
    expect(region).toHaveTextContent('agent.json')
    expect(region).toHaveTextContent('openapi.json')
    expect(region).toHaveTextContent('data_nature')
    expect(region).toHaveTextContent('POST 不做无条件自动重试')
    expect(region).toHaveTextContent('服务端调用不依赖 CORS')
    expect(region.querySelector('a[href="/.well-known/agent.json"]')).not.toBeNull()
    expect(region.querySelector('a[href="/openapi.json"]')).not.toBeNull()
    expect(region.querySelector('a[href="/agent-quickstart.md"]')).not.toBeNull()
  })

  it('完整指南含双语言、哈希、错误表、条件卡与非扩面声明', () => {
    for (const text of [
      'Python 3（标准库）', 'TypeScript（Node.js 服务端）', '公开文档 SHA-256 复算',
      '超时、限流与错误处理', 'components.schemas.OwnerCardInput', '不新增路由、不扩大匿名或已认证接口开放范围',
      '证据索引匿名返回 401 是现行安全门', 'POST 都不做无条件自动重试',
    ]) expect(quickstart).toContain(text)
    expect(quickstart).toContain('hashlib.sha256(content.encode("utf-8")).hexdigest()')
    expect(quickstart).not.toContain('本批已开放已认证接口')
  })
})
