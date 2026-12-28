// Check local file links and Markdown heading anchors. External URLs are not fetched.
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

function slug(text) {
  return text
    .replace(/<[^>]*>/g, '')
    .replace(/!?\[([^\]]*)\]\([^)]*\)/g, '$1')
    .replace(/[`*_~]/g, '')
    .toLowerCase()
    .trim()
    .replace(/[^\p{L}\p{N}\s_-]/gu, '')
    .replace(/\s/g, '-')
}

const anchorCache = new Map()

function anchorsFor(path) {
  if (anchorCache.has(path)) return anchorCache.get(path)
  const text = stripCode(readFileSync(path, 'utf8'))
  const lines = text.split(/\r?\n/)
  const anchors = new Set()
  for (let i = 0; i < lines.length; i++) {
    const atx = lines[i].match(/^\s{0,3}#{1,6}\s+(.*)$/)
    if (atx) {
      const heading = atx[1].trim().replace(/\s+#+\s*$/, '')
      anchors.add(slug(heading))
      continue
    }
    const next = lines[i + 1] ?? ''
    if (lines[i].trim() && /^\s{0,3}(=+|-+)\s*$/.test(next)) {
      anchors.add(slug(lines[i].trim()))
    }
    for (const match of lines[i].matchAll(/<a\s+[^>]*(?:id|name)="([^"]+)"/gi)) {
      anchors.add(match[1].toLowerCase())
    }
  }
  anchorCache.set(path, anchors)
  return anchors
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
    if (!value || /^(?:https?:|mailto:|tel:)/i.test(value)) continue
    if (value.startsWith('/')) continue
    const hashAt = value.indexOf('#')
    const rawPath = hashAt === -1 ? value : value.slice(0, hashAt)
    const fragment = hashAt === -1 ? '' : value.slice(hashAt + 1)
    const path = decodeURIComponent(rawPath.split('?')[0])
    if (!path && !fragment) continue
    checked += 1
    const target = path ? resolve(dirname(file), path) : file
    if (!target.startsWith(root + sep) && target !== root) {
      broken.push(`${relative(root, file)}: outside repository: ${value}`)
    } else if (!existsSync(target)) {
      broken.push(`${relative(root, file)}: missing ${value}`)
    } else if (fragment && target.toLowerCase().endsWith('.md')) {
      const wanted = decodeURIComponent(fragment)
      if (!anchorsFor(target).has(wanted)) {
        broken.push(`${relative(root, file)}: missing anchor #${wanted} in ${value}`)
      }
    }
  }
}

if (broken.length) {
  console.error(`Broken local links (${broken.length}):`)
  for (const item of broken) console.error(`  ${item}`)
  process.exit(1)
}
console.log(`Checked ${checked} local links and anchors in ${files.length} Markdown files.`)
