// Check local file links in Markdown docs. External URLs are not fetched.
import { readFileSync, readdirSync, existsSync } from 'node:fs'
import { dirname, join, relative, resolve, sep } from 'node:path'

const root = resolve('.')
const skipDirs = new Set(['.git', 'node_modules', 'target', 'dist'])
const files = []

function walk(dir) {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    if (entry.isDirectory()) {
      if (!skipDirs.has(entry.name)) walk(join(dir, entry.name))
    } else if (entry.name.toLowerCase().endsWith('.md')) {
      files.push(join(dir, entry.name))
    }
  }
}

walk(root)

function stripCode(text) {
  const lines = text.split(/\r?\n/)
  const out = []
  let fence = null
  for (const line of lines) {
    const match = line.match(/^\s*(`{3,}|~{3,})/)
    if (match) {
      if (!fence) fence = match[1][0]
      else if (match[1][0] === fence) fence = null
      continue
    }
    if (!fence) out.push(line)
  }
  return out.join('\n')
}

const broken = []
let checked = 0
for (const file of files) {
  const text = stripCode(readFileSync(file, 'utf8'))
  const refs = []
  for (const match of text.matchAll(/!?\[[^\]]*\]\(([^)\s]+)(?:\s+"[^"]*")?\)/g)) refs.push(match[1])
  for (const match of text.matchAll(/^\s*\[[^\]]+\]:\s*(\S+)/gm)) refs.push(match[1])
  for (const match of text.matchAll(/(?:src|href|srcset)="([^"]+)"/g)) {
    for (const part of match[1].split(',')) refs.push(part.trim().split(/\s+/)[0])
  }
  for (const raw of refs) {
    const value = raw.trim().replace(/^<(.+)>$/, '$1')
    if (!value || value.startsWith('#') || /^(?:https?:|mailto:|tel:)/i.test(value)) continue
    if (value.startsWith('/')) continue
    const path = decodeURIComponent(value.split('#')[0].split('?')[0])
    if (!path) continue
    checked += 1
    const target = resolve(dirname(file), path)
    if (!target.startsWith(root + sep) && target !== root) {
      broken.push(`${relative(root, file)}: outside repository: ${value}`)
    } else if (!existsSync(target)) {
      broken.push(`${relative(root, file)}: missing ${value}`)
    }
  }
}

if (broken.length) {
  console.error(`Broken local links (${broken.length}):`)
  for (const item of broken) console.error(`  ${item}`)
  process.exit(1)
}
console.log(`Checked ${checked} local links in ${files.length} Markdown files.`)
