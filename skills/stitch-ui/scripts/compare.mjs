import { captureDesign } from '../../design-md/scripts/measure.mjs'

export async function compareScreens(reference, candidate, source, target = source, { tolerance = 0.5 } = {}) {
  if (!Number.isFinite(tolerance) || tolerance < 0) throw new Error('Expected a nonnegative CSS pixel tolerance')
  const [before, after] = await Promise.all([
    captureDesign(reference, source), captureDesign(candidate, target)
  ])
  if (before.viewport.width !== after.viewport.width || before.viewport.height !== after.viewport.height) {
    throw new Error('Match the viewport sizes before comparing')
  }
  const names = Object.keys(before.roles)
  if (names.length !== Object.keys(after.roles).length || names.some(k => !Object.hasOwn(after.roles, k))) {
    throw new Error('Match the role names on both screens')
  }
  const differences = []
  for (const role of names) {
    for (const group of ['box', 'style']) {
      for (const [property, expected] of Object.entries(before.roles[role][group])) {
        const actual = after.roles[role][group][property]
        if (group === 'box' ? Math.abs(expected - actual) > tolerance : expected !== actual) {
          differences.push({ role, property, expected, actual })
        }
      }
    }
  }
  return { matches: !differences.length, viewport: before.viewport, differences }
}
