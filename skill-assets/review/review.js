'use strict'
const $ = (s) => document.querySelector(s),
  $$ = (s) => Array.from(document.querySelectorAll(s))
const I = (n) => '<svg class="icon" aria-hidden="true"><use href="/icons.svg#i-' + n + '"></use></svg>'
const esc = (s) =>
  String(s ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;')
const pct = (n) => 100 * n + '%',
  clamp = (v, min, max) => Math.max(min, Math.min(max, v))
const sleep = (ms) => new Promise((r) => setTimeout(r, ms)),
  mobile = () => matchMedia('(max-width:859px)').matches,
  compact = () => matchMedia('(max-width:1050px)').matches
let paper = null
const viewer = $('#view'),
  panel = $('#panel'),
  modal = $('#modal'),
  pop = $('#popup'),
  cards = $('#cards'),
  root = document.documentElement
const names = {
  comment: '批注',
  replace: '建议替换',
  evidence: '核对依据',
  format: '调整版式',
  image: '插入插图',
  insert_page: '插入一页',
}
const methods = {
  ai_bitmap: ['AI 生成的位图', '提交后由 Agent 内置生图 1 张。确认候选图后插入。'],
  ai_vector: ['AI 生成后复现为矢量图', '先生成 1 张示意图。确认后复现为可编辑矢量图，保留源文件。'],
  tikz: ['LaTeX TikZ', '直接用 TikZ 绘制，保留 .tex 源码。确认后插入，不调用 AI 生图。'],
  mermaid: ['Mermaid', '用 Mermaid 绘制流程或时序图，保留 .mmd 源码。确认后插入，不调用 AI 生图。'],
}
const methodOf = (q) => q.method || (q.vector ? 'ai_vector' : 'ai_bitmap')
const noteName = (q) => (q.kind === 'image' ? methods[methodOf(q)][0] : names[q.kind])
const prompts = {
  comment: '想让 Agent 怎么改？',
  replace: '写下要换成的文字…',
  evidence: '指出需要复核的数值、出处或引用…',
  format: '描述希望调整的间距、换行或对齐方式…',
  image: '描述主体、画风、必须保留的细节…',
  insert_page: '例如，增加一页测试流程，说明数据来源和验证步骤…',
}
let S = { version: 1, notes: [], batches: [], done: false },
  pg = 1,
  ver = 1,
  active = null,
  tab = 'comments',
  mode = 'text',
  zoom = 'auto',
  busy = false,
  ready = false,
  toastTimer,
  focusBefore,
  returnFocus,
  drag = null,
  drawerButton = null,
  modalEscape = null
const genId = () => crypto.randomUUID(),
  isLive = () => ready && ver === S.version && !S.done && !busy && !conflict
const setAppearance = (which) => {
  if (root.dataset.appearance) root.classList.add('no-motion')
  root.dataset.appearance = which
  const next = which === 'dark' ? '浅色' : '深色'
  $('#themeBtn').innerHTML = I(which === 'dark' ? 'Sun' : 'Moon')
  $('#themeBtn').setAttribute('aria-label', '切换到' + next + '外观')
  $('#themeBtn').title = '切换到' + next + '外观'
  void root.offsetWidth
  requestAnimationFrame(() => root.classList.remove('no-motion'))
}
try {
  const theme = localStorage.getItem('review.theme')
  if (['dark', 'light'].includes(theme)) S.theme = theme
} catch {}
setAppearance(S.theme || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'))
function say(m) {
  const t = $('#toast')
  clearTimeout(toastTimer)
  t.textContent = m
  t.classList.add('visible')
  toastTimer = setTimeout(() => t.classList.remove('visible'), 3200)
}
function toggleTheme() {
  S.theme = root.dataset.appearance === 'dark' ? 'light' : 'dark'
  setAppearance(S.theme)
  persistData()
}
$('#themeBtn').onclick = toggleTheme

function splitter(target, property, label, min, maximum, right = false) {
  const pane = $(target)
  const handle = document.createElement('div')
  const key = 'review.width.' + property
  const direction = right ? -1 : 1
  let width = 0
  try {
    width = Number(localStorage.getItem(key))
  } catch {}
  handle.className = 'splitGrip' + (right ? ' start' : '')
  handle.tabIndex = 0
  handle.setAttribute('role', 'separator')
  handle.setAttribute('aria-orientation', 'vertical')
  handle.setAttribute('aria-controls', pane.id)
  handle.setAttribute('aria-label', label)
  handle.title = '拖动或按左右键调整宽度，双击或按回车恢复'
  pane.append(handle)
  const max = () => Math.max(min, Math.floor(maximum()))
  function refresh() {
    if (width) root.style.setProperty(property, clamp(width, min, max()) + 'px')
    else root.style.removeProperty(property)
    const value = pane.offsetWidth
    handle.setAttribute('aria-valuemin', min)
    handle.setAttribute('aria-valuemax', max())
    handle.setAttribute('aria-valuenow', value)
    handle.setAttribute('aria-valuetext', value + ' 像素')
  }
  function save() {
    try {
      if (width) localStorage.setItem(key, width)
      else localStorage.removeItem(key)
    } catch {}
  }
  function set(value) {
    width = value === null ? 0 : clamp(value, min, max())
    refresh()
  }
  handle.onpointerdown = (event) => {
    if (event.button !== 0 || !event.isPrimary) return
    handle.setPointerCapture(event.pointerId)
    handle.classList.add('resizing')
    const start = pane.offsetWidth
    handle.onpointermove = (e) => {
      if (e.pointerId === event.pointerId) set(start + direction * (e.clientX - event.clientX))
    }
  }
  handle.onlostpointercapture = () => {
    handle.onpointermove = null
    handle.classList.remove('resizing')
    save()
  }
  handle.ondblclick = () => {
    set(null)
    save()
  }
  handle.onkeydown = (e) => {
    const step = (e.shiftKey ? 32 : 12) * direction
    const choices = { ArrowLeft: pane.offsetWidth - step, ArrowRight: pane.offsetWidth + step,
      Home: min, End: max(), Enter: null }
    if (!Object.hasOwn(choices, e.key)) return
    e.stopPropagation()
    e.preventDefault()
    set(choices[e.key])
    save()
  }
  refresh()
  window.addEventListener('resize', refresh)
  new ResizeObserver(refresh).observe(pane)
}
splitter('#rail', '--rail', '页面栏宽度', 182, () => Math.min(340, innerWidth * 0.23))
splitter('#panel', '--side', '批注栏宽度', 258, () => Math.min(520, innerWidth * 0.34), true)

function closePop(focus = false) {
  if (focus && returnFocus?.isConnected) returnFocus.focus()
  pop.hidden = true
  $('#moreBtn').setAttribute('aria-expanded', 'false')
  returnFocus = null
}
function menu(btn, items, pt) {
  if (!pop.hidden && btn && btn === returnFocus) {
    closePop(true)
    return
  }
  closePop()
  returnFocus = btn
  pop.className = 'popover glass' + (pt ? ' selection' : '')
  pop.replaceChildren()
  for (const opt of items) {
    if (!opt) {
      pop.append(document.createElement('hr'))
      continue
    }
    let b = document.createElement('button')
    b.innerHTML = I(opt[0]) + esc(opt[1])
    if (opt[3]) b.className = opt[3]
    b.onclick = () => {
      closePop(true)
      opt[2]()
    }
    pop.append(b)
  }
  pop.hidden = false
  let r = btn?.getBoundingClientRect(),
    { width: w, height: h } = pop.getBoundingClientRect()
  let x = pt ? pt.x - w / 2 : r.right - w,
    y = pt ? pt.y - h - 9 : r.bottom + 6
  if (!pt && y + h > innerHeight - 10) y = r.top - h - 8
  if (pt && y < 5) y = pt.end + 9
  pop.style.left = clamp(x, 8, innerWidth - w - 8) + 'px'
  pop.style.top = clamp(y, 7, innerHeight - h - 7) + 'px'
  if (!pt) pop.querySelector('button')?.focus()
}
document.addEventListener('pointerdown', (e) => {
  if (!pop.hidden && !pop.contains(e.target) && !returnFocus?.contains(e.target)) closePop()
})
pop.onkeydown = (e) => {
  let items = [...pop.querySelectorAll('button')],
    index = items.indexOf(document.activeElement)
  if (['ArrowDown', 'ArrowRight', 'ArrowUp', 'ArrowLeft'].includes(e.key)) {
    e.preventDefault()
    items[
      (index + (e.key === 'ArrowDown' || e.key === 'ArrowRight' ? 1 : -1) + items.length) % items.length
    ].focus()
  }
  if (e.key === 'Tab') closePop(true)
}
function closeModal() {
  modalEscape = null
  if (modal.open) modal.close()
  if (focusBefore?.isConnected && !focusBefore.hidden) focusBefore.focus({ preventScroll: true })
  else viewer.focus({ preventScroll: true })
}
function dialog(title, html, actions, { wide = false, focus = '', cancel = null } = {}) {
  if (!modal.open) focusBefore = document.activeElement
  modalEscape = cancel
  modal.className = 'glass' + (wide ? ' wide' : '')
  modal.innerHTML =
    '<div class="dialogtitle"><h2 id="modalTitle">' +
    esc(title) +
    '</h2><button class="iconbtn" aria-label="关闭对话框" id="closeDlg">' +
    I('X') +
    '</button></div><div class="dialogbody">' +
    html +
    '</div><div class="footrow"></div>'
  $('#closeDlg').onclick = cancel || closeModal
  for (const it of actions) {
    const b = document.createElement('button')
    b.className = it[2] || 'quiet'
    b.textContent = it[0]
    b.onclick = it[1]
    modal.querySelector('.footrow').append(b)
  }
  if (!modal.open) modal.showModal()
  ;(focus ? $(focus) : $('#closeDlg'))?.focus({ preventScroll: true })
}
modal.oncancel = (e) => {
  e.preventDefault()
  ;(modalEscape || closeModal)()
}
const track = $('#canvasTrack'),
  composer = $('#composer'),
  findbar = $('#findbar')
const noteTypes = {
  comment: 'MessageSquareText',
  evidence: 'FileSearch',
  format: 'AlignLeft',
  replace: 'Replace',
  image: 'ImagePlus',
  insert_page: 'FilePlus2',
}
const sheets = () => Array.from(track.children),
  pageAt = (n) => track.children[n - 1]
let lastScale = 1,
  proof = null,
  quickScope = S.quick?.scope ?? pg
const undoStack = [],
  redoStack = []
function remember() {
  undoStack.push({ notes: structuredClone(S.notes), active })
  redoStack.length = 0
}
function undo(redo = false) {
  if (!isLive() || !composer.hidden || proof) return
  const [src, dst] = redo ? [redoStack, undoStack] : [undoStack, redoStack]
  if (!src.length) return
  dst.push({ notes: S.notes, active })
  const saved = src.pop()
  S.notes = structuredClone(saved.notes)
  active = saved.active
  persistData()
  setTab('comments')
  say(redo ? '已重做' : '已撤销')
}
$('#undo').onclick = () => undo()
$('#redo').onclick = () => undo(true)
function updateButtons() {
  $('#togglePages').setAttribute('aria-expanded', String($('#rail').offsetWidth > 0))
  $('#showPanel').setAttribute('aria-expanded', String(panel.offsetWidth > 0))
  $('#undo').disabled = !isLive() || !undoStack.length || !composer.hidden
  $('#redo').disabled = !isLive() || !redoStack.length || !composer.hidden
}
function hideDrawers(refocus = true) {
  for (const el of $$('.drawer')) el.classList.remove('drawer')
  $('#scrim').hidden = true
  $('.top').inert = false
  $('#editor').inert = false
  $('#rail').inert = false
  panel.inert = false
  if (refocus && drawerButton) drawerButton.focus({ preventScroll: true })
  drawerButton = null
  updateButtons()
}
function showDrawer(which, focus = true) {
  if (which !== 'side' && !composer.hidden && compact()) pauseForm()
  hideDrawers(false)
  const right = which === 'side',
    el = right ? panel : $('#rail')
  $('.desk').classList.remove(right ? 'hide-right' : 'hide-left')
  if (right ? mobile() : compact()) {
    el.classList.add('drawer')
    $('#scrim').hidden = false
    drawerButton = $(right ? '#showPanel' : '#togglePages')
    $('.top').inert = true
    $('#editor').inert = true
    $(right ? '#rail' : '#panel').inert = true
  }
  if (focus) $(right ? '#hidePanel' : '#hideRail').focus()
  updateButtons()
}
function hideBar(which) {
  hideDrawers(false)
  const left = which === 'left'
  if (left ? !compact() : !mobile()) $('.desk').classList.add('hide-' + which)
  $(left ? '#togglePages' : '#showPanel').focus()
  updateButtons()
}
$('#togglePages').onclick = () => ($('#rail').offsetWidth ? hideBar('left') : showDrawer('rail', compact()))
$('#showPanel').onclick = () => {
  if (!composer.hidden) {
    pauseForm()
    return
  }
  panel.offsetWidth ? hideBar('right') : showDrawer('side', mobile())
}
$('#hideRail').onclick = () => hideBar('left')
$('#hidePanel').onclick = () => hideBar('right')
$('#scrim').onclick = () => {
  if (!composer.hidden) pauseForm()
  hideDrawers()
}
$('#versionBtn').onclick = () => {
  if (!composer.hidden) pauseForm()
  setTab('history')
  showDrawer('side')
}
const modeText = {
  comment: '点一下要批注的段落',
  ink: '在纸上圈画需要修改的地方',
  area: '框选或点按要标注的区域',
  image: '点击段落，在标线处添加插图',
}
function modeTo(v) {
  if ((!isLive() || proof) && v !== 'text') return
  mode = v
  let controls = $$('.modes button')
  for (const b of controls) b.setAttribute('aria-pressed', String(b.dataset.mode === v))
  const idx = controls.findIndex((b) => b.dataset.mode === v)
  $('#slider').style.setProperty('--slide', 'calc(' + idx + ' * var(--step))')
  for (let s of sheets()) {
    s.dataset.mode = v
    s.querySelector('.guide').hidden = s.querySelector('.box').hidden = true
  }
  drag = null
  $('.liveStroke')?.remove()
  getSelection()?.removeAllRanges()
  $('#tip').hidden = v === 'text'
  $('#tip').textContent = modeText[v] || ''
}
for (const b of $$('.modes button')) b.onclick = () => modeTo(mode === b.dataset.mode ? 'text' : b.dataset.mode)
const label = ['']
let pageCount = 0,
  pages = [],
  assetBase = '',
  differences = [],
  loadEpoch = 0
const knownUrls = new Set()
async function imageURL(route) {
  const blob = await request(route)
  const url = URL.createObjectURL(blob)
  knownUrls.add(url)
  return url
}
function releaseURL(url) {
  if (url && knownUrls.delete(url)) URL.revokeObjectURL(url)
}
async function loadImage(img) {
  if (img.hasAttribute('src')) return img.decode()
  if (img.loadingTask) return img.loadingTask
  const load = async () => {
    const url = await imageURL(img.dataset.route)
    if (!img.isConnected) {
      releaseURL(url)
      return
    }
    img.src = url
    await img.decode()
    img.closest('.paper')?.setAttribute('aria-busy', 'false')
  }
  img.loadingTask = load()
    .catch((e) => {
      releaseURL(img.src)
      img.removeAttribute('src')
      throw e
    })
    .finally(() => (img.loadingTask = null))
  return img.loadingTask
}
const observer = new IntersectionObserver(
  (entries) => {
    for (const e of entries)
      if (e.isIntersecting && e.target.isConnected)
        loadImage(e.target).catch((error) => {
          if (e.target.isConnected && !(error.code === 404 && e.target.dataset.route.startsWith('live/')))
            problem(error)
        })
  },
  { rootMargin: '700px 0px' },
)
function pageNames(outline) {
  label.length = 1
  for (let i = 1; i <= pageCount; i++) {
    const title = outline.find((entry) => entry[0] === i)?.[2]
    const block = pages[i - 1].blocks.find((b) => !/^\d+$/.test(b.text.trim()))
    const fallback =
      i === 1 && !title && pages[0].blocks.some((b) => /报告|论文|学号/.test(b.text)) ? '封面' : block?.text
    const hint = (title || fallback || '文稿').replace(/^第[一二三四五六七八九十\d]+章\s*/, '')
    label.push(hint.length > 6 ? hint.slice(0, 4) + '…' : hint)
  }
  $('#outline').replaceChildren()
  const items = outline.length ? outline : label.slice(1).map((l, i) => [i + 1, 0, l, 0])
  for (const [n, y, name, indent] of items) {
    const btn = document.createElement('button')
    btn.innerHTML = esc(name) + '<small>' + n + '</small>'
    btn.dataset.n = n
    if (indent) btn.className = 'sub'
    btn.onclick = () => {
      hideDrawers()
      navigate(n, true, y ? [0.5, y, 0, 0.03] : null)
    }
    $('#outline').append(btn)
  }
}
function thumbs() {
  $('#pages').innerHTML = label
    .slice(1)
    .map(
      (title, i) =>
        '<button class="thumb" data-n="' +
        (i + 1) +
        '" aria-label="第 ' +
        (i + 1) +
        ' 页，' +
        esc(title) +
        '"><img alt="" data-route="' +
        assetBase +
        '/thumb-' +
        (i + 1) +
        '.png" style="aspect-ratio:' +
        pages[i].w +
        '/' +
        pages[i].h +
        '"><span>' +
        (i + 1) +
        '</span></button>',
    )
    .join('')
  for (const b of $$('.thumb')) {
    b.onclick = () => {
      hideDrawers()
      navigate(Number(b.dataset.n), true)
    }
    observer.observe(b.querySelector('img'))
  }
}
const textMeter = document.createElement('canvas').getContext('2d')
textMeter.font = '100px sans-serif'
function gapName(after) {
  if (!after) return '首页之前'
  if (after === pageCount) return '末页之后'
  return '第 ' + after + ' 页与第 ' + (after + 1) + ' 页之间'
}
function insertAt(after) {
  if (!isLive() || proof) return
  const existing = S.notes.find((q) => q.afterPage === after)
  const gap = $('.insertPage[data-after="' + after + '"]')
  gap?.scrollIntoView({ block: 'nearest', inline: 'nearest' })
  compose(
    existing || { page: Math.max(1, after), kind: 'insert_page', ver, section: gapName(after), afterPage: after },
    'insert_page',
  )
}
function gapButton(after) {
  const btn = document.createElement('button')
  btn.className = 'insertPage'
  btn.dataset.after = after
  btn.setAttribute('aria-label', '在' + gapName(after) + '插入一页')
  btn.innerHTML = '<span>' + I('Plus') + '<b>插入一页</b></span>'
  btn.onclick = () => insertAt(after)
  return btn
}
function addPageLinks(layer, data, outline) {
  if (data.links?.length === 0) return
  const clean = (text) => text.replace(/[\s\u2060]/g, '')
  const contents = data.blocks.some((b) => /^(目录|目次|contents|tableofcontents)$/i.test(clean(b.text)))
  const rows = data.blocks.filter(
    (b) => /[.·…．]{2,}\d+$/.test(clean(b.text)) || (contents && /\d+$/.test(b.text)),
  )
  // Old snapshots carry bookmarks but no link rectangles. Never guess from the printed folio.
  const links =
    data.links ??
    rows.flatMap(({ text, box }) => {
      const title = clean(text).replace(/[.·…．]*\d+$/, '')
      const matches = outline.filter(([, , name]) => clean(name) === title)
      if (matches.length !== 1) return []
      const [[n, y]] = matches
      return [[box, n, 0.5, y]]
    })
  if (!links.length) return

  const targets = []
  for (const [area, n, x, y] of links) {
    const [l, t, w, h] = area
    // Some exporters link only the title or the page number of a contents row.
    const mid = t + h / 2
    const row = rows.find(
      ({ box: [a, b, c, d] }) => d < 2 * h && b <= mid && mid <= b + d && a < l + w && l < a + c,
    )
    const [a, b, c, d] = row?.box || area
    const box = row
      ? dragRect([
          [l, t],
          [l + w, t + h],
          [a, b],
          [a + c, b + d],
        ])
      : area
    if (row && targets.some((item) => item.row === row && item.n === n)) continue
    const title = row ? row.text.replace(/[.·…．\s\u2060]*\d+$/, '') + '，' : ''
    const button = document.createElement('button')
    button.type = 'button'
    button.className = 'pdfLink'
    button.setAttribute('role', 'link')
    button.setAttribute('aria-label', title + '跳转到第 ' + n + ' 页')
    button.style.cssText = project(box)
    button.onclick = (e) => {
      e.stopPropagation()
      if (mode !== 'text' || !ready) return
      navigate(n, true, [x, y, 0, 0.02])
      viewer.focus({ preventScroll: true })
    }
    layer.append(button)
    targets.push({ box, button, row, n })
  }
  // Keep the selectable PDF text on top, including while dragging across a link.
  function hit(e) {
    const [x, y] = point(e, layer)
    return targets.find(({ box: [l, t, w, h] }) => x >= l && x <= l + w && y >= t && y <= t + h)?.button
  }
  let hover, start
  layer.onpointerdown = (e) => {
    start = [e.clientX, e.clientY]
  }
  layer.onpointermove = layer.onpointerleave = (e) => {
    const next = !e.buttons && e.type === 'pointermove' ? hit(e) : null
    if (next === hover) return
    hover?.classList.remove('hovered')
    hover = next
    hover?.classList.add('hovered')
  }
  layer.onclick = (e) => {
    // A drag starting in a gap between text runs can leave the selection collapsed.
    if (!start || Math.hypot(e.clientX - start[0], e.clientY - start[1]) > 6) return
    if (mode === 'text' && getSelection()?.isCollapsed) hit(e)?.click()
  }
}
function paintPage(data, i, outline) {
  const n = i + 1,
    sheet = document.createElement('div')
  sheet.className = 'paper'
  sheet.dir = 'ltr'
  sheet.dataset.pg = n
  sheet.dataset.mode = mode
  sheet.style.setProperty('--ratio', data.h / data.w)
  sheet.setAttribute('role', 'group')
  sheet.setAttribute('aria-label', '第 ' + n + ' 页，' + label[n])
  sheet.setAttribute('aria-busy', 'true')
  sheet.innerHTML =
    '<div class="pdfBase"><img alt="" draggable="false" data-route="' +
    assetBase +
    '/page-' +
    n +
    '.png"><div class="textLayer"></div></div><div class="drawing" aria-hidden="true"></div><div class="finder" aria-hidden="true"></div><div class="pins"></div><div class="guide" hidden></div><div class="box" hidden></div>'
  const layer = sheet.querySelector('.textLayer')
  for (const [box, text, angle] of data.lines) {
    const [x, y, w, h] = box
    const vertical = angle === 90 || angle === 270
    const width = vertical ? (h * data.h) / data.w : w
    const height = vertical ? w : (h * data.h) / data.w
    const span = document.createElement('span')
    const natural = textMeter.measureText(text).width / 100
    if (!natural || !height) continue
    // Size each selectable line from the same rotated box used by the PDF renderer.
    const dx = angle === 90 || angle === 180 ? w : 0,
      dy = angle === 180 || angle === 270 ? h : 0
    span.style.cssText =
      'left:' +
      pct(x + dx) +
      ';top:' +
      pct(y + dy) +
      ';font-size:calc(var(--pw) * ' +
      height +
      ');transform:rotate(' +
      angle +
      'deg) scaleX(' +
      width / (natural * height) +
      ')'
    span.textContent = text
    layer.append(span)
  }
  addPageLinks(layer, data, outline)
  if (server.protocol >= 2) {
    if (n === 1) sheet.prepend(gapButton(0))
    sheet.append(gapButton(n))
  }
  return sheet
}
async function readVersion(v, n, live = null, keep = false) {
  const route = live ? 'live/' + live : 'v/' + v
  const doc = await request(route + '/pages')
  const here = clamp(n, 1, doc.pages.length)
  const images = new Map()
  const release = () => images.forEach((img) => URL.revokeObjectURL(img.src))
  const load = async (number) => {
    if (!doc.pages[number - 1] || images.has(number)) return
    const old = pageAt(number)?.querySelector('.pdfBase img')
    if (
      keep &&
      old?.naturalWidth &&
      doc.pages[number - 1].image &&
      doc.pages[number - 1].image === pages[number - 1]?.image
    )
      return
    const img = new Image()
    img.alt = ''
    img.draggable = false
    img.dataset.route = route + '/page-' + number + '.png'
    img.src = URL.createObjectURL(await request(img.dataset.route))
    images.set(number, img)
    await img.decode()
  }
  try {
    // Decode the whole visible spread before replacing it, even when two pages are in view.
    if (keep) {
      const view = viewer.getBoundingClientRect()
      for (const sheet of sheets()) {
        const r = sheet.getBoundingClientRect()
        if (r.bottom > view.top && r.top < view.bottom) await load(+sheet.dataset.pg)
      }
    }
    await load(keep ? clamp(pg, 1, doc.pages.length) : here)
    return { v, doc, route, here, images, keep, release }
  } catch (error) {
    release()
    throw error
  }
}
function openVersion({ v, doc, route, here, images, keep, saved }, anchor = null) {
  const epoch = ++loadEpoch
  const position = keep ? readingPosition() : saved
  if (!keep) closeFind(false)
  closePop()
  observer.disconnect()
  const previous = pages
  const oldPages = sheets()
  const oldThumbs = $$('.thumb img')
  const obsolete = new Set(knownUrls)
  pages = doc.pages
  pageCount = pages.length
  differences = null
  ver = v
  assetBase = route
  pageNames(doc.outline)
  thumbs()
  const nextThumbs = $$('.thumb img')
  const nodes = pages.map((data, i) => {
    const sheet = paintPage(data, i, doc.outline)
    let img = images.get(i + 1)
    if (keep && data.image && data.image === previous[i]?.image) {
      const old = oldPages[i]?.querySelector('.pdfBase img')
      if (!img && old?.naturalWidth) img = old
      if (oldThumbs[i]?.naturalWidth) {
        nextThumbs[i].src = oldThumbs[i].src
        obsolete.delete(oldThumbs[i].src)
      }
    }
    if (img) {
      knownUrls.add(img.src)
      obsolete.delete(img.src)
      sheet.querySelector('.pdfBase img').replaceWith(img)
      sheet.setAttribute('aria-busy', 'false')
    }
    return sheet
  })
  track.replaceChildren(...nodes)
  obsolete.forEach(releaseURL)
  track.setAttribute('aria-busy', 'false')
  for (const img of $$('.pdfBase img:not([src])')) observer.observe(img)
  activate(clamp(position?.page || here, 1, pageCount))
  updateSize(false)
  if (position && position.page === pg) restorePosition(position)
  else focusRect(anchor)
  ready = true
  modeTo('text')
  side()
  if (keep) highlightMatches()
  rememberView()
  // Comparison is optional. A slow diff must not delay the next review.
  if (v > 1 && !server.live?.id)
    request('v/' + v + '/diff')
      .then((changes) => {
        if (epoch !== loadEpoch) return
        differences = changes
        markDifferences()
      })
      .catch(problem)
}
function goVersion(v, n = pg, anchor = null) {
  if (!composer.hidden) pauseForm()
  active = null
  hideDrawers()
  tab = v === S.version ? 'comments' : 'history'
  const epoch = ++loadEpoch
  readVersion(v, n)
    .then((loaded) => {
      if (epoch !== loadEpoch) loaded.release()
      else openVersion(loaded, anchor)
    })
    .catch(problem)
}
function navigate(n, reset, anchor = null) {
  if (!ready) return
  proof?.cancel()
  if (!composer.hidden) pauseForm()
  closePop()
  modeTo('text')
  activate(clamp(n, 1, pageCount))
  persistData()
  if (reset) active = S.notes.find((q) => q.page === pg)?.id || null
  updateSize(false)
  side()
  focusRect(anchor)
}
$('#prev').onclick = () => navigate(pg - 1, true)
$('#next').onclick = () => navigate(pg + 1, true)
function paraAt(p, x, y, key) {
  const entries = pages[p - 1].blocks
  const distance = ({ box: [left, top, w, h] }) =>
    Math.hypot(Math.max(left - x, x - left - w, 0), Math.max(top - y, y - top - h, 0))
  const q =
    entries.find((b) => b.id === key) || entries.reduce((a, b) => (!a || distance(b) < distance(a) ? b : a), null)
  const r = q?.box || [0.1, clamp(y - 0.02, 0, 0.96), 0.8, 0.04]
  return {
    key: q?.id,
    section: q?.section || label[p],
    quote: q?.text || '第 ' + p + ' 页选定位置',
    rects: [r],
    offsetBefore: clamp(r[1] - 0.005, 0, 1),
    offsetAfter: clamp(r[1] + r[3] + 0.005, 0, 1),
  }
}

function showOutline(on) {
  $('#thumbTab').setAttribute('aria-pressed', String(!on))
  $('#outlineTab').setAttribute('aria-pressed', String(on))
  $('#pages').hidden = on
  $('#outline').hidden = !on
}
$('#thumbTab').onclick = () => showOutline(false)
$('#outlineTab').onclick = () => showOutline(true)
function pgButtons() {
  for (const b of $$('.thumb')) {
    const n = Number(b.dataset.n)
    b.setAttribute('aria-current', pg === n ? 'page' : 'false')
    b.querySelector('span').innerHTML =
      esc(label[n]) +
      '<small>第 ' +
      n +
      ' 页' +
      (S.notes.some((q) => q.page === n && q.ver === ver) ? '<sup aria-hidden="true"></sup>' : '') +
      '</small>'
  }
  for (const b of $$('#outline button'))
    b.setAttribute('aria-current', +b.dataset.n === pg && !b.className ? 'location' : 'false')
  $('#pageText').textContent = pg + '  /  ' + pageCount
  $('#pageText').setAttribute('aria-label', '第 ' + pg + ' 页，共 ' + pageCount + ' 页，跳转页面')
  $('#prev').disabled = pg === 1
  $('#next').disabled = pg === pageCount
  $('#versionBtn').innerHTML = 'v' + ver + ' ' + I('ChevronDown')
  $('#versionBtn').setAttribute('aria-label', 'v' + ver + '，查看版本')
  if (!$('#quickBody').value && quickScope !== 0) quickScope = pg
  quickLabel()
  const t = $('.thumb[aria-current=page]')
  if (t && $('#pages').scrollHeight > $('#pages').clientHeight + 1) t.scrollIntoView({ block: 'nearest' })
}
$('#pageText').onclick = (e) =>
  menu(
    e.currentTarget,
    label
      .slice(1)
      .map((l, i) => [
        i + 1 === pg ? 'Check' : 'FileText',
        '第 ' + (i + 1) + ' 页　' + l,
        () => navigate(i + 1, true),
      ]),
  )
function project(rs) {
  return 'left:' + pct(rs[0]) + ';top:' + pct(rs[1]) + ';width:' + pct(rs[2]) + ';height:' + pct(rs[3])
}

function drawStroke(s, path, cls = '') {
  const el = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
  el.classList.add('ink')
  if (cls) el.classList.add(cls)
  const { w, h } = pages[s.dataset.pg - 1]
  el.setAttribute('viewBox', '0 0 ' + w + ' ' + h)
  el.innerHTML = '<polyline/>'
  s.querySelector('.drawing').append(el)
  el.firstChild.setAttribute('points', path.map(([x, y]) => x * w + ',' + y * h).join(' '))
  return el
}
function tint(s, cls, r) {
  const el = document.createElement('span')
  el.className = 'tint ' + cls
  el.style.cssText = project(r)
  s.querySelector('.drawing').append(el)
  return el
}
function marks() {
  if (!paper || proof) return
  sheets().forEach((s) => {
    s.querySelector('.drawing').replaceChildren()
    s.querySelector('.pins').replaceChildren()
  })
  const entries = server.live?.id
    ? []
    : ver === S.version
      ? server.active?.notes || S.notes
      : S.batches.find((b) => b.base === ver)?.notes || []
  for (const btn of $$('.insertPage')) {
    const added = entries.some((q) => q.afterPage === +btn.dataset.after)
    btn.disabled = !isLive()
    btn.classList.toggle('requested', added)
    btn.querySelector('b').textContent = added ? '已添加插页要求' : '插入一页'
    btn.setAttribute(
      'aria-label',
      added ? '编辑插页要求，' + gapName(+btn.dataset.after) : '在' + gapName(+btn.dataset.after) + '插入一页',
    )
  }
  entries.forEach((q, i) => {
    const s = pageAt(q.page)
    if (!s || !q.rects?.length) return
    const activeNote = q.id === active,
      cls = activeNote ? 'marked' : '',
      pins = s.querySelector('.pins')
    if (q.path) drawStroke(s, q.path)
    else for (const r of q.rects) tint(s, cls + (q.area ? ' region' : ''), r)
    const b = document.createElement('button'),
      r = q.rects[0],
      x = clamp(r[0] + r[2], 0.08, 0.925),
      y = r[1] + r[3] * 0.5
    const gap = 28 / Math.max(300, s.offsetHeight)
    const prev = Array.from(pins.querySelectorAll('button'), (el) => parseFloat(el.style.top) / 100)
    let top = clamp(y, 0.036, 0.96)
    while (prev.some((y) => Math.abs(y - top) < gap) && top < 0.96) top += gap + 0.0001
    if (top > 0.96) {
      top = 0.96
      while (prev.some((y) => Math.abs(y - top) < gap) && top > gap) top -= gap + 0.0001
    }
    const l = tint(s, '', r)
    l.className = 'pin-line'
    l.style.cssText = 'top:' + pct(y) + ';left:' + pct(x) + ';width:' + pct(0.942 - x)
    b.className = 'pin ' + cls
    b.style.cssText = 'top:' + pct(top) + ';left:94.2%'
    b.textContent = i + 1
    b.setAttribute('aria-label', '批注 ' + (i + 1) + '，' + q.section)
    b.onclick = (ev) => {
      ev.stopPropagation()
      if (!isLive()) {
        viewNote(q)
        return
      }
      if (!composer.hidden) pauseForm()
      active = q.id
      setTab('comments')
      showDrawer('side', false)
      revealNote(true)
    }
    pins.append(b)
  })
  markDifferences()
}
function markDifferences() {
  const live = server.live
  if (live?.box && pageAt(live.page)) tint(pageAt(live.page), 'diff', live.box)
  for (const d of differences || []) if (d.side === 'after' && pageAt(d.page)) tint(pageAt(d.page), 'diff', d.box)
}
function revealNote(focus = false) {
  const current = $('.note.current')
  if (!current) return
  current.scrollIntoView({ block: 'nearest' })
  if (focus) current.querySelector('.jump').focus({ preventScroll: true })
}
function readingPosition() {
  return {
    page: pg,
    zoom,
    top: (viewer.scrollTop - paper.offsetTop) / paper.offsetHeight,
    left: (viewer.scrollLeft + viewer.clientWidth / 2 - paper.offsetLeft) / paper.offsetWidth,
  }
}
function restorePosition(position) {
  viewer.scrollTop = paper.offsetTop + position.top * paper.offsetHeight
  viewer.scrollLeft = paper.offsetLeft + position.left * paper.offsetWidth - viewer.clientWidth / 2
}
let oldHeight = 0
function updateSize(keep = true) {
  if (!paper) return
  const h = viewer.clientHeight,
    usable = viewer.clientWidth - 16
  const oldY = (viewer.scrollTop + (oldHeight || h) * 0.5 - paper.offsetTop) / Math.max(1, paper.offsetHeight)
  const oldX = keep && paper.offsetWidth > viewer.clientWidth ? readingPosition().left : 0.5
  const factor = pages[pg - 1].h / pages[pg - 1].w
  const base = Math.max(160, Math.min(usable, Math.round(clamp(h * 0.88, 649, 840))))
  const w = Math.max(
    130,
    Math.round(zoom === 'page' ? Math.min(usable, (h - 45) / factor) : zoom === 'auto' ? base : base * zoom),
  )
  lastScale = w / base
  oldHeight = h
  const space = viewer.getBoundingClientRect()
  const bias =
    !compact() && panel.offsetWidth && $('#rail').offsetWidth ? innerWidth - space.left - space.right : 0
  track.style.setProperty('--paper-inset', clamp(bias, 0, Math.max(0, usable - w)) + 'px')
  track.style.setProperty('--page-gap', (mobile() ? 36 : 32) + 'px')
  track.style.setProperty('--pw', w + 'px')
  track.style.paddingBottom = Math.max(108, h - w * factor - 20) + 'px'
  $('#zoom').textContent = Math.round(100 * lastScale) + '%'
  $('#fit').setAttribute('aria-pressed', String(zoom === 'page'))
  $('#smaller').disabled = lastScale <= 0.555
  $('#larger').disabled = lastScale >= 2.49
  if (keep) viewer.scrollTop = paper.offsetTop + oldY * paper.offsetHeight - h * 0.5
  viewer.scrollLeft = paper.offsetLeft + oldX * paper.offsetWidth - viewer.clientWidth / 2
}
function activate(n) {
  pg = n
  if (paper) paper.removeAttribute('id')
  paper = pageAt(pg)
  paper.id = 'sheet'
  pgButtons()
}
function focusRect(r, smooth = false) {
  if (!paper) return
  const h = paper.clientHeight,
    w = paper.clientWidth,
    behavior = smooth && !matchMedia('(prefers-reduced-motion:reduce)').matches ? 'smooth' : 'instant'
  const top =
    paper.offsetTop +
    (r ? (r[1] + r[3] / 2) * h - viewer.clientHeight * 0.44 : -parseFloat(getComputedStyle(track).paddingTop))
  const left = paper.offsetLeft + (r ? r[0] + r[2] / 2 : 0.5) * w - viewer.clientWidth / 2
  viewer.scrollTo({ top, left, behavior })
}
function changeZoom(v) {
  zoom = typeof v === 'number' ? clamp(Math.round(v * 100) / 100, 0.55, 2.5) : v
  updateSize()
  marks()
  if (proof) centerProof()
  else if (v === 'page') focusRect(null)
  rememberView()
  highlightMatches()
}
$('#fit').onclick = () => changeZoom(zoom === 'page' ? 'auto' : 'page')
$('#zoom').onclick = (e) =>
  menu(e.currentTarget, [
    ['Maximize', '适合宽度', () => changeZoom('auto')],
    ['Scan', '适合整页', () => changeZoom('page')],
    null,
    ...[0.75, 1, 1.25, 1.5, 2].map((k) => [
      lastScale === k ? 'Check' : 'ZoomIn',
      Math.round(k * 100) + '%',
      () => changeZoom(k),
    ]),
  ])
$('#smaller').onclick = () => changeZoom(lastScale - 0.15)
$('#larger').onclick = () => changeZoom(lastScale + 0.15)
new ResizeObserver(() => {
  updateSize()
  if (proof) centerProof()
  else highlightMatches()
  updateButtons()
}).observe(viewer)
window.addEventListener('resize', () => {
  closePop()
  if ((!mobile() && panel.classList.contains('drawer')) || (!compact() && $('#rail').classList.contains('drawer')))
    hideDrawers(false)
  if (mobile() && !composer.hidden && !panel.classList.contains('drawer')) showDrawer('side', false)
})
let scrollFrame
viewer.addEventListener(
  'scroll',
  () => {
    if (pop.classList.contains('selection')) closePop()
    cancelAnimationFrame(scrollFrame)
    scrollFrame = requestAnimationFrame(() => {
      if (!paper || drag || proof || !ready) return
      const top = viewer.scrollTop + viewer.clientHeight * 0.44
      const p = sheets().find((s) => s.offsetTop + s.offsetHeight + 10 > top) || sheets().at(-1)
      if (p !== paper) {
        activate(+p.dataset.pg)
        persistData()
      } else rememberView()
    })
  },
  { passive: true },
)
viewer.addEventListener(
  'wheel',
  (e) => {
    if (e.metaKey || e.ctrlKey) {
      e.preventDefault()
      changeZoom(lastScale * Math.exp(-e.deltaY * 0.006))
    }
  },
  { passive: false },
)

function pageAnchor() {
  const r = paper.getBoundingClientRect(),
    view = viewer.getBoundingClientRect()
  return { ...paraAt(pg, 0.5, clamp((view.top + view.height / 2 - r.top) / r.height, 0, 1)), page: pg, ver }
}
function fromSelection() {
  let sel = getSelection(),
    layer = sel?.anchorNode?.parentElement?.closest('.textLayer')
  if (!layer || !sel?.rangeCount || sel.isCollapsed || !layer.contains(sel.anchorNode)) return
  if (!layer.contains(sel.focusNode)) {
    say('跨页选区请分两次批注，或在右侧对全文提意见。')
    return
  }
  const owner = layer.closest('.paper')
  if (owner !== paper) activate(+owner.dataset.pg)
  const range = sel.getRangeAt(0),
    b = paper.getBoundingClientRect()
  const quotes = sel.toString().trim(),
    rects = []
  if (quotes.length > 20000) {
    say('请缩短选区，或对整页批注。')
    return
  }
  for (const r of Array.from(range.getClientRects())) {
    if (r.width < 1 || !r.height) continue
    let x = clamp((r.left - b.left) / b.width, 0, 1),
      y = clamp((r.top - b.top) / b.height, 0, 1)
    let row = [x, y, Math.min(1 - x, r.width / b.width), Math.min(1 - y, r.height / b.height)]
    const prev = rects.at(-1)
    if (prev && Math.abs(prev[1] - row[1]) < 0.004 && Math.abs(prev[0] + prev[2] - row[0]) < 0.01)
      prev[2] = row[0] - prev[0] + row[2]
    else rects.push(row)
  }
  if (!quotes || !rects.length) return
  const pos = range.getBoundingClientRect(),
    q = {
      ...paraAt(pg, rects[0][0] + rects[0][2] / 2, rects[0][1] + rects[0][3] / 2),
      ver,
      page: pg,
      quote: quotes,
      rects,
    }
  menu(
    null,
    [
      ['MessageSquarePlus', '批注', () => compose(q)],
      ['Replace', '替换', () => compose(q, 'replace')],
      ['ImagePlus', '插图', () => compose(q, 'image')],
    ],
    { x: pos.left + pos.width / 2, y: pos.top, end: pos.bottom },
  )
}

function point(e, s) {
  const r = s.getBoundingClientRect()
  return [clamp((e.clientX - r.left) / r.width, 0, 1), clamp((e.clientY - r.top) / r.height, 0, 1)]
}
function dragRect(points) {
  let x0 = 1,
    y0 = 1,
    x1 = 0,
    y1 = 0
  for (let [x, y] of points) {
    x0 = Math.min(x0, x)
    y0 = Math.min(y0, y)
    x1 = Math.max(x1, x)
    y1 = Math.max(y1, y)
  }
  return [x0, y0, x1 - x0, y1 - y0]
}
track.onpointerdown = (e) => {
  const s = e.target.closest('.paper')
  if (!s || !isLive() || e.button !== 0 || e.target.closest('.pin, .insertPage') || proof || drag) return
  if (!composer.hidden) pauseForm()
  if (s !== paper) activate(+s.dataset.pg)
  if (mode === 'area' || mode === 'ink') {
    e.preventDefault()
    const points = [point(e, s)]
    drag = { s, points, pointer: e.pointerId }
    s.setPointerCapture(e.pointerId)
    if (mode === 'ink') drag.line = drawStroke(s, points, 'liveStroke').firstChild
  }
}
track.onpointermove = (e) => {
  if (!isLive() || proof) return
  const s = e.target.closest('.paper')
  if (e.target.closest('.insertPage') && !drag) return
  if (mode === 'image' || mode === 'comment') {
    for (let g of $$('.guide')) g.hidden = true
    if (!s) return
    let anchor = paraAt(+s.dataset.pg, ...point(e, s)),
      g = s.querySelector('.guide')
    g.hidden = false
    g.style.top = pct(anchor.offsetAfter)
  }
  if (!drag || drag.pointer !== e.pointerId) return
  const pt = point(e, drag.s)
  if (mode === 'area') {
    const b = drag.s.querySelector('.box')
    b.hidden = false
    b.style.cssText = project(dragRect([drag.points[0], pt]))
  } else if (mode === 'ink') {
    const { w, h } = pages[drag.s.dataset.pg - 1]
    drag.points.push(pt)
    const xy = drag.line.ownerSVGElement.createSVGPoint()
    xy.x = pt[0] * w
    xy.y = pt[1] * h
    drag.line.points.appendItem(xy)
  }
}
track.onpointerleave = () => {
  for (const g of $$('.guide')) g.hidden = true
}
track.onpointercancel = (e) => {
  if (drag?.pointer === e.pointerId) modeTo('text')
}
track.onpointerup = (e) => {
  const s = e.target.closest('.paper')
  if (!isLive() || proof || e.button !== 0 || e.target.closest('.pin, .insertPage')) return
  if (mode === 'text') {
    setTimeout(() => {
      if (!modal.open && mode === 'text' && composer.hidden && isLive() && !proof) fromSelection()
    }, 12)
    return
  }
  if (!s) return
  const [x, y] = point(e, s),
    page = +s.dataset.pg
  if (mode === 'image' || mode === 'comment') {
    const q = { ...paraAt(page, x, y), page, ver },
      kind = mode
    modeTo('text')
    compose(q, kind)
  } else if (drag && drag.pointer === e.pointerId) {
    const ink = mode === 'ink'
    drag.points.push([x, y])
    const path = ink && drag.points.length > 2 ? drag.points : null
    let r = dragRect(drag.points)
    if (r[2] < 0.01 && r[3] < 0.01) r = [clamp(x - 0.105, 0, 0.79), clamp(y - 0.023, 0, 0.954), 0.21, 0.046]
    const nearby = paraAt(page, r[0] + r[2] / 2, r[1] + r[3] / 2)
    const hits = pages[page - 1].lines.filter(
      ([[x, y, w, h]]) => x + w > r[0] && x < r[0] + r[2] && y + h / 2 >= r[1] && y + h / 2 <= r[1] + r[3],
    )
    const quote =
      hits
        .map(([, text]) => text)
        .join(' ')
        .slice(0, 4000) || (path ? '手写标记' : '选定区域') + ' · 第 ' + page + ' 页'
    const q = { ...nearby, page, ver, rects: [r], ...(path ? { path } : {}), area: true, quote }
    modeTo('text')
    compose(q)
  }
}
document.addEventListener('selectionchange', () => {
  if (!isLive() || proof || mode !== 'text' || !composer.hidden || !matchMedia('(pointer:coarse)').matches) return
  clearTimeout(track.selectTimer)
  track.selectTimer = setTimeout(fromSelection, 370)
})
const input = $('#query')
let matches = [],
  chosen = 0
function highlightMatches() {
  if (!ready || findbar.hidden) return
  for (let el of $$('.finder')) el.replaceChildren()
  matches = []
  const term = input.value.trim().replace(/\s/g, '').toLowerCase()
  if (term)
    for (const s of sheets()) {
      let str = '',
        map = []
      for (const el of s.querySelectorAll('.textLayer span')) {
        const text = el.firstChild
        if (text?.nodeType !== 3) continue
        for (let i = 0; i < text.length; i++) {
          const c = text.data[i]
          if (/\s/.test(c)) continue
          str += c.toLowerCase()
          map.push([text, i])
        }
      }
      for (let pos = str.indexOf(term); pos !== -1; pos = str.indexOf(term, pos + term.length)) {
        const range = document.createRange(),
          last = map[pos + term.length - 1]
        if (!last) continue
        range.setStart(...map[pos])
        range.setEnd(last[0], last[1] + 1)
        const base = s.getBoundingClientRect(),
          nodes = []
        for (let box of range.getClientRects()) {
          if (!box.width || !box.height) continue
          const hit = document.createElement('span')
          hit.className = 'find-hit'
          hit.style.cssText = project([
            (box.left - base.left) / base.width,
            (box.top - base.top) / base.height,
            box.width / base.width,
            box.height / base.height,
          ])
          s.querySelector('.finder').append(hit)
          nodes.push(hit)
        }
        if (nodes.length) matches.push({ s, nodes })
      }
    }
  chosen = matches.length ? chosen % matches.length : 0
  showMatch(0, false)
}
function showMatch(step, move = true) {
  const n = matches.length
  if (n) chosen = (chosen + step + n) % n
  $('#matches').textContent = input.value.trim() ? (n ? chosen + 1 + ' / ' + n : '未找到') : ''
  $('#upMatch').disabled = $('#downMatch').disabled = !n
  if (!n) return
  for (let h of $$('.find-hit.chosen')) h.classList.remove('chosen')
  const m = matches[chosen],
    hit = m.nodes[0]
  m.nodes.forEach((b) => b.classList.add('chosen'))
  if (move) {
    activate(+m.s.dataset.pg)
    focusRect([
      hit.offsetLeft / m.s.clientWidth,
      hit.offsetTop / m.s.clientHeight,
      hit.offsetWidth / m.s.clientWidth,
      0.02,
    ])
  }
}
function closeFind(focus = true) {
  findbar.hidden = true
  matches = []
  for (let e of $$('.finder')) e.replaceChildren()
  if (focus) viewer.focus({ preventScroll: true })
}
function openFind() {
  proof?.cancel()
  modeTo('text')
  findbar.hidden = false
  input.focus()
  input.select()
  highlightMatches()
}
$('#findBtn').onclick = () => (findbar.hidden ? openFind() : closeFind())
$('#closeFind').onclick = () => closeFind()
$('#upMatch').onclick = () => showMatch(-1)
$('#downMatch').onclick = () => showMatch(1)
input.oninput = () => {
  chosen = 0
  highlightMatches()
  showMatch(0)
}
input.onkeydown = (e) => {
  if (e.key === 'Enter' && !e.isComposing) {
    e.preventDefault()
    showMatch(e.shiftKey ? -1 : 1)
  }
}
const quickBody = $('#quickBody')
function quickLabel() {
  $('#quickType').innerHTML = I('FileText') + (quickScope ? '第 ' + quickScope + ' 页' : '全文') + I('ChevronDown')
  quickBody.placeholder = quickScope ? '对本页提出意见…' : '对整篇文稿提出意见…'
  $('#quickAdd').disabled = !quickBody.value.trim() || !isLive() || !!S.edit
}
function quickSave() {
  S.quick = quickBody.value.trim() ? { body: quickBody.value, scope: quickScope } : null
  persistData()
  quickLabel()
  if (!S.notes.length && !S.edit && isLive())
    setEnd(S.quick ? '提交更改' : '定稿并结束', S.quick ? submit : finish, false, S.quick ? 'ArrowUp' : 'Check')
  quickBody.style.height = ''
  quickBody.style.height = Math.min(112, quickBody.scrollHeight + 3) + 'px'
}
function addQuick() {
  if (!isLive() || !quickBody.value.trim() || S.edit) return
  const q = {
    id: genId(),
    page: quickScope || pg,
    ver,
    kind: 'comment',
    section: quickScope ? label[quickScope] : '全文',
    quote: quickScope ? '整页' : '全文',
    rects: [],
    body: quickBody.value.trim(),
    scope: quickScope ? 'page' : 'document',
  }
  remember()
  S.notes.push(q)
  active = q.id
  quickBody.value = ''
  quickScope = pg
  quickSave()
  side()
  revealNote()
}
quickBody.value = S.quick?.body || ''
quickBody.oninput = quickSave
quickBody.onkeydown = (e) => {
  if (e.key === 'Enter' && (e.metaKey || e.ctrlKey) && !e.isComposing) {
    e.preventDefault()
    e.stopPropagation()
    addQuick()
  }
}
$('#quickType').onclick = (e) =>
  menu(e.currentTarget, [
    [
      'FileText',
      '当前页 · 第 ' + pg + ' 页',
      () => {
        quickScope = pg
        quickSave()
        quickBody.focus()
      },
    ],
    [
      'BookOpen',
      '全文',
      () => {
        quickScope = 0
        quickSave()
        quickBody.focus()
      },
    ],
  ])
$('#quickAdd').onclick = addQuick

function refreshTabs() {
  updateButtons()
  $('#count').textContent = ver === S.version ? (server.active?.notes || S.notes).length : 0
  $('#counter').textContent = S.notes.length
  $('#counter').hidden = !S.notes.length
  $('#addBtn').disabled = !isLive()
  $('#commentsTab').setAttribute('aria-pressed', String(tab === 'comments'))
  $('#historyTab').setAttribute('aria-pressed', String(tab === 'history'))
  $$('.modes button').forEach((b) => (b.disabled = !isLive()))
}
function setTab(which) {
  tab = which
  side()
  cards.scrollTop = 0
}
$('#commentsTab').onclick = () => setTab('comments')
$('#historyTab').onclick = () => setTab('history')
const noteInfo = (q) =>
  q.kind === 'insert_page' ? q.section : q.scope === 'document' ? '全文' : '第 ' + q.page + ' 页 · ' + q.section
function noteCard(q, i) {
  const n = document.createElement('article')
  n.dataset.n = i
  n.className = 'note' + (active === q.id ? ' current' : '')
  n.innerHTML =
    '<div class="row"><button class="jump"><span class="tag"><span class="number">' +
    (i + 1) +
    '</span>' +
    esc(q.section) +
    '</span></button><button class="iconbtn" aria-label="批注 ' +
    (i + 1) +
    ' 的操作">' +
    I('Ellipsis') +
    '</button></div>' +
    (q.quote
      ? '<blockquote>' + esc(q.quote.slice(0, 62) + (q.quote.length > 62 ? '…' : '')) + '</blockquote>'
      : '') +
    '<p class="content" dir="auto">' +
    esc(q.body) +
    '</p><div class="detail">' +
    I(noteTypes[q.kind]) +
    esc(noteName(q)) +
    (q.kind === 'insert_page' ? '' : q.scope === 'document' ? ' · 全文' : ' · 第 ' + q.page + ' 页') +
    (q.kind === 'image' ? ' · ' + esc(q.place) : '') +
    '</div>'
  n.querySelector('.jump').onclick = () => {
    active = q.id
    hideDrawers(false)
    if (q.kind === 'insert_page') {
      side()
      $('.insertPage[data-after="' + q.afterPage + '"]')?.scrollIntoView({ block: 'center' })
      return
    }
    if (q.scope === 'document') {
      side()
      return
    }
    if (q.page !== pg) navigate(q.page, false, q.rects?.[0])
    else {
      for (const el of $$('.note')) el.classList.toggle('current', el === n)
      marks()
      focusRect(q.rects?.[0], true)
    }
    if (mobile()) viewer.focus({ preventScroll: true })
  }
  n.onclick = (e) => {
    if (!e.target.closest('button') && getSelection()?.isCollapsed) n.querySelector('.jump').click()
  }
  n.ondblclick = (e) => {
    if (!e.target.closest('button')) compose(q, q.kind)
  }
  n.querySelector('.iconbtn').onclick = (e) =>
    menu(e.currentTarget, [
      ['PencilLine', '编辑意见', () => compose(q, q.kind)],
      ['Quote', '查看位置', () => n.querySelector('.jump').click()],
      null,
      ['Trash2', '删除批注', () => removeNote(q), 'warn'],
    ])
  return n
}
function removeNote(q) {
  remember()
  S.notes = S.notes.filter((n) => n.id !== q.id)
  if (q.id === active) active = S.notes[0]?.id || null
  if (S.edit?.id === q.id) S.edit = null
  persistData()
  side()
  say('已删除批注，按 ⌘ / Ctrl + Z 撤销')
}
function viewNote(q) {
  dialog(
    noteName(q),
    '<div class="detail">' +
      esc(noteInfo(q)) +
      '</div><blockquote class="snippet">' +
      esc(q.quote || '整页') +
      '</blockquote><p>' +
      esc(q.body) +
      '</p>',
    [['返回', closeModal, 'soft']],
  )
}
$('#finishBtn').onclick = finish
function setEnd(label, fn, disabled = false, icon = 'ArrowUp') {
  clearConfirmation()
  const b = $('#submit')
  b.innerHTML = esc(label) + I(icon)
  b.disabled = disabled
  b.onclick = fn
  const x = $('#sendNow')
  x.hidden = fn === finish
  const end = $('#finishBtn')
  end.hidden = !isLive() || tab !== 'comments'
  end.className = fn === finish ? 'primary' : 'soft'
  x.textContent = label === '返回本轮审阅' ? '返回审阅' : label
  x.disabled = disabled
  x.onclick = fn
}
function block(html, links = [], cls = 'receipt') {
  const e = document.createElement('section')
  e.className = cls
  e.innerHTML = html
  for (let [lbl, fn] of links) {
    let b = document.createElement('button')
    b.className = 'soft'
    b.textContent = lbl
    b.onclick = fn
    e.append(b)
  }
  cards.append(e)
}
function pendingArt() {
  return server.status === 'preview' && server.active.notes.find((n) => n.id === server.active.candidate.note)
}
function toggleCandidate() {
  if (proof) proof.cancel()
  else showCandidate().catch(problem)
}
const typingKeys = `<svg class="typingKeys" viewBox="0 0 38 26" fill="none" aria-hidden="true">
  <rect x="1" y="2" width="36" height="22" rx="5" stroke="currentColor" stroke-width="1.6"/>
  <g fill="currentColor">
    <path d="M5 6h4v3H5zm6 0h4v3h-4zm6 0h4v3h-4zm6 0h4v3h-4zm6 0h4v3h-4z"/>
    <path d="M5 11h6v3H5zm8 0h4v3h-4zm6 0h4v3h-4zm6 0h8v3h-8z"/>
    <rect x="9" y="17" width="20" height="3" rx="1.5"/>
  </g>
  <rect x="10" y="5" width="6" height="5" rx="1" fill="#56bcff"/>
  <rect x="18" y="10" width="6" height="5" rx="1" fill="#a886ff"/>
  <rect x="28" y="5" width="6" height="5" rx="1" fill="#ff89ad"/>
</svg>`
function updateActivity(loadingVersion) {
  const bar = $('#activity')
  const waiting = pendingArt()
  const visible = busy && !proof
  $('#editor').classList.toggle('processing', visible)
  $('#editor').classList.toggle('modifying', visible && server.status === 'working')
  $('#historyTab').disabled = $('#versionBtn').disabled = busy
  bar.hidden = !visible
  if (!visible) return
  if (waiting) {
    bar.title = '等待确认插图'
    bar.innerHTML =
      I('Image') +
      '<div><strong>第 ' +
      waiting.page +
      ' 页插图待确认</strong><small>选好后，Agent 会继续改稿</small></div><button>查看插图</button>'
    bar.querySelector('button').onclick = toggleCandidate
    return
  }
  const live = server.live
  const previewStage = {
    building: 'Agent 正在修改 · 生成预览中',
    ready: live?.id ? 'Agent 正在修改 · 实时预览' : 'Agent 正在修改 · 等待新内容',
    error: '预览暂未更新',
  }[live?.phase]
  const stage = loadingVersion
    ? '正在载入修订稿 v' + loadingVersion
    : previewStage ||
      { queued: '已提交，等待 Agent 接收', working: 'Agent 正在修改', decided: '已发送插图意见，等待继续修改' }[
        server.status
      ]
  const detail = loadingVersion
    ? '载入后可以继续批注'
    : live?.phase === 'error'
      ? '已保留上次画面，下次保存后自动重试'
      : server.status === 'working' && server.message !== 'Agent 已接收，正在处理'
        ? server.message
        : ''
  const changed = !loadingVersion && live?.phase === 'ready' && live.page
  const working = server.status === 'working'
  const label = working && server.step ? 'Step ' + server.step + ' · ' + stage : stage
  const status =
    label + ' · ' + (detail || '当前只读，新版完成后自动显示') + (changed ? ' · 第 ' + changed + ' 页已更新' : '')
  if (bar.title !== status) {
    bar.title = status
    bar.innerHTML =
      (working ? typingKeys : '<span class="liveMark" aria-hidden="true"></span>') + '<div><strong>' +
      esc(label) +
      '</strong><small>' +
      esc(detail || '当前只读，新版完成后自动显示') +
      '</small></div>'
    if (changed) {
      const jump = document.createElement('button')
      jump.textContent = '查看第 ' + changed + ' 页'
      jump.onclick = () => navigate(changed, true, live.box)
      bar.append(jump)
    }
  }
}
function side() {
  if (!ready) return
  updateActivity()
  refreshTabs()
  pgButtons()
  marks()
  cards.replaceChildren()
  const isOld = ver !== S.version
  $('#quick').hidden = tab !== 'comments' || !isLive() || !!S.edit
  if (tab === 'history') {
    for (let i = S.batches.length - 1; i >= 0; i--) {
      const batch = S.batches[i],
        v = batch.version
      block(
        '<div class="row"><h3>v' +
          v +
          ' · 修订稿</h3><span class="detail">' +
          (v === ver ? '正在查看' : v === S.version ? '最新版本' : '') +
          '</span></div><p>' +
          esc(batch.summary) +
          '</p>',
        [
          ...(ver !== v ? [['查看此版', () => goVersion(v)]] : []),
          ['文字差异', () => diff(v)],
          ['本轮意见', () => batchDetail(batch)],
        ],
        'hist',
      )
    }
    block(
      '<div class="row"><h3>v1 · 初稿</h3><span class="detail">' +
        (ver === 1 ? '正在查看' : '原始版本') +
        '</span></div><p>' +
        esc(server.title) +
        '</p>',
      ver === 1 ? [] : [['回看初稿', () => goVersion(1)]],
      'hist',
    )
    setEnd('返回本轮审阅', () => (isOld ? goVersion(S.version) : setTab('comments')), false, 'ArrowRight')
    return
  }
  if (isOld) {
    block('<h3>正在回看 v' + ver + '</h3><p>旧版仅供对照，请在最新版上添加意见。</p>', [
      ['查看差异', () => diff(ver + 1)],
    ])
    setEnd('返回最新版本', () => goVersion(S.version), false, 'ArrowRight')
    return
  }
  if (busy) {
    const preview = pendingArt()
    block(
      '<h3 role="status">' +
        (preview ? '第 ' + preview.page + ' 页插图待确认' : I('LockKeyhole') + ' 本轮已提交') +
        '</h3><p>' +
        (preview
          ? proof
            ? '请在下方选择采用、调整或暂不采用这张图，Agent 会接着处理本轮意见。'
            : 'Agent 正在等你确认插图。其余批注都已保留。'
          : server.status === 'queued'
            ? '本轮意见已保存。如果对话中断，请回到原对话说「继续审阅」。'
            : '改稿时可翻页、缩放和查找。中间预览只供查看，修订稿发布后可以继续批注。') +
        '</p><ol class="submittedList">' +
        server.active.notes
          .map(
            (q) =>
              '<li><strong>' +
              esc(noteName(q)) +
              '</strong><span>' +
              esc(noteInfo(q)) +
              '</span><p>' +
              esc(q.body) +
              '</p></li>',
          )
          .join('') +
        '</ol>',
      [
        ...(preview && !proof ? [['查看候选插图', toggleCandidate]] : []),
        ['查看提交内容', () => batchDetail(server.active)],
      ],
    )
    setEnd(
      preview ? (proof ? '返回文稿' : '审阅插图') : server.status === 'queued' ? '等待接收' : '修改中',
      preview ? toggleCandidate : null,
      !preview,
      preview ? 'Image' : 'Clock',
    )
    return
  }
  if (server.message) block('<h3>Agent 返回了意见</h3><p>' + esc(server.message) + '</p>')
  if (S.edit) block('<h3>有一条未完成的意见</h3><p>提交前请确认。</p>', [['继续填写', resumeEdit]])
  S.notes.forEach((q, i) => cards.append(noteCard(q, i)))
  if (!S.notes.length && !S.edit) {
    const batch = S.batches.at(-1)
    if (batch)
      block(
        '<div class="tag">' + I('CheckCheck') + ' 已更新到 v' + ver + '</div><p>' + esc(batch.summary) + '</p>',
        [
          ['对比改动', () => diff(ver)],
          ['查看本轮详情', () => batchDetail(batch)],
        ],
      )
    block(
      I('MessageSquarePlus') +
        '<h3>' +
        (batch ? '继续审阅' : '添加第一条批注') +
        '</h3><p>选中文字，圈出图表，或在段落间指定插图位置。</p>',
      [['新增意见', () => compose(pageAnchor())]],
      'empty',
    )
  }
  if (S.notes.length || S.edit || S.quick) setEnd('提交更改', submit)
  else setEnd('定稿并结束', finish, false, 'Check')
}
function batchDetail(batch) {
  let list = batch.notes.map((q) => {
    const decision = batch.figures.filter((f) => f.note === q.id).at(-1)
    const action = decision
      ? '<p class="muted">' +
        esc({ accept: '已采用候选图', skip: '已跳过', edit: '调整要求' }[decision.choice]) +
        '</p>'
      : ''
    return (
      '<div class="detail">' + esc(noteName(q) + ' · ' + noteInfo(q)) + '</div><p>' + esc(q.body) + '</p>' + action
    )
  })
  dialog('本轮意见', list.join('<hr>'), [
    ['关闭', closeModal, 'soft'],
    ['导出记录', exportNotes, 'primary'],
  ])
}
async function diff(v) {
  try {
    const edits = v === ver && differences ? differences : await request('v/' + v + '/diff')
    const content =
      edits
        .map((d, i) => {
          const old = d.side === 'before'
          return (
            '<div class="' +
            (old ? 'del' : 'ins') +
            '"><b>v' +
            (old ? v - 1 : v) +
            ' · 第 ' +
            d.page +
            ' 页</b><p>' +
            esc(d.text) +
            '</p><button class="quiet location" data-edit="' +
            i +
            '">查看位置</button></div>'
          )
        })
        .join('') || '<p>提取的文字相同，请对照两版页面检查图形与排版。</p>'
    dialog(
      '对比改动',
      '<p class="muted">仅比较 PDF 可提取的文字块，换行、图片和排版请查看实际页面。</p>' + content,
      [
        [
          '查看 v' + (v - 1),
          () => {
            closeModal()
            goVersion(v - 1)
          },
          'soft',
        ],
        [
          '查看 v' + v,
          () => {
            closeModal()
            goVersion(v)
          },
          'primary',
        ],
      ],
      { wide: true },
    )
    for (const b of $$('.location'))
      b.onclick = () => {
        const d = edits[+b.dataset.edit]
        closeModal()
        goVersion(d.side === 'before' ? v - 1 : v, d.page, d.box)
      }
  } catch (e) {
    problem(e)
  }
}

function resumeEdit() {
  if (!S.edit) return
  compose(S.edit, S.edit.kind, true)
}
$('#addBtn').onclick = (e) => {
  if (S.edit) {
    resumeEdit()
    return
  }
  let q = pageAnchor()
  menu(e.currentTarget, [
    [
      'MessageSquarePlus',
      '整页批注',
      () => compose({ page: pg, ver, section: label[pg], quote: '整页', rects: [] }),
    ],
    ['ImagePlus', '插入插图', () => compose(q, 'image')],
    ...(server.protocol >= 2
      ? [
          ['FilePlus2', '在本页前插入一页', () => insertAt(pg - 1)],
          ['FilePlus2', '在本页后插入一页', () => insertAt(pg)],
        ]
      : []),
    ['Replace', '建议替换', () => compose(q, 'replace')],
    ['FileSearch', '核对依据', () => compose(q, 'evidence')],
    ['AlignLeft', '调整版式', () => compose(q, 'format')],
  ])
}
let pauseForm = () => {}
function compose(q, kind = 'comment', restored = false) {
  if (!isLive() || proof) return
  if (S.edit && !restored) {
    say('请先完成暂存的意见')
    resumeEdit()
    return
  }
  closeFind(false)
  modeTo('text')
  setTab('comments')
  showDrawer('side', false)
  let writing = {
    ...q,
    kind,
    body: q.body || '',
    place: q.place || '段后',
    caption: q.caption ?? '',
    method: methodOf(q),
    vector: methodOf(q) !== 'ai_bitmap',
  }
  const original = S.notes.find((n) => n.id === q.id),
    draftText = { [kind]: writing.body }
  let dirty = restored
  function close() {
    composer.hidden = true
    composer.replaceChildren()
    for (const g of $$('.guide')) g.hidden = true
    persistData()
    side()
    pauseForm = () => {}
    viewer.focus({ preventScroll: true })
    if (drawerButton) $('#addBtn').focus({ preventScroll: true })
  }
  const discard = () => {
    S.edit = null
    close()
  }
  function save() {
    writing.body = $('#opinion').value
    draftText[writing.kind] = writing.body
    if (writing.kind === 'image') {
      writing.caption = $('#caption').value
      writing.place = $('#place').value
      writing.method = $('#method').value
      writing.vector = writing.method !== 'ai_bitmap'
    }
    S.edit = { ...writing }
    if (writing.kind !== 'image') clearArt(S.edit)
    dirty = true
    persistData()
  }
  pauseForm = () => {
    if (dirty) save()
    close()
  }
  function clearArt(item) {
    for (const key of ['place', 'method', 'vector', 'caption', 'count', 'requiresApproval']) delete item[key]
  }
  function add() {
    save()
    const t = $('#opinion'),
      err = $('#formerr')
    if (!t.value.trim() || (writing.kind === 'replace' && t.value.trim() === q.quote?.trim())) {
      err.textContent = !t.value.trim()
        ? '请填写' + (writing.kind === 'image' ? '要画的内容。' : '本次修改要求。')
        : '新文字和原文相同，请修改后再保存。'
      err.hidden = false
      t.setAttribute('aria-invalid', 'true')
      t.focus()
      return
    }
    const item = { ...q, body: t.value.trim(), kind: writing.kind, id: q.id || genId() }
    if (writing.kind === 'image')
      Object.assign(item, {
        place: writing.place,
        vector: writing.vector,
        method: writing.method,
        caption: writing.caption.trim(),
        count: 1,
        requiresApproval: true,
      })
    else clearArt(item)
    remember()
    const k = S.notes.indexOf(original)
    if (k !== -1) S.notes[k] = item
    else S.notes.push(item)
    S.edit = null
    active = item.id
    close()
    revealNote(true)
    if (!mobile() && q.page === pg && q.rects?.length) focusRect(q.rects[0], true)
  }
  function paint() {
    const img = writing.kind === 'image',
      rep = writing.kind === 'replace'
    const inserting = writing.kind === 'insert_page'
    const title = inserting ? '插入一页' : img ? '插入插图' : q.id ? '编辑批注' : '新增批注'
    const opts = Object.entries(names)
      .filter(([k]) =>
        inserting ? k === 'insert_page' : k !== 'insert_page' && (q.rects?.length || k !== 'image'),
      )
      .map(([k, l]) => '<option value="' + k + '">' + l + '</option>')
      .join('')
    const replaceCandidate = q.area
    const where = img
      ? '<div class="choice"><label for="place">插入位置</label><select id="place"><option>段后</option><option>段前</option>' +
        (replaceCandidate ? '<option>替换选中区域的原图</option>' : '') +
        '</select></div><div class="choice"><label for="method">插图类型</label><select id="method" aria-describedby="methodHint">' +
        Object.entries(methods)
          .filter(([value]) => server.protocol >= 2 || value.startsWith('ai_'))
          .map(([value, [name]]) => '<option value="' + value + '">' + name + '</option>')
          .join('') +
        '</select></div>'
      : ''
    const body =
      '<div class="detail">' +
      I(inserting ? 'FilePlus2' : 'Quote') +
      esc(noteInfo(q)) +
      '</div>' +
      (inserting
        ? '<p class="fine">提交后，Agent 将在此处新增一页并重新排版。</p>'
        : '<blockquote class="snippet" dir="auto">' + esc(q.quote || '整页') + '</blockquote>') +
      '<div class="choice" ' +
      (inserting ? 'hidden' : '') +
      '><label for="kind">意见类型</label><select id="kind">' +
      opts +
      '</select></div>' +
      where +
      '<div class="field"><div class="row"><label for="opinion">' +
      (inserting ? '新增页内容' : img ? '画面描述' : rep ? '替换为' : '修改要求') +
      '</label>' +
      '</div><textarea maxlength="3000" name="opinion" dir="auto" aria-describedby="formerr" id="opinion" placeholder="' +
      esc(prompts[writing.kind]) +
      '">' +
      esc(writing.body) +
      '</textarea><p class="warnbox" id="formerr" hidden role="alert"></p></div>' +
      (img
        ? '<div class="field"><label for="caption">图题</label><input type="text" id="caption" placeholder="可选" name="caption" maxlength="120" value="' +
          esc(writing.caption) +
          '"></div><p class="fine" id="methodHint" aria-live="polite"></p>'
        : '<p class="fine">按 ⌘ / Ctrl + Enter 加入本轮。</p>')
    composer.hidden = false
    setEnd('提交更改', submit)
    composer.innerHTML =
      '<div class="dialogtitle"><h2 id="composeTitle">' +
      title +
      '</h2><button id="closeForm" class="iconbtn" aria-label="关闭编辑">' +
      I('X') +
      '</button></div><div class="dialogbody">' +
      body +
      '</div><div class="footrow"><button id="discard" class="quiet">放弃</button><button id="pause" class="soft">暂存</button><button id="saveNote" class="primary">' +
      (q.id ? '保存修改' : '加入本轮') +
      '</button></div>'
    $('#kind').value = writing.kind
    $('#kind').onchange = (e) => {
      save()
      writing.kind = e.target.value
      writing.body = draftText[writing.kind] || ''
      paint()
      save()
    }
    $('#discard').onclick = discard
    $('#pause').onclick = $('#closeForm').onclick = pauseForm
    $('#saveNote').onclick = add
    if (img) {
      $('#place').value = writing.place
      if (!$('#place').value) $('#place').value = '段后'
      $('#method').value = writing.method
      $('#methodHint').textContent = methods[writing.method][1]
    }
    for (const input of $$('#composer textarea,#composer input,#place,#method'))
      input.oninput = () => {
        save()
        $('#formerr').hidden = true
        $('#opinion').removeAttribute('aria-invalid')
        if (input.id === 'place') previewAnchor()
        if (input.id === 'method') $('#methodHint').textContent = methods[writing.method][1]
      }
    $('#opinion').onkeydown = (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key === 'Enter' && !e.isComposing) {
        e.preventDefault()
        e.stopPropagation()
        add()
      }
    }
    $('#opinion').focus({ preventScroll: true })
    previewAnchor()
    updateButtons()
  }
  function previewAnchor() {
    marks()
    for (let g of $$('.guide')) g.hidden = true
    const sheet = pageAt(q.page)
    if (!sheet) return
    if (writing.kind === 'image') {
      const anchor = findAnchor(writing),
        g = sheet.querySelector('.guide')
      g.hidden = false
      g.style.top = pct(writing.place === '段前' ? anchor.offsetBefore : anchor.offsetAfter)
    } else if (!q.id) {
      if (q.path) drawStroke(sheet, q.path)
      else for (let r of q.rects || []) tint(sheet, q.area ? 'marked region' : 'marked', r)
    }
  }
  paint()
}
document.addEventListener('keydown', (e) => {
  if (!ready || modal.open || e.isComposing) return
  const mod = e.metaKey || e.ctrlKey,
    k = e.key.toLowerCase()
  if (e.key === 'Escape') {
    if (!pop.hidden) closePop(true)
    else if (!composer.hidden) pauseForm()
    else if (drawerButton) hideDrawers()
    else if (proof) proof.cancel()
    else if (!findbar.hidden) closeFind()
    else modeTo('text')
    return
  }
  if (drawerButton && !pop.hidden && e.key === 'Tab') {
    closePop(true)
    return
  }
  if (drawerButton && e.key === 'Tab' && pop.hidden) {
    const items = [
      ...document.querySelectorAll('.drawer button:enabled,.drawer textarea,.drawer select,.drawer input'),
    ].filter((el) => el.offsetWidth)
    if (items.length && e.shiftKey && items[0] === document.activeElement) {
      e.preventDefault()
      items.at(-1).focus()
    } else if (items.length && !e.shiftKey && items.at(-1) === document.activeElement) {
      e.preventDefault()
      items[0].focus()
    }
  }
  if (!pop.hidden || drawerButton) return
  if (e.target.closest('input,select,textarea')) return
  if (mod && k === 'f') {
    e.preventDefault()
    openFind()
    return
  }
  if (mod && k === 'z') {
    e.preventDefault()
    undo(e.shiftKey)
    return
  }
  if (!composer.hidden) return
  if (mod && ['+', '=', '-', '0'].includes(k) && viewer.contains(e.target)) {
    e.preventDefault()
    changeZoom(k === '0' ? 'auto' : lastScale + (k === '-' ? -0.15 : 0.15))
    return
  }
  if (!mod && !e.altKey && 'vcrip'.includes(k)) {
    const v = { v: 'text', c: 'comment', r: 'area', i: 'image', p: 'ink' }[k]
    if (v) modeTo(v)
  }
  if (e.key === 'ArrowLeft' && pg > 1) navigate(pg - 1, true)
  if (e.key === 'ArrowRight' && pg < pageCount) navigate(pg + 1, true)
  if (e.key === 'Enter' && mod && !e.repeat && isLive() && (S.notes.length || S.quick)) {
    e.preventDefault()
    submit()
  }
})

function findAnchor(q) {
  const r = q.rects?.[0],
    mid = r ? r[1] + r[3] / 2 : 0.5
  return paraAt(q.page, r ? r[0] + r[2] / 2 : 0.5, mid, q.key)
}
function openHelp() {
  const items = [
    [
      'BookOpen',
      '目录跳转',
      '用选择工具点目录里的标题、点线或页码即可跳转。拖选文字仍可批注。小屏幕上也可以打开左侧目录，点按较大的章节列表。',
    ],
    [
      'TextCursor',
      '在原文上批注',
      '拖选文字写批注或建议替换。按 V 选择、C 批注、R 框选、P 圈画、I 插图。右侧输入框可以对当前页或全文提意见。',
    ],
    [
      'ImagePlus',
      '先看图再采用',
      '插图默认使用 AI 位图，也可改选矢量复现、TikZ 或 Mermaid。确认候选图后再插入源文件。',
    ],
    ['FilePlus2', '插入一页', '将指针移至页间、首页前或末页后，点击插入一页。也可从批注栏的加号菜单选择位置。'],
    [
      'Search',
      '查找和撤销',
      '按 ⌘ / Ctrl + F 查找文字。按 Esc 退出工具，⌘ / Ctrl + Z 撤销未提交的批注，按住 Shift 重做。',
    ],
    [
      'Send',
      '提交与定稿',
      '需要修改时，点「提交更改」再点「确认提交」。满意后点「定稿」，核对版本并勾选确认，结束审阅后回到对话领取原文件和 PDF。',
    ],
  ]
  dialog(
    'DueDone · 审阅说明',
    items
      .map(
        (i) =>
          '<div class="helpLine">' + I(i[0]) + '<div><strong>' + i[1] + '</strong><p>' + i[2] + '</p></div></div>',
      )
      .join(''),
    [['继续审阅', closeModal, 'primary']],
  )
}
$('#helpBtn').onclick = openHelp
function exportNotes() {
  const blob = new Blob(
    [
      JSON.stringify(
        { type: 'duedone.review', schema: 1, title: server.title, ...S, active: server.active },
        null,
        2,
      ),
    ],
    { type: 'application/json' },
  )
  const a = document.createElement('a')
  a.download = 'DueDone-review-v' + S.version + '.json'
  a.href = URL.createObjectURL(blob)
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 1500)
}
$('#moreBtn').onclick = (e) => {
  if (!composer.hidden) pauseForm()
  menu(e.currentTarget, [
    ['Search', '搜索文稿', openFind],
    ['Download', '导出审阅记录', exportNotes],
    ['BookOpen', '操作说明', openHelp],
    ['SunMoon', '切换外观', toggleTheme],
  ])
  e.currentTarget.setAttribute('aria-expanded', String(!pop.hidden))
}
function centerProof() {
  if (!proof) return
  const art = proof.el.querySelector('figure'),
    s = proof.s
  viewer.scrollTo({
    top: s.offsetTop + art.offsetTop + (art.offsetHeight - viewer.clientHeight + 92) * 0.5,
    left: (viewer.scrollWidth - viewer.clientWidth) / 2,
  })
}
async function showCandidate() {
  if (proof || server.status !== 'preview') return
  const { candidate, notes, id } = server.active,
    q = notes.find((n) => n.id === candidate.note)
  const s = pageAt(q.page),
    original = s.querySelector('.pdfBase img')
  await loadImage(original)
  const url = await imageURL('figure/' + candidate.id)
  if (proof || server.active?.candidate?.id !== candidate.id) {
    releaseURL(url)
    return
  }
  if (modal.open) closeModal()
  closeFind(false)
  hideDrawers(false)
  closePop()
  modeTo('text')
  tab = 'comments'
  const previous = readingPosition()
  activate(q.page)
  updateSize(false)
  const anchor = findAnchor(q),
    replace = q.place === '替换选中区域的原图',
    r = q.rects[0]
  const cuts = replace
    ? [r[1], r[1] + r[3]]
    : Array(2).fill(q.place === '段前' ? anchor.offsetBefore : anchor.offsetAfter)
  const el = document.createElement('div')
  el.className = 'proof'
  el.innerHTML =
    '<canvas aria-hidden="true"></canvas><figure><div class="caption">位置示意，尚未重新分页　/　' +
    esc(noteName(q)) +
    ' · ' +
    esc(q.place) +
    '</div><img alt="候选插图"><figcaption>' +
    esc(q.caption) +
    '</figcaption></figure><canvas aria-hidden="true"></canvas>'
  const a = el.querySelector('img')
  a.src = url
  ;[...el.querySelectorAll('canvas')].forEach((c, i) => {
    c.width = original.naturalWidth
    const y = i ? Math.round(cuts[1] * original.naturalHeight) : 0
    c.height = i ? original.naturalHeight - y : Math.round(cuts[0] * original.naturalHeight)
    if (c.height) c.getContext('2d').drawImage(original, 0, y, c.width, c.height, 0, 0, c.width, c.height)
  })
  const bar = document.createElement('div')
  bar.className = 'proofbar glass'
  bar.setAttribute('role', 'group')
  bar.setAttribute('aria-label', '插图预览')
  bar.tabIndex = -1
  bar.innerHTML = '<small>第 ' + q.page + ' 页 · 确认插图后继续改稿</small>'
  function leave() {
    if (proof?.el !== el) return
    proof = null
    el.remove()
    bar.remove()
    s.classList.remove('previewing')
    releaseURL(url)
    hideDrawers(false)
    activate(previous.page)
    updateSize(false)
    restorePosition(previous)
    side()
    viewer.focus({ preventScroll: true })
  }
  async function decide(choice, message = '') {
    if (sending || !proof || proof.el !== el) return
    sending = true
    try {
      const next = await request('decision', { batch: id, candidate: candidate.id, choice, message })
      leave()
      await applyUpdate(next)
    } catch (e) {
      leave()
      problem(e)
    } finally {
      sending = false
    }
  }
  function adjust() {
    dialog(
      '调整插图要求',
      '<div class="field"><label for="feedback">希望这张图怎么改？</label><textarea id="feedback" maxlength="3000" required></textarea></div>',
      [
        ['取消', closeModal],
        [
          '发给 Agent',
          () => {
            const t = $('#feedback')
            if (!t.value.trim()) {
              t.focus()
              return
            }
            const body = t.value.trim()
            closeModal()
            decide('edit', body)
          },
          'primary',
        ],
      ],
      { focus: '#feedback' },
    )
  }
  for (const [text, action, css] of [
    ['暂不采用', () => decide('skip'), 'quiet'],
    ['调整要求', adjust, 'soft'],
    ['采用插图', () => decide('accept'), 'primary'],
  ]) {
    const b = document.createElement('button')
    b.textContent = text
    b.className = css
    b.onclick = action
    bar.append(b)
  }
  proof = { el, s, cancel: leave }
  s.classList.add('previewing')
  s.append(el)
  $('.floatbar').append(bar)
  side()
  cards.scrollTop = 0
  a.onload = centerProof
  centerProof()
  bar.focus({ preventScroll: true })
}
watch()
