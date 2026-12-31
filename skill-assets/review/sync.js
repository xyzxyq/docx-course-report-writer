'use strict'
// The URL fragment never goes to the HTTP server. Keep the capability in this tab only.
let ticket = /^#[\w-]{43}$/.test(location.hash) ? location.hash.slice(1) : ''
if (ticket) history.replaceState(null, '', location.pathname)
try {
  if (ticket) sessionStorage.setItem('review.ticket', ticket)
  else ticket = sessionStorage.getItem('review.ticket') || ''
} catch {}
let server,
  cleanDraft = '',
  saveTimer,
  saving = null,
  sending = false,
  closeOnFinish = false,
  conflict = false,
  offline = false
let pendingSubmission = null
const draft = () => ({ notes: S.notes, quick: S.quick || null, edit: S.edit || null })
const snapshot = () => JSON.stringify(draft())
const dirty = () => server?.status === 'reviewing' && snapshot() !== cleanDraft
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)')

function welcome(next) {
  const opening = $('#opening')
  if (opening.hidden) return
  const dismiss = () => {
    opening.hidden = true
    opening.classList.remove('playing')
    document.removeEventListener('pointerdown', dismiss, true)
    document.removeEventListener('keydown', dismiss, true)
  }
  try {
    if (localStorage.getItem('review.welcome') === next.instance) return dismiss()
    if (next.instance) localStorage.setItem('review.welcome', next.instance)
  } catch {}
  if (reducedMotion.matches || next.status === 'finished') return dismiss()
  if (next.status === 'setup') {
    const sample = $('#proofScroll .paperStack').getBoundingClientRect()
    if (sample.height) {
      const fit = Math.min(1.06, (innerHeight * 0.74) / sample.height)
      const x = (innerWidth - sample.width) / 2 - sample.left
      const y = (innerHeight - sample.height * fit) / 2 - sample.top
      $('#proofScroll').style.setProperty('--start', `translate(${x}px, ${y}px) scale(${fit})`)
    }
  }
  opening.classList.add('playing')
  document.addEventListener('pointerdown', dismiss, true)
  document.addEventListener('keydown', dismiss, true)
  const exit = opening.getAnimations()[0]
  if (exit) exit.finished.then(dismiss, dismiss)
  else dismiss()
}

// Commit the UI change before accepting the next update. The animation can finish independently.
function turnPage(change, direction = 'stage') {
  if (reducedMotion.matches || document.hidden) return change()
  if (!document.startViewTransition) {
    change()
    const pane = direction === 'stage' ? $('body > main:not([hidden]), .frame:not([hidden])') : $('.setupScroll')
    pane?.animate?.([{ opacity: 0.3 }, { opacity: 1 }], { duration: 180, easing: 'ease-out' })
    return
  }
  root.dataset.turn = direction
  const transition = document.startViewTransition(() => {
    // Only the outgoing workspace is a snapshot. The new controls must accept input immediately.
    if (direction === 'stage') delete root.dataset.turn
    change()
  })
  return transition.updateCallbackDone
}

async function request(path, data) {
  const headers = { Authorization: 'Bearer ' + ticket }
  const upload = data instanceof File
  if (data) headers['Content-Type'] = upload ? 'application/octet-stream' : 'application/json'
  const options = {
    headers,
    method: data ? 'POST' : 'GET',
    body: upload ? data : data ? JSON.stringify(data) : null,
    cache: 'no-store',
    referrerPolicy: 'no-referrer',
  }
  // A dropped read must not strand the viewer between two versions. Writes have their own revision checks.
  for (;;) {
    try {
      const response = await fetch('/api/' + path, {
        ...options,
        signal: data && path !== 'finish' ? undefined : AbortSignal.timeout?.(25000),
      })
      if (!response.ok) {
        const value = await response.json().catch(() => null)
        const error = new Error(value?.error || '无法读取这次审阅，请重新打开会话链接。')
        error.code = response.status
        throw error
      }
      const value =
        response.status === 204 && path.startsWith('state?')
          ? null
          : response.headers.get('Content-Type')?.startsWith('image/')
            ? await response.blob()
            : await response.json()
      if (offline && !dirty() && !conflict) {
        offline = false
        warning()
      }
      return value
    } catch (error) {
      if (path.startsWith('live/') && error.code === 404) error.expiredPreview = true
      if (data || conflict || S.done || (error.code >= 400 && error.code < 500 && error.code !== 408)) throw error
      problem(new Error())
      await sleep(1300)
    }
  }
}
function warning(text = '') {
  const hint = $('#setup').hidden ? $('#saveHint') : $('#setupError')
  hint.hidden = !text
  hint.textContent = text
  if (text && (server?.version === 0 ? $('#brief').hidden : !composer.hidden || !panel.offsetWidth)) say(text)
}
function retryDraft() {
  if (offline && dirty() && !conflict && !sending) flush().catch(problem)
}
window.addEventListener('online', retryDraft)
function problem(error) {
  if (S.done) return
  $('#opening').hidden = true
  if (error.code === 409 || error.code === 401) {
    conflict = true
    if (modal.open && $('#finishCheck')) closeModal()
  }
  const message = conflict
    ? server?.version === 0
      ? '设置已更新，请刷新页面。'
      : '会话已更新。请导出本页意见，再重新打开。'
    : error.code
      ? error.message
      : '与本机服务断开，正在重连。请保留当前页面。'
  offline = !error.code
  warning(message)
  if (offline && dirty()) {
    clearTimeout(saveTimer)
    saveTimer = setTimeout(retryDraft, 1500)
  }
  if (!ready) {
    $('#tip').textContent = message
    $('#tip').hidden = false
  }
}
function rememberView() {
  if (!ready || proof) return
  try {
    sessionStorage.setItem('review.view', JSON.stringify(readingPosition()))
  } catch {}
}
function persistData() {
  if (!ready || !server) return
  try {
    rememberView()
    localStorage.setItem('review.theme', root.dataset.appearance)
  } catch {}
  if (!dirty() || conflict || sending) return
  clearTimeout(saveTimer)
  saveTimer = setTimeout(() => flush().catch(problem), 160)
}
function flush() {
  clearTimeout(saveTimer)
  if (conflict) return Promise.reject(Object.assign(new Error('会话冲突'), { code: 409 }))
  if (saving) return saving
  saving = (async () => {
    while (dirty()) {
      const current = snapshot()
      const outgoing = JSON.parse(current)
      // An already running v1 server uses vector alone to distinguish the two AI modes.
      if (!server.protocol) for (const note of [...outgoing.notes, outgoing.edit]) if (note) delete note.method
      const next = await request('draft', {
        revision: server.revision,
        base: server.version,
        draft: outgoing,
      })
      cleanDraft = current
      server = next
      offline = false
      warning()
    }
  })().finally(() => {
    saving = null
  })
  return saving
}
let setupUI
async function applyUpdate(next, initial = false) {
  if (S.done || !next || (!initial && next.seq <= server.seq)) return
  if (!initial && dirty()) {
    problem({ code: 409 })
    return
  }
  if (next.status === 'finished') return endPreview(next)
  if (modal.open && $('#finishCheck')) {
    closeOnFinish = false
    closeModal()
    say('审阅内容已更新，请重新核对后定稿')
  }
  const before = server
  if (!next.version) {
    setupUI ||= await import('/setup.js')
    server = next
    if (before && (next.status === 'setup') !== (before.status === 'setup'))
      return turnPage(() => setupUI.renderSetup(next, before))
    setupUI.renderSetup(next, before)
    return
  }
  const newVersion = initial || next.version !== before.version
  let loaded
  const newPreview = next.live?.id !== before?.live?.id
  if (!newVersion && !newPreview && next.status === 'working' && before.status === 'working' && ready) {
    server = next
    updateActivity()
    return
  }
  if (newVersion || newPreview || !ready || (next.status !== 'reviewing' && ver !== next.version)) {
    let saved
    if (initial) {
      try {
        const view = JSON.parse(sessionStorage.getItem('review.view'))
        if (Number.isInteger(view?.page) && Number.isFinite(view.top) && Number.isFinite(view.left)) {
          saved = view
          if (view.zoom === 'page' || (Number.isFinite(view.zoom) && view.zoom >= 0.55 && view.zoom <= 2.5))
            zoom = view.zoom
        }
      } catch {}
    }
    // Commit the event cursor only after the new PDF's landing page is readable.
    if (busy && newVersion) updateActivity(next.version)
    loaded = await readVersion(next.version, saved?.page || pg, next.live?.id, !initial && ready)
    loaded.saved = saved
    if (!initial && (dirty() || server !== before)) {
      loaded.release()
      return
    }
    if (before?.version === 0) {
      return turnPage(() => {
        setupUI.closeSetup()
        showReview(next, before, true, newVersion, loaded)
      })
    }
  }
  showReview(next, before, initial, newVersion, loaded)
}
function showReview(next, before, initial, newVersion, loaded) {
  clearConfirmation()
  if (proof) proof.cancel()
  if (!composer.hidden) pauseForm()
  const fresh = next.draft
  server = next
  S = { ...fresh, version: next.version, batches: next.batches, done: false }
  cleanDraft = snapshot()
  busy = next.status !== 'reviewing'
  if (initial) {
    document.title = next.title + ' · DueDone'
    $('#fileName').textContent = next.title
    $('#fileName').title = next.title
  }
  if (newVersion || busy || before?.status !== 'reviewing') {
    tab = 'comments'
    modeTo('text')
    active = null
    undoStack.length = redoStack.length = 0
  }
  if (!initial && before?.revision !== next.revision) undoStack.length = redoStack.length = 0
  quickBody.value = S.quick?.body || ''
  quickScope = S.quick?.scope ?? pg
  if (loaded) {
    if (newVersion || before?.status !== next.status) {
      hideDrawers(false)
      if (modal.open) closeModal()
    }
    openVersion(loaded)
    if (!initial && newVersion) say('修订稿 v' + next.version + ' 已就绪，可以继续批注')
    if (before?.version === 0) say('首稿已就绪，可以开始审阅')
  } else side()
  if (server.status === 'preview') showCandidate().catch(problem)
}
async function watch() {
  while (!conflict && server?.status !== 'finished') {
    try {
      if (offline && dirty()) await flush()
      const next = await request(server ? 'state?after=' + server.seq : 'state')
      if (offline) {
        offline = false
        warning()
        if (dirty()) await flush()
      }
      while (saving || (sending && next?.status !== 'finished')) await sleep(50)
      if (!conflict) {
        const initial = !server
        await applyUpdate(next, initial)
        if (initial && next) welcome(next)
      }
    } catch (e) {
      // An intermediate PDF can be superseded while it is being decoded.
      if (e.expiredPreview) continue
      problem(e)
      if (!conflict) await sleep(1300)
    }
  }
}
async function commit(action, extra) {
  if (sending || conflict || server.status !== 'reviewing') return
  sending = true
  const controls = [$('.top'), $('#editor'), panel, $('#rail')],
    prior = controls.map((n) => n.inert)
  controls.forEach((el) => (el.inert = true))
  try {
    await flush()
    const body = { base: server.version, revision: server.revision, ...extra }
    if (action === 'submit') {
      if (pendingSubmission?.revision !== server.revision || pendingSubmission?.base !== server.version)
        pendingSubmission = { ...body, id: genId() }
      body.id = pendingSubmission.id
    }
    const next = await request(action, body)
    pendingSubmission = null
    warning()
    offline = false
    await applyUpdate(next)
  } catch (e) {
    problem(e)
    return e
  } finally {
    sending = false
    controls.forEach((el, i) => (el.inert = prior[i]))
    if (server.status !== 'reviewing') hideDrawers(false)
  }
}
let confirming = null
function clearConfirmation() {
  if (!confirming) return
  confirming.classList.remove('confirming')
  confirming.innerHTML = confirming.dataset.idle
  confirming = null
}
function outsideConfirm(e) {
  if (!confirming?.contains(e.target)) clearConfirmation()
  if (e.type === 'click' && e.target === modal && $('#finishCheck')) modalEscape?.()
}
document.addEventListener('pointerdown', outsideConfirm, true)
document.addEventListener('click', outsideConfirm, true)
document.addEventListener('focusin', outsideConfirm, true)
document.addEventListener('input', clearConfirmation, true)
document.addEventListener(
  'keydown',
  (e) => {
    if (e.key === 'Escape') clearConfirmation()
    if (e.repeat && e.key === 'Enter' && (confirming || e.target.matches('#sendNow, #submit'))) e.preventDefault()
  },
  true,
)
function submit(e) {
  if (!isLive() || sending) return
  const button = e?.currentTarget || ($('#sendNow').offsetWidth ? $('#sendNow') : $('#submit'))
  if (confirming !== button) {
    clearConfirmation()
    confirming = button
    button.dataset.idle = button.innerHTML
    button.classList.add('confirming')
    button.textContent = '确认提交'
    return
  }
  clearConfirmation()
  if (!composer.hidden) {
    $('#saveNote').click()
    if (!composer.hidden) return
  }
  if (S.edit) {
    resumeEdit()
    return
  }
  if (S.quick) addQuick()
  if (S.notes.length) commit('submit', {})
}
function finish(event) {
  if (!isLive() || sending || modal.open) return
  if (!composer.hidden) pauseForm()
  event.currentTarget.focus({ preventScroll: true })
  const version = ver
  const keepDraft = !!(S.notes.length || S.edit || S.quick)
  const original =
    { docx: 'DOCX 原件', latex: 'LaTeX 源码包', typst: 'Typst 源码包' }[server.format] || '可编辑原件'
  const cancel = () => {
    if (sending) return
    closeOnFinish = false
    closeModal()
  }
  dialog(
    '定稿并结束审阅？',
    `<div id="finishDetails">
      <div class="finalFile">${I('FileText')}<div>
        <strong>${esc(server.title)}</strong>
        <p class="muted">v${version} · ${pageCount} 页 · ${original} + PDF</p>
      </div></div>
      <p>定稿后将关闭预览，Agent 会在对话中发回这两份文件。</p>
      ${keepDraft ? '<p class="draftAlert">还有未提交的意见。它们将保留为草稿，Agent 不会据此修改文稿。</p>' : ''}
    </div>
    <label class="finalCheck"><input type="checkbox" id="finishCheck" aria-describedby="finishDetails">我已核对 v${version}，${keepDraft ? '确认跳过未提交的意见' : '确认交付这一版'}</label>
    <p class="warnbox" id="finishError" role="alert"></p>`,
    [
      ['继续审阅', cancel],
      ['确认定稿', confirm, 'primary'],
    ],
    { focus: '#finishCheck', cancel },
  )
  const check = $('#finishCheck')
  const button = $('#modal .primary')
  button.disabled = true
  check.onchange = () => (button.disabled = !check.checked)
  async function confirm() {
    if (!check.checked || sending || !isLive() || version !== ver) return
    $('#finishError').textContent = ''
    closeOnFinish = true
    const inputs = $$('#modal button, #finishCheck')
    inputs.forEach((el) => (el.disabled = true))
    button.textContent = '定稿中…'
    const error = await commit('finish', { keepDraft })
    if (!error || !modal.open || S.done) return
    if (error.code) closeOnFinish = false
    inputs.forEach((el) => (el.disabled = false))
    check.checked = false
    button.disabled = true
    button.textContent = '确认定稿'
    $('#finishError').textContent = error.code
      ? error.message
      : '未收到定稿结果。请回到对话核对，或恢复连接后重试。'
    check.focus()
  }
}
function endPreview(next) {
  // A second tab may have been reading an older version when the author confirmed.
  const current = ready && assetBase === 'v/' + next.version
  const image = current && $('#sheet .pdfBase img')
  const from = image?.naturalWidth && image.getBoundingClientRect()
  server = next
  S = { ...next.draft, version: next.version, batches: next.batches, done: true }
  ready = false
  loadEpoch++
  observer.disconnect()
  try {
    sessionStorage.removeItem('review.ticket')
    sessionStorage.removeItem('review.view')
  } catch {}
  ticket = ''
  document.title = '已定稿 · DueDone'
  return turnPage(() => showReceipt(next, image, from))
}
function showReceipt(next, image, from) {
  if (modal.open) closeModal()
  closePop()
  hideDrawers(false)
  $('.frame').hidden = $('.skip').hidden = $('#setup').hidden = true
  $('#finished h1').textContent = 'v' + next.version + ' 已定稿'
  const bundle = $('#finalPage')
  if (from) {
    const stack = $('#finalPage .paperStack')
    const thumbs = $$('.thumb img')
    stack.append(image)
    // Reuse decoded pages only. The session can already be offline.
    for (const sheet of sheets()) {
      const full = sheet.querySelector('.pdfBase img')
      if (!full) continue
      const leaf = full.naturalWidth ? full : thumbs[sheet.dataset.pg - 1]
      if (leaf?.naturalWidth) stack.append(leaf)
      if (stack.childElementCount === 3) break
    }
    bundle.hidden = false
  }
  knownUrls.forEach(releaseURL)
  $('#receiptTitle').textContent = next.title
  const format = { docx: 'DOCX', latex: 'LaTeX', typst: 'Typst' }[next.format] || '原文件'
  $('#receiptFiles').textContent = (image ? pageCount + ' 页　·　' : '') + format + ' + PDF'
  $('#finished button').onclick = exportNotes
  $('#finished').hidden = false
  $('#finished h1').focus()
  if (from?.width && !reducedMotion.matches && !document.hidden) {
    const to = bundle.getBoundingClientRect()
    const transform = `translate(${from.x - to.x}px, ${from.y - to.y}px) scale(${from.width / to.width})`
    bundle.animate([{ transform }, { transform: 'none' }], {
      delay: 125, duration: 830, easing: 'cubic-bezier(.46, 0, .13, 1)', fill: 'backwards',
    })
  }
  if (closeOnFinish) {
    const receipt = $('#finished').getAnimations()[0]
    if (receipt && !document.hidden) receipt.finished.then(() => window.close(), () => window.close())
    else window.close()
  }
}
window.addEventListener('beforeunload', (e) => {
  if (!S.done && (dirty() || saving || sending)) {
    e.preventDefault()
    e.returnValue = ''
  }
})
