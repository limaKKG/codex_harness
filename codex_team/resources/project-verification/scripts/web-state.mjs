import { mkdir, writeFile } from 'node:fs/promises'
import { join } from 'node:path'

export async function captureWebState(page, name, AxeBuilder) {
  const output = process.env.CODEX_TEAM_ARTIFACTS
  if (!output || !/^[a-z][a-z0-9-]{0,62}$/.test(name) || typeof name !== 'string') {
    throw new Error('Set CODEX_TEAM_ARTIFACTS and use a unique lowercase state slug')
  }
  if (typeof AxeBuilder !== 'function' && AxeBuilder !== false) {
    throw new Error('Pass the project AxeBuilder or explicitly pass false for layout only')
  }
  const directory = join(output, name)
  await mkdir(directory, { mode: 0o700 })
  const before = page.url()
  const layout = await page.evaluate(() => {
    const root = document.documentElement
    const focused = document.activeElement
    const rect = focused?.getBoundingClientRect()
    const targets = document.querySelectorAll(
      'a[href],button,input:not([type=hidden]),select,textarea,[role=button],[role=link]'
    )
    let smallTargetCandidates = 0
    for (const element of targets) {
      const box = element.getBoundingClientRect()
      if (box.width && box.height && (box.width < 24 || box.height < 24)) smallTargetCandidates++
    }
    return {
      width: root.clientWidth,
      height: root.clientHeight,
      overflowX: Math.max(0, root.scrollWidth - root.clientWidth),
      reducedMotion: matchMedia('(prefers-reduced-motion: reduce)').matches,
      runningAnimations: document.getAnimations().filter(a => a.playState === 'running').length,
      smallTargetCandidates,
      focusOutsideViewport: focused && focused !== document.body && rect
        ? rect.bottom <= 0 || rect.top >= innerHeight || rect.right <= 0 || rect.left >= innerWidth
        : null
    }
  })
  const screenshot = await page.screenshot({ type: 'png', fullPage: false, timeout: 10000 })
  await writeFile(join(directory, 'viewport.png'), screenshot, { flag: 'wx', mode: 0o600 })
  const failures = []
  if (layout.overflowX > 1) failures.push('horizontal-overflow')
  let accessibility = { status: 'not-run' }
  if (AxeBuilder !== false) {
    const result = await new AxeBuilder({ page }).analyze()
    const summarize = items => items.map(({ id, impact, nodes }) => ({ id, impact, count: nodes.length }))
    accessibility = {
      status: 'scanned',
      engine: result.testEngine,
      violations: summarize(result.violations),
      incomplete: summarize(result.incomplete)
    }
    for (const violation of accessibility.violations) {
      if (['critical', 'serious'].includes(violation.impact)) failures.push(violation.id)
    }
  }
  if (page.url() !== before) failures.push('navigation-during-scan')
  const browser = page.context().browser()
  const report = {
    name, browser: browser?.browserType().name(), version: browser?.version(),
    viewport: page.viewportSize(), layout, accessibility, failures
  }
  await writeFile(join(directory, 'report.json'), JSON.stringify(report, null, 2) + '\n',
    { flag: 'wx', mode: 0o600 })
  if (failures.length) throw new Error(`${name} needs review: ${failures.join(', ')}`)
  return report
}
