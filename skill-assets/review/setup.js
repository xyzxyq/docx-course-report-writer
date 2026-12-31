let setupStep = 0
const briefKey = () => 'duedone.form.' + ticket
const field = (name) => $('#brief').elements.namedItem(name)
const selected = (name) => field(name).value.trim()
const hasCover = () => selected('template') !== 'none'
const useTemplate = () => ['provided', 'existing'].includes(selected('template'))
const personal = () => selected('identity') === 'fill'
let sampleKey, layoutTimer, previewId, urls = []

function clearPreview() {
  for (const url of urls) URL.revokeObjectURL(url)
  urls = []
  previewId = null
  $('#draftOutline').replaceChildren()
  $('#draftOutline').hidden = true
  $('#proofScroll').scrollTop = 0
}

export function closeSetup() {
  clearPreview()
  clearTimeout(layoutTimer)
  $('#activity').before($('#agentHalo'))
  $('#setup').hidden = true
  $('.frame').hidden = $('.skip').hidden = false
  $('#brief').reset()
  try {
    sessionStorage.removeItem(briefKey())
  } catch {}
}

export function renderSetup(state, before) {
  const editing = state.status === 'setup'
  document.title = (editing ? '写作设置' : '准备首稿') + ' · DueDone'
  const ui = $('#setup')
  $('.frame').hidden = $('.skip').hidden = true
  ui.hidden = false
  $('#brief').hidden = !editing
  ui.classList.toggle('writing', !editing)
  ui.classList.toggle('modifying', state.status === 'drafting')
  $('#workStatus').hidden = state.status !== 'drafting'
  $('#drafting').hidden = editing
  $('.setupRail nav').hidden = !editing
  if (editing !== (before?.status === 'setup') || !before) {
    clearPreview()
    ui.classList.remove('alternate')
    sampleKey = null
    $('#toggleSample').textContent = editing ? '看样张' : '提意见'
  }
  if (!before) {
    ui.append($('#agentHalo'))
    $('#workStatus').insertAdjacentHTML('afterbegin', typingKeys)
    splitter('#setupRail', '--setup-nav', '导航栏宽度', 200, () => Math.min(310, innerWidth * 0.22))
    splitter('#mockup', '--setup-proof', '样张宽度', 300, () => Math.min(840, innerWidth * 0.78 - 380), true)
    splitter('#drafting', '--setup-notes', '写作意见栏宽度', 270, () => Math.min(500, innerWidth * 0.34), true)
    $('#bodyTab').onclick = () => showCover(false)
    $('#coverTab').onclick = () => showCover(true)
    $('#readSize').onclick = () => {
      const button = $('#readSize')
      const large = button.getAttribute('aria-pressed') !== 'true'
      button.setAttribute('aria-pressed', String(large))
      button.title = large ? '还原页面比例' : '放大文字，自动换行'
      button.innerHTML = I(large ? 'Scan' : 'ZoomIn')
    }
    $('#toggleSample').onclick = () => turnPage(() => {
      const alt = ui.classList.toggle('alternate')
      $('#toggleSample').textContent = server.status === 'setup'
        ? alt ? '返回设置' : '看样张'
        : alt ? '返回文稿' : '提意见'
    })
    $('#guidance').oninput = guideButton
    $('#guideForm').onsubmit = sendGuidance
    for (const selector of ['.seal', '.wordmark']) {
      const element = $('.frame ' + selector).cloneNode(true)
      element.querySelector('img')?.removeAttribute('id')
      $('#setupBrand').append(element)
    }
    const themeButton = $('#setupTheme')
    themeButton.innerHTML = $('#themeBtn').innerHTML
    themeButton.onclick = () => {
      toggleTheme()
      themeButton.innerHTML = $('#themeBtn').innerHTML
      try {
        localStorage.setItem('review.theme', root.dataset.appearance)
      } catch {}
    }
    for (const container of $$('[data-material]')) initPicker(container)
    for (const button of $$('#setup [data-step]')) button.onclick = () => goStep(+button.dataset.step)
    $('#stepBack').onclick = () => goStep(setupStep === 2 && !hasCover() ? 0 : setupStep - 1)
    $('#brief').oninput = (e) => {
      if (e.target.name === 'template') field('logo').value = useTemplate() ? 'preserve' : 'none'
      warning()
      updateBrief()
    }
    $('#brief').onsubmit = (e) => {
      e.preventDefault()
      if (sending) return
      if (setupStep < 2) goStep(hasCover() ? setupStep + 1 : 2)
      else submitBrief()
    }
  }
  if (!before || (editing && before.status !== 'setup')) {
    const form = state.form
    $('#brief').reset()
    for (const [key, val] of Object.entries(form)) {
      if (!['ai', 'vector', 'style'].includes(key) && field(key)) field(key).value = val
    }
    if (form.style) {
      field('style').value = form.style
      if (!selected('style')) {
        field('style').value = 'custom'
        field('customStyle').value = form.style
      }
    }
    if (!form.identity && (form.student_name || form.student_id)) field('identity').value = 'fill'
    if (useTemplate() && !form.logo) field('logo').value = 'preserve'
    if (form.ai === true) field('ai').value = 'on'
    if (form.vector === true) field('art').value = 'ai_vector'
    if (form.count && form.count !== 'auto') field('quantity').value = 'exact'
    else field('count').value = 1
    let step = 0
    try {
      const saved = JSON.parse(sessionStorage.getItem(briefKey()))
      if (editing && saved && !before) {
        for (const [key, val] of Object.entries(saved.values)) if (field(key)) field(key).value = val
        step = saved.step
      }
    } catch {}
    $('#setupMessage').hidden = !state.message
    $('#setupMessage').textContent = state.message
    $('#artAdvice').textContent =
      state.recommendation || '场景和复杂结构适合 AI 示意图。流程图可以直接绘制，实验图表始终依据原始数据。'
    if (editing) showStep(step)
  }
  if (!editing) {
    clearTimeout(layoutTimer)
    try {
      sessionStorage.removeItem(briefKey())
    } catch {}
    if (!before || before.status === 'setup') {
      coverSample()
      showCover(false)
      templateSample(state.typesetting || {})
    }
    renderWriting(state, before)
    return
  }
  showMaterials()
  updateBrief()
}

function goStep(step) {
  if (step !== setupStep && !sending) turnPage(() => showStep(step), step > setupStep ? 'next' : 'back')
}

function showStep(step) {
  if (sending || step < 0 || step > 2) return
  setupStep = step
  showCover(step === 1)
  warning()
  $$('#brief section').forEach((section, i) => (section.hidden = i !== step))
  for (const button of $$('#setup [data-step]')) {
    if (+button.dataset.step === step) button.setAttribute('aria-current', 'step')
    else button.removeAttribute('aria-current')
  }
  $('#stepBack').hidden = step === 0
  $('#stepNext').innerHTML = (step === 2 ? '确认并开始写作' : '继续') + I('ArrowRight')
  $('.setupScroll').scrollTop = 0
  $('#brief section:not([hidden]) h1').focus({ preventScroll: true })
  updateBrief()
}

function updateBrief() {
  const cover = hasCover(),
    ai = selected('ai') === 'on'
  $('#setup [data-step="1"]').hidden = !cover
  $('#steps').textContent = (cover ? setupStep + 1 : setupStep === 2 ? 2 : 1) + ' / ' + (cover ? 3 : 2)
  field('customStyle').parentElement.hidden = selected('style') !== 'custom'
  field('logo').querySelector('[value=preserve]').hidden = !useTemplate()
  $('[data-material=template]').hidden = !useTemplate()
  $('[data-material=logo]').hidden = selected('logo') !== 'provided'
  $('#officialTip').hidden = selected('logo') !== 'official'
  $('#identityFields').hidden = !personal()
  $('.artOptions').hidden = !ai
  field('count').parentElement.hidden = selected('quantity') !== 'exact'
  field('vector_format').parentElement.hidden = selected('art') !== 'ai_vector'
  coverSample()
  refreshSample()
  const chosen = (name) => field(name).selectedOptions[0].textContent
  const fmt = { latex: 'LaTeX', docx: 'DOCX', typst: 'Typst' }[selected('format')]
  const style = selected('style') === 'custom' ? selected('customStyle') : selected('style')
  const summary = [fmt + ' + PDF', style, selected('length'), chosen('template')]
  if (cover) summary.push('校徽 · ' + chosen('logo'), personal() ? '按填写的信息署名' : '姓名、学号先占位')
  $('#summary').textContent = summary.filter(Boolean).join('　/　')
  try {
    const values = Object.fromEntries(new FormData($('#brief')))
    if (!personal() || !cover) {
      delete values.student_name
      delete values.student_id
    }
    sessionStorage.setItem(briefKey(), JSON.stringify({ values, step: setupStep }))
  } catch {}
}

function showCover(cover) {
  $('.paperSample').hidden = !cover
  $('#writingPaper').hidden = cover
  $('#layoutInfo').hidden = cover || $('#writingPaper').classList.contains('facsimile')
  $('#coverTab').setAttribute('aria-pressed', String(cover))
  $('#bodyTab').setAttribute('aria-pressed', String(!cover))
  $('#proofScroll').scrollTop = 0
}

function coverSample() {
  $('#coverTab').hidden = !hasCover()
  if (!hasCover() && !$('.paperSample').hidden) showCover(false)
  const rows = [
    ['学院系别', 'college'],
    ['专业名称', 'major'],
    ['学生姓名', 'student_name'],
    ['学生学号', 'student_id'],
    ['任课教师', 'teacher'],
  ]
  const title = esc(selected('title') || '报告题目')
  $('.paperSample').innerHTML = `
    <span>${esc(selected('school'))}</span>
    <strong>《${esc(selected('course') || '课程名称')}》</strong><b>课程报告</b>
    <p>${title}</p><dl>${rows
      .map(
        ([key, name]) =>
          '<div><dt>' +
          key +
          '</dt><dd>' +
          esc(!personal() && name.startsWith('student_') ? '' : selected(name)) +
          '</dd></div>',
      )
      .join('')}</dl>
    <small>${esc(selected('date'))}</small>`
}

async function setupAction(action, payload, query = '') {
  if (sending || conflict || server.status !== 'setup') return false
  const version = server.revision
  sending = true
  warning()
  $('#stepNext').disabled = true
  $('#brief').setAttribute('aria-busy', 'true')
  try {
    const next = await request(action + query, query ? payload : { revision: version, ...payload })
    await applyUpdate(next)
    return true
  } catch (e) {
    if (e.code === 409 || e.code === 401) problem(e)
    else warning(e.code ? e.message : '未能连接本机服务，请保留页面并重试。')
    return false
  } finally {
    sending = false
    $('#stepNext').disabled = false
    $('#brief').removeAttribute('aria-busy')
  }
}

function initPicker(container) {
  const role = container.dataset.material
  const title = { reference: '添加参考文件', template: '添加模板或现稿', logo: '添加校徽' }[role]
  const accept = { template: '.docx,.dotx,.pdf,.tex,.typ,.zip,.odt,.doc,.png,.jpg,.jpeg,.webp', logo: '.png,.jpg,.jpeg,.webp,.svg,.pdf' }
  container.innerHTML = `<ul></ul><div class="fileActions">
    <button type="button" class="pick">${I('Plus')}${title}</button>
    ${server.canLink ? '<button type="button" class="attachLocal">' + I('FileSearch') + '项目路径</button>' : ''}
    <input type="file" aria-label="${title}" hidden ${role === 'reference' ? 'multiple' : ''}>
    </div><div class="linkFile" hidden><input type="text" aria-label="项目文件路径" placeholder="项目内路径，如 docs/作业要求.pdf"><button type="button" class="soft">添加</button></div>`
  if (role === 'template') {
    const hint = document.createElement('small')
    hint.textContent = '可用图片或 PDF 说明版式。沿用现稿时请提供可编辑文件。'
    container.append(hint)
  }
  const picker = container.querySelector('input[type=file]')
  if (accept[role]) picker.accept = accept[role]
  container.querySelector('.pick').onclick = () => picker.click()
  const local = container.querySelector('.linkFile'),
    path = local.querySelector('input')
  const toggle = container.querySelector('.attachLocal')
  if (toggle)
    toggle.onclick = () => {
      local.hidden = !local.hidden
      if (!local.hidden) path.focus()
    }
  local.querySelector('button').onclick = async () => {
    if (await setupAction('link', { role, path: path.value.trim() })) {
      path.value = ''
      local.hidden = true
    }
  }
  path.onkeydown = (e) => {
    if (e.key === 'Enter' && !e.isComposing) {
      e.preventDefault()
      local.querySelector('button').click()
    }
  }
  async function addFiles(files) {
    for (const f of files) {
      if (f.size > 32 * 1024 * 1024) return warning('单份文件限 32 MB，可改用项目路径。')
      if (
        !(await setupAction(
          'upload',
          f,
          '?' + new URLSearchParams({ role, name: f.name, revision: server.revision }),
        ))
      )
        return
    }
  }
  picker.onchange = () => {
    addFiles(Array.from(picker.files))
    picker.value = ''
  }
  const drop = container.closest('.briefBox') || container
  drop.ondragover = (e) => {
    if (e.dataTransfer.types.includes('Files')) {
      e.preventDefault()
      drop.classList.add('over')
    }
  }
  drop.ondragleave = () => drop.classList.remove('over')
  drop.ondrop = (e) => {
    e.preventDefault()
    drop.classList.remove('over')
    addFiles(Array.from(e.dataTransfer.files))
  }
}

function showMaterials() {
  for (const container of $$('[data-material]')) {
    const items = server.materials.filter((m) => m.role === container.dataset.material)
    const list = container.querySelector('ul')
    list.replaceChildren()
    for (const item of items) {
      const row = document.createElement('li')
      row.innerHTML =
        I('FileText') +
        '<span>' +
        esc(item.name) +
        '</span><small>' +
        (item.linked ? '项目文件' : Math.ceil(item.size / 1024) + ' KB') +
        '</small><button type="button" class="iconbtn" aria-label="移除 ' +
        esc(item.name) +
        '">' +
        I('X') +
        '</button>'
      row.querySelector('button').onclick = () => setupAction('remove', { id: item.id })
      list.append(row)
    }
    container.querySelector('.fileActions').hidden = items.length > 0 && container.dataset.material !== 'reference'
  }
}

function submitBrief() {
  const form = {
    format: selected('format'),
    style: selected('style'),
    template: selected('template'),
    identity: hasCover() ? selected('identity') : 'placeholder',
    logo: hasCover() ? selected('logo') : 'none',
    diagram: selected('diagram'),
    ai: selected('ai') === 'on',
  }
  const include = (names) => {
    for (const n of names) if (selected(n)) form[n] = selected(n)
  }
  include(['title', 'requirements', 'layout', 'length'])
  if (form.style === 'custom') form.style = selected('customStyle')
  const need = (step, selector, message) => {
    showStep(step)
    warning(message)
    $(selector)?.focus()
  }
  if (
    !form.title &&
    !form.requirements &&
    !server.materials.some((m) => m.role === 'reference' || (useTemplate() && m.role === 'template'))
  )
    return need(0, '[name=title]', '请填写主题或要求，也可以直接添加作业材料。')
  if (!form.style) return need(0, '[name=customStyle]', '请描述写作风格。')
  if (useTemplate() && !server.materials.some((m) => m.role === 'template'))
    return need(0, '[data-material=template] .pick', '请添加模板或现稿。')
  if (hasCover()) {
    include(['school', 'college', 'major', 'course', 'teacher', 'date'])
    if (personal()) include(['student_name', 'student_id'])
    if (form.logo === 'official' && !form.school) return need(1, '[name=school]', '查找校徽需要学校全称。')
    if (form.logo === 'provided' && !server.materials.some((m) => m.role === 'logo'))
      return need(1, '[data-material=logo] .pick', '请添加校徽文件。')
  }
  if (form.ai) {
    form.count = selected('quantity') === 'auto' ? 'auto' : Number(selected('count'))
    if (form.count !== 'auto' && (!Number.isSafeInteger(form.count) || form.count < 1))
      return need(2, '[name=count]', '张数请填写正整数。')
    form.vector = selected('art') === 'ai_vector'
    if (form.vector) include(['vector_format'])
  }
  setupAction('intake', { form })
}

function refreshSample() {
  const values = { requirements: selected('requirements'), layout: selected('layout') }
  const key = JSON.stringify([values, selected('title'), selected('template')])
  if (sampleKey === key) return
  sampleKey = key
  clearTimeout(layoutTimer)
  if (!values.requirements && !values.layout) return templateSample({})
  layoutTimer = setTimeout(async () => {
    try {
      const rules = await request('layout', values)
      if (server.status === 'setup' && key === sampleKey) templateSample(rules)
    } catch {
      if (server.status === 'setup' && key === sampleKey) {
        sampleKey = null
        $('#mockCaption').textContent = '样张未更新，请检查本机服务后重试。'
      }
    }
  }, $('#writingPaper').firstChild ? 160 : 0)
}

function templateSample(rules) {
  const paper = $('#writingPaper')
  const faces = { 宋体: 'SimSun, "Songti SC", serif', 黑体: 'SimHei, "Heiti SC", sans-serif',
    楷体: 'KaiTi, "Kaiti SC", serif', 仿宋: 'FangSong, STFangsong, serif', 微软雅黑: '"Microsoft YaHei", sans-serif' }
  const sizes = { 9: '小五', 10.5: '五号', 12: '小四', 14: '四号', 15: '小三', 16: '三号', 18: '小二', 22: '二号' }
  const descriptions = {}
  const scaled = (pt) => 'calc(' + pt + ' * var(--point))'
  for (const [name, pt] of Object.entries({ body: 10.5, h1: 16, h2: 14, h3: 12 })) {
    const font = rules[name]?.font || (name === 'body' ? '宋体' : '黑体')
    const size = rules[name]?.size || pt
    descriptions[name] = font + ' ' + (sizes[size] || size + ' pt')
    paper.style.setProperty('--' + name + '-font', '"Times New Roman", "' + font + '", ' + (faces[font] || 'serif'))
    paper.style.setProperty('--' + name + '-size', scaled(size))
  }
  const { line = 1.25, indent = 2, margin = 2.54 } = rules
  const leading = line + (line > 3 ? ' 磅' : ' 倍')
  paper.style.setProperty('--leading', line > 3 ? scaled(line) : line)
  paper.style.setProperty('--indent', indent + 'em')
  paper.style.setProperty('--margin', (margin / 21) * 100 + '%')
  paper.classList.remove('facsimile')
  paper.innerHTML = '<h2 class="h1">' + esc(selected('title') || '第一章　研究背景') + '</h2>' +
    '<h3 class="h2">1.1　研究问题</h3>' +
    '<p>本节说明研究对象和需要回答的问题。正文的字体、字号和行距会随版式要求变化，可以在这里检查段落的疏密和首行缩进。</p>' +
    '<h3 class="h2">1.2　版式示例</h3><h4 class="h3">1.2.1　标题与正文</h4>' +
    '<p>下表列出样张采用的格式。未指定的项目沿用内置版式，正式文稿将按核对后的要求排版。</p>' +
    tableHTML({ caption: '表 1.1　样张排版参数', header: ['项目', '格式'], rows: [
      ['一级标题', descriptions.h1], ['二级标题', descriptions.h2], ['三级标题', descriptions.h3],
      ['正文', descriptions.body], ['行距', leading], ['首行缩进', indent + ' 字符'], ['页边距', margin + ' cm'],
    ] })
  $('#bodyTab').textContent = '正文样张'
  $('#previewKind').textContent = 'A4 · 版式示意'
  $('#layoutInfo').textContent = '正文 ' + descriptions.body + '　' + leading + '行距　页边距 ' + margin + ' cm'
  $('#mockCaption').textContent = useTemplate()
    ? '当前为格式示意，附件由 Agent 核对后展示。'
    : (Object.keys(rules).length ? '已按识别结果排版，未指定的项目沿用默认值。'
      : selected('layout') ? '这些要求需由 Agent 核对，暂用内置版式示意。' : '当前使用内置版式，可直接用文字描述要求。')
}

function tableHTML(value) {
  const row = (cells, tag) => '<tr>' + cells.map((s) => '<' + tag + '>' + esc(s) + '</' + tag + '>').join('') + '</tr>'
  return '<div class="tableScroll"><table><caption>' + esc(value.caption) + '</caption><thead>' +
    row(value.header, 'th') + '</thead><tbody>' + value.rows.map((cells) => row(cells, 'td')).join('') +
    '</tbody></table></div>'
}

function blockHTML([kind, value]) {
  if (kind === 'p') return '<p>' + esc(value) + '</p>'
  if (kind === 'table') return tableHTML(value)
  if (kind === 'code') return '<figure><figcaption>' + esc(value.caption) + '</figcaption><pre>' + esc(value.text) + '</pre></figure>'
  if (kind === 'figure') {
    const image = value.image
      ? '<img data-image="' + value.image + '" alt="' + esc(value.caption) + '" width="' + value.size[0] +
        '" height="' + value.size[1] + '" style="width:' + (value.width / 21) * 100 + 'cqw">'
      : '<span>插图待补充</span>'
    return '<figure>' + image + '<figcaption>' + esc(value.caption) + '</figcaption></figure>'
  }
  if (kind === 'pagebreak') return '<hr>'
  if (kind === 'references') return '<p>参考文献待编排</p>'
  const tag = { h1: 'h2', h2: 'h3', h3: 'h4' }[kind]
  return '<' + tag + ' class="' + kind + '">' + esc(value) + '</' + tag + '>'
}

async function readSketch(id) {
  const path = 'live/' + id + '/'
  const current = () => server.status === 'drafting' && id === server.live?.id
  try {
    const { blocks, sample } = await request(path + 'pages')
    if (!current()) return
    const paper = $('#writingPaper')
    const html = sample
      ? Array.from({ length: sample }, (_, i) => '<img data-image="' + (i + 1) + '" alt="模板第 ' + (i + 1) + ' 页">').join('')
      : blocks.map(blockHTML).join('')
    const first = !previewId || paper.classList.contains('facsimile') !== Boolean(sample)
    const scroll = $('#proofScroll').scrollTop
    clearPreview()
    previewId = id
    paper.classList.toggle('facsimile', Boolean(sample))
    paper.innerHTML = html
    if (first && !sample && mobile() && $('#readSize').getAttribute('aria-pressed') === 'false') $('#readSize').click()
    if (first) {
      showCover(false)
      revealChange(paper)
    } else $('#proofScroll').scrollTop = scroll
    $('#bodyTab').textContent = sample ? '模板样张' : '写作中'
    $('#previewKind').textContent = sample ? '模板预览' : paper.textContent.replace(/\s/g, '').length + ' 字'
    $('#layoutInfo').hidden = Boolean(sample) || paper.hidden
    const outline = $('#draftOutline')
    for (const heading of paper.querySelectorAll('h2, h3')) {
      const b = document.createElement('button')
      b.textContent = heading.textContent
      b.className = heading.className
      b.onclick = () => {
        showCover(false)
        heading.scrollIntoView({ block: 'start' })
      }
      outline.append(b)
    }
    outline.hidden = !outline.childElementCount
    previewHint()
    for (const img of paper.querySelectorAll('img')) {
      const blob = await request(path + 'page-' + img.dataset.image + '.png')
      if (!current()) return
      img.src = URL.createObjectURL(blob)
      urls.push(img.src)
    }
  } catch (e) {
    if (current() && !e.expiredPreview) $('#mockCaption').textContent = '预览加载失败，请刷新页面。'
  }
}

function previewHint() {
  const phase = server.live?.phase
  if (phase === 'error') $('#mockCaption').textContent = '本次更新失败，已保留上次画面。请检查草稿和图片后重新保存。'
  else if (phase === 'building') $('#mockCaption').textContent = '正在更新预览…'
  else if (previewId) $('#mockCaption').textContent = $('#writingPaper').classList.contains('facsimile')
    ? '仅展示模板前 3 页。' : '正文随保存更新，字体和分页以导出的 PDF 为准。'
}

function guideButton() {
  $('#guideForm button').disabled = !$('#guidance').value.trim() || sending || server.status !== 'drafting'
}

async function sendGuidance(e) {
  e.preventDefault()
  const input = $('#guidance')
  const message = input.value.trim()
  if (sending || server.status !== 'drafting' || !message) return
  sending = true
  guideButton()
  $('#guideError').hidden = true
  try {
    const next = await request('guidance', { revision: server.revision, after: server.guidance.length, message })
    if (input.value.trim() === message) input.value = ''
    await applyUpdate(next)
  } catch (err) {
    $('#guideError').hidden = false
    $('#guideError').textContent = err.code ? err.message : '未能提交，连接恢复后请重试。'
  } finally {
    sending = false
    guideButton()
  }
}

function revealChange(element) {
  if (!reducedMotion.matches && !document.hidden)
    element.animate([{ opacity: .3, transform: 'translateY(5px)' }, { opacity: 1, transform: 'none' }],
      { duration: 250, easing: getComputedStyle(root).getPropertyValue('--ease') })
}

function renderWriting(state, before) {
  $('#workStatus').title = state.message || ''
  if (!before || state.step !== before.step) {
    $('#workStep').textContent = state.step ? 'Step ' + state.step : ''
    $('.stepTrack').hidden = !state.step
    const [n, total] = (state.step || '0/1').split('/')
    $('.stepTrack i').style.transform = 'scaleX(' + n / total + ')'
    if (before && state.step) revealChange($('#workStep'))
  }
  if (state.message !== before?.message || state.status !== before?.status) {
    $('#draftMessage').textContent = state.message || '写作要求已提交，等待 Agent 接收…'
    if (before) revealChange($('#draftMessage'))
  }
  $('#guideForm').hidden = !state.guidance
  if (state.status !== before?.status) $('#drafting h1').focus({ preventScroll: true })
  const notes = state.guidance || []
  if (state.acknowledged !== before?.acknowledged || notes.length !== before?.guidance?.length) {
    const history = $('#guideHistory')
    history.innerHTML = notes.map((note, i) => '<li><small>' +
      (i < state.acknowledged ? I('CircleCheck') + '已处理' : I('Clock') + '待处理') +
      '</small><p>' + esc(note) + '</p></li>').join('')
    if (before?.guidance) notes.forEach((note, i) => {
      if (i >= before.guidance.length) revealChange(history.children[i])
      else if (i >= before.acknowledged && i < state.acknowledged) revealChange(history.children[i].firstChild)
    })
  }
  guideButton()
  previewHint()
  if (state.live?.id && state.live.id !== before?.live?.id) readSketch(state.live.id)
}
