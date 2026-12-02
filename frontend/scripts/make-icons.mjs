// Renders the app icons (PNG) from the logo, for the installable web app.
// Run: node scripts/make-icons.mjs  (outputs go to public/icons/)
// Icons are full-bleed squares: iOS and Android apply their own rounded mask,
// so the glyph sits well inside the central "safe zone".
import { mkdir } from 'node:fs/promises'
import sharp from 'sharp'

const MAJORELLE = '#3A3FD6'
const SAFFRON = '#E9A93A'

// The favicon glyph lives in a 32x32 box; its visual centre is about (16.5, 17).
const glyph = `
  <path d="M9 8h9.5a5.5 5.5 0 0 1 0 11H13v5H9z M13 12v3h5.3a1.5 1.5 0 0 0 0-3z" fill="#fff" fill-rule="evenodd"/>
  <circle cx="23" cy="23" r="3" fill="${SAFFRON}"/>`

function iconSvg(size, glyphShare) {
  const scale = (size * glyphShare) / 18 // the glyph is about 18 units tall
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 ${size} ${size}">
  <rect width="${size}" height="${size}" fill="${MAJORELLE}"/>
  <g transform="translate(${size / 2} ${size / 2}) scale(${scale}) translate(-16.5 -17)">${glyph}</g>
</svg>`
}

const outputs = [
  { file: 'apple-touch-icon-180.png', size: 180, share: 0.56 },
  { file: 'icon-192.png', size: 192, share: 0.56 },
  { file: 'icon-512.png', size: 512, share: 0.56 },
  // Maskable: Android may crop to a circle, so keep the glyph inside the inner 80%.
  { file: 'icon-maskable-512.png', size: 512, share: 0.46 },
]

await mkdir('public/icons', { recursive: true })
for (const { file, size, share } of outputs) {
  await sharp(Buffer.from(iconSvg(size, share))).png().toFile(`public/icons/${file}`)
  console.log(`public/icons/${file}`)
}
