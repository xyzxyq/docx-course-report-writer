const style = document.createElement('link')
style.rel = 'stylesheet'
style.href = '/setup.css'
document.head.append(style)

let setupStep = 0
const briefKey = () => 'duedone.form.' + ticket
const field = (name) => $('#brief').elements.namedItem(name)
const selected = (name) => field(name).value.trim()
const hasCover = () => selected('template') !== 'none'
const useTemplate = () => ['provided', 'existing'].includes(selected('template'))
const personal = () => selected('identity') === 'fill'

export function closeSetup() {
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
  $('#brief').hidden = $('.mockup').hidden = !editing
  $('#drafting').hidden = editing
  $('.setupRail nav').hidden = !editing
  if (!before) {
    for (const selector of ['.seal', '.wordmark']) {
      const element = $('.frame ' + selector).cloneNode(true)
      element.querySelector('img')?.removeAttribute('id')
      $('#setupBrand').append(element)
    }
    try {
      const theme = localStorage.getItem('review.theme')
      if (['dark', 'light'].includes(theme)) setAppearance(theme)
    } catch {}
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
    for (const button of $$('#setup [data-step]')) button.onclick = () => showStep(+button.dataset.step)
    $('#stepBack').onclick = () => showStep(setupStep === 2 && !hasCover() ? 0 : setupStep - 1)
    $('#brief').oninput = (e) => {
      if (e.target.name === 'template') field('logo').value = useTemplate() ? 'preserve' : 'none'
      warning()
      updateBrief()
    }
    $('#brief').onsubmit = (e) => {
      e.preventDefault()
      if (sending) return
      if (setupStep < 2) showStep(hasCover() ? setupStep + 1 : 2)
      else submitBrief()
    }
  }
  if (!editing) {
    try {
      sessionStorage.removeItem(briefKey())
    } catch {}
    const claimed = state.status === 'drafting'
    $('#drafting h1').textContent = claimed ? 'Agent 正在准备首稿' : '已提交写作要求'
    $('#drafting p').textContent = state.message || '等待 Agent 接收…'
    if (before?.status !== state.status) $('#drafting h1').focus()
    return
  }
  if (before?.status !== 'setup') {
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
      if (saved && !before) {
        for (const [key, val] of Object.entries(saved.values)) if (field(key)) field(key).value = val
        step = saved.step
      }
    } catch {}
    $('#setupMessage').hidden = !state.message
    $('#setupMessage').textContent = state.message
    $('#artAdvice').textContent =
      state.recommendation || '场景和复杂结构适合 AI 示意图。流程图可以直接绘制，实验图表始终依据原始数据。'
    showStep(step)
  }
  showMaterials()
  updateBrief()
}

function showStep(step) {
  if (sending || step < 0 || step > 2) return
  setupStep = step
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
  const rows = [
    ['学院系别', 'college'],
    ['专业名称', 'major'],
    ['学生姓名', 'student_name'],
    ['学生学号', 'student_id'],
    ['任课教师', 'teacher'],
  ]
  const title = esc(selected('title') || '报告题目')
  $('.paperSample').innerHTML = cover
    ? `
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
    : '<strong>' + title + '</strong><div class="sampleBody"></div>'
  $('#mockCaption').textContent = (cover ? '封面信息示意' : '正文示意') + ' · 最终排版以 PDF 为准'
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
  include(['title', 'requirements', 'length'])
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
