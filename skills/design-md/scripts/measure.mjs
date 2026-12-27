const fields = [
  'color', 'background-color', 'opacity', 'box-shadow',
  'font-family', 'font-size', 'font-weight', 'font-style', 'line-height', 'letter-spacing',
  'text-align', 'text-transform', 'text-decoration-line', 'white-space',
  'border-radius', 'border-color', 'border-width', 'border-style',
  'outline-color', 'outline-width', 'outline-style', 'outline-offset',
  'padding', 'column-gap', 'row-gap', 'object-fit'
]

export async function captureDesign(page, selectors, { tokens = [] } = {}) {
  const entries = Object.entries(selectors ?? {})
  if (!entries.length || Array.isArray(selectors) || typeof selectors !== 'object' ||
      entries.some(([name, selector]) => !/^[a-z][a-z0-9_-]*$/i.test(name) ||
        typeof selector !== 'string' || !selector.trim())) {
    throw new Error('Provide named roles mapped to nonempty CSS selectors')
  }
  if (!Array.isArray(tokens) || tokens.some(t => typeof t !== 'string' || !/^--[a-z0-9_-]+$/i.test(t))) {
    throw new Error('Use an array of CSS custom property names')
  }
  return page.evaluate(async ({ entries, fields, tokens }) => {
    await document.fonts.ready
    const roles = Object.fromEntries(entries.map(([name, selector]) => {
      const nodes = document.querySelectorAll(selector)
      if (nodes.length !== 1) throw new Error(name + ': expected one match, got ' + nodes.length)
      const el = nodes[0]
      const { x, y, width, height } = el.getBoundingClientRect()
      const style = getComputedStyle(el)
      if (!width || !height || style.visibility !== 'visible') throw new Error(name + ': no visible box')
      for (let node = el; node; node = node.parentElement) {
        const s = getComputedStyle(node)
        if (s.opacity === '0' || s.contentVisibility === 'hidden') throw new Error(name + ': hidden')
      }
      const read = keys => Object.fromEntries(keys.map(k => [k, style.getPropertyValue(k).trim()]))
      return [name, { box: { x, y, width, height }, style: read(fields), tokens: read(tokens) }]
    }))
    return { viewport: { width: innerWidth, height: innerHeight }, roles }
  }, { entries, fields, tokens })
}
