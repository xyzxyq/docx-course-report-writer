// Real same-tab intake, local material handoff and page insertion. Same prerequisites as live_review_browser.cjs.
const { chromium } = require('playwright')
const { execFileSync } = require('node:child_process')
const fs = require('node:fs')
const path = require('node:path')
const assert = require('node:assert/strict')
const cwd = path.resolve(__dirname, '..')
const temp = fs.mkdtempSync(path.join(require('node:os').tmpdir(), 'duedone-setup-'))
const session = path.join(temp, 'review')
const project = path.join(temp, 'project')
const run = (...args) => execFileSync(process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3'), ['-B', ...args], { cwd, encoding: 'utf8' })
const call = (cmd, ...args) => JSON.parse(run('scripts/live_review.py', cmd, '--session', session, ...args))
const sample = path.join(cwd, 'examples/feedback/draft.docx')

async function verify(page) {
  const error = []
  const prefill = path.join(temp, 'prefill.json')
  fs.mkdirSync(project)
  fs.writeFileSync(
    prefill,
    JSON.stringify({ title: '会议室预约系统的时段冲突判定', course: '软件开发实践', format: 'docx' }),
  )
  fs.copyFileSync(path.join(cwd, 'examples/sample-report/results.csv'), path.join(project, '验证数据.csv'))
  const ready = call(
    'setup',
    '--no-open',
    '--prefill',
    prefill,
    '--project-root',
    project,
    '--output',
    path.join(temp, 'final'),
  )
  const addr = new URL(ready.url)
  page.on('pageerror', (e) => error.push(e.message))
  page.on('request', (r) => {
    if (r.url().startsWith('http') && new URL(r.url()).origin !== addr.origin) error.push('external request')
  })
  page.setDefaultTimeout(8000)
  const shot = async (name) => {
    if (!process.env.REVIEW_SHOTS) return
    await page.waitForSelector('#toast.visible', { state: 'detached' })
    await page.waitForTimeout(250)
    await page.screenshot({ path: path.join(process.env.REVIEW_SHOTS, name + '.png') })
  }
  const sync = async () => page.waitForFunction(() => !sending && !saving && !dirty())
  const next = async () => page.click('#stepNext')
  const width = async (id) => (await page.locator('#' + id).boundingBox()).width
  async function halo(region) {
    const light = page.locator('#agentHalo')
    await page.waitForFunction((opacity) => getComputedStyle(document.querySelector('#agentHalo')).opacity === opacity,
      region ? '1' : '0')
    if (region) assert.deepEqual(await light.boundingBox(), await page.locator(region).boundingBox())
  }
  async function resize(id, dx) {
    const grip = page.locator('#' + id + ' .splitGrip')
    const { x, y, width: w, height: h } = await grip.boundingBox()
    const initial = await width(id)
    await page.mouse.move(x + w / 2, y + h / 2)
    await page.mouse.down()
    await page.mouse.move(x + w / 2 + dx, y + h / 2, { steps: 5 })
    await page.mouse.up()
    assert.ok(Math.abs((await width(id)) - initial - Math.abs(dx)) < 2)
    await grip.press(dx < 0 ? 'ArrowLeft' : 'ArrowRight')
    assert.ok((await width(id)) > initial + Math.abs(dx))
    await grip.dblclick()
    assert.equal(await width(id), initial)
  }
  // An ordinary tab with previous history cannot be closed by the review script.
  await page.addInitScript(() => {
    window.motion = []
    document.addEventListener('animationstart', (e) => {
      if (['turnSample', 'dockSample', 'turnIn', 'layDown', 'receipt'].includes(e.animationName))
        window.motion.push([e.animationName, document.documentElement.dataset.turn])
    })
  })
  await page.goto('data:text/html,<title>Previous page</title>')
  await page.goto(ready.url)
  await page.waitForSelector('#brief')
  await page.waitForSelector('#opening', { state: 'hidden' })
  for (const expected of ['turnSample', 'dockSample'])
    assert.ok(await page.evaluate((name) => motion.some(([actual]) => actual === name), expected))
  const reopened = await page.context().newPage()
  await reopened.goto(ready.url)
  await reopened.waitForSelector('#brief')
  assert.ok(await reopened.locator('#opening').isHidden())
  await reopened.close()
  assert.equal(await page.inputValue('[name=course]'), '软件开发实践')
  await page.fill('#requirements', '根据原始数据说明边界条件，保留原来的表格。')
  await page.fill('[name=layout]', '正文小四宋体，一级标题黑体三号，1.5 倍行距，页边距 2.5 cm')
  await page.getByText(/正文 宋体 小四.*1.5 倍行距/).waitFor()
  await shot('template')
  await resize('setupRail', 40)
  await resize('mockup', -60)
  await page.setViewportSize({ width: 390, height: 844 })
  await page.click('#toggleSample')
  await page.waitForSelector('#writingPaper')
  await shot('template-mobile')
  await page.click('#readSize')
  const textSize = () => page.locator('#writingPaper p').first().evaluate((el) => parseFloat(getComputedStyle(el).fontSize))
  assert.ok(await textSize() >= 14)
  await page.click('#readSize')
  await page.click('#toggleSample')
  await page.setViewportSize({ width: 1440, height: 900 })
  await page.selectOption('[name=template]', 'provided')
  await page.setInputFiles('[data-material=template] [type=file]', sample)
  await page.waitForSelector('[data-material=template] li')
  await page.click('[data-material=reference] .attachLocal')
  await page.fill('[data-material=reference] .linkFile input', '验证数据.csv')
  await page.keyboard.press('Enter')
  await page.waitForSelector('[data-material=reference] li')
  await page.reload()
  await page.waitForSelector('#brief')
  assert.ok(await page.locator('#opening').isHidden())
  assert.equal(await page.locator('#brief li').count(), 2)
  assert.match(await page.inputValue('#requirements'), /保留原来的表格/)
  await next()
  await page.waitForSelector('.paperSample')
  await page.waitForFunction(() => motion.some(([name, dir]) => name === 'turnIn' && dir === 'next'))
  await page.click('#stepBack')
  await page.waitForFunction(() => motion.some(([name, dir]) => name === 'turnIn' && dir === 'back'))
  await next()
  await page.waitForSelector('.paperSample')
  assert.ok(await page.evaluate(() => document.activeElement === document.querySelector('#brief section:not([hidden]) h1')))
  await page.selectOption('[name=logo]', 'official')
  await page.click('[name=identity][value=fill]')
  await page.fill('[name=student_name]', '测试姓名')
  await page.fill('[name=student_id]', '0001')
  await page.click('[name=identity][value=placeholder]')
  await next()
  await page.click('[name=ai][value=on]')
  assert.equal(await page.inputValue('[name=art]'), 'ai_bitmap')
  await page.selectOption('[name=art]', 'ai_vector')
  await page.selectOption('[name=quantity]', 'exact')
  await page.fill('[name=count]', '2')
  await page.click('[name=ai][value=off]')
  await page.selectOption('[name=diagram]', 'mermaid')
  await next()
  await page.waitForSelector('#setupError')
  assert.match(await page.innerText('#setupError'), /学校全称/)
  assert.equal(call('status').status, 'setup')
  await page.fill('[name=school]', '示例大学')
  await next()
  await next()
  await page.waitForSelector('#drafting')
  assert.ok(await page.isHidden('#workStatus'))
  await halo(null)
  const event = call('wait', '--timeout', '3')
  assert.equal(event.event, 'intake.submitted')
  const form = JSON.parse(fs.readFileSync(event.intake))
  assert.deepEqual(event.answers, form)
  assert.equal(form.ai, false)
  assert.equal(form.diagram, 'mermaid')
  assert.equal(form.logo, 'official')
  assert.equal(form.school, '示例大学')
  for (const key of ['student_name', 'student_id', 'count', 'vector']) assert.equal(key in form, false)
  const template = form.materials.find((m) => m.role === 'template')
  assert.deepEqual(fs.readFileSync(template.path), fs.readFileSync(sample))
  assert.equal(
    fs.realpathSync(form.materials.find((m) => m.role === 'reference').path),
    fs.realpathSync(path.join(project, '验证数据.csv')),
  )
  run('scripts/report_intake.py', event.intake)
  call('progress', '--message', '正在检查模板与目录')
  await page.getByText('正在检查模板与目录').waitFor()
  await page.waitForSelector('#workStatus .typingKeys')
  assert.equal(await page.textContent('#workStep'), '')
  await halo('#mockup')
  assert.equal(await page.locator('#agentHalo').evaluate((el) => getComputedStyle(el, '::before').animationName), 'flowLight')
  assert.equal(form.typesetting.body.size, 12)
  call('progress', '--message', '请核对模板', '--source', path.join(cwd, 'docs/sample-report.pdf'))
  await page.waitForSelector('#writingPaper.facsimile img[src]')
  await halo('#mockup')
  const work = path.join(temp, 'writing')
  fs.cpSync(path.join(cwd, 'examples/sample-report'), work, { recursive: true })
  const md = path.join(work, 'report-draft.md')
  call('progress', '--step', '3/9', '--message', '正在核对预约时间轴与边界条件', '--source', md)
  await page.getByText('Step 3/9').waitFor()
  await page.waitForFunction(() => document.querySelector('#writingPaper figure img')?.naturalWidth > 0)
  assert.equal(await page.locator('#writingPaper tbody tr').count(), 7)
  await page.fill('#guidance', '请先解释申请覆盖已有预约的情况，再给出代码。')
  await page.click('#guideForm button')
  await page.getByText('待处理', { exact: true }).waitFor()
  await shot('setup-drafting')
  await resize('drafting', -40)
  await halo('#mockup')
  await page.setViewportSize({ width: 390, height: 844 })
  await page.reload()
  await page.waitForSelector('#writingPaper figure img[src]')
  await halo('#mockup')
  assert.equal(await page.textContent('#workStep'), 'Step 3/9')
  assert.ok(await textSize() >= 14)
  await shot('writing-mobile')
  await page.click('#toggleSample')
  await page.waitForSelector('#guideHistory li')
  await page.click('#setupTheme')
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await halo('#drafting')
  assert.equal(await page.locator('#agentHalo').evaluate((el) => getComputedStyle(el, '::before').animationName), 'none')
  await shot('writing-feedback-dark')
  await page.emulateMedia({ reducedMotion: 'no-preference' })
  await page.click('#setupTheme')
  await page.click('#toggleSample')
  await page.setViewportSize({ width: 1440, height: 900 })
  await page.reload()
  await page.waitForSelector('#writingPaper figure img[src]')
  await page.click('#draftOutline button:last-child')
  const top = await page.locator('#proofScroll').evaluate((el) => el.scrollTop)
  assert.ok(top > 0)
  fs.appendFileSync(md, '\n\n覆盖条件 <img src=x onerror=alert(1)>\n')
  await page.getByText(/覆盖条件 <img/).waitFor()
  assert.equal(await page.locator('#writingPaper img').count(), 1)
  assert.ok(Math.abs((await page.locator('#proofScroll').evaluate((el) => el.scrollTop)) - top) < 3)
  assert.equal(call('progress', '--message', '核对写作意见').through, 1)
  call('progress', '--message', '已补充覆盖条件', '--ack', '1')
  await page.getByText('已处理', { exact: true }).waitFor()
  call('first', '--source', template.path)
  await page.waitForSelector('#sheet[aria-busy=false]')
  await halo(null)
  assert.ok(await page.isHidden('#workStatus'))
  await resize('rail', 36)
  await resize('panel', -50)
  assert.equal(await page.evaluate(() => pg), 1)
  await page.setViewportSize({ width: 940, height: 720 })
  assert.equal(await page.locator('.desk .splitGrip:visible').count(), 1)
  await page.setViewportSize({ width: 390, height: 844 })
  assert.equal(await page.locator('.desk .splitGrip:visible').count(), 0)
  await page.setViewportSize({ width: 1440, height: 900 })
  assert.equal(page.url(), addr.origin + '/')
  console.log(
    'Prefill, template bytes, local reference, placeholder privacy, school request and same-tab PDF passed',
  )
  assert.equal(await page.locator('.insertPage').count(), 5)
  const gaps = [
    [0, '增加一页阅读说明'],
    [3, '增加一页说明测试步骤'],
    [4, '增加一页附录'],
  ]
  for (const [after, msg] of gaps) {
    const gap = page.locator('.insertPage[data-after="' + after + '"]')
    await gap.evaluate((el) => el.scrollIntoView({ block: 'center' }))
    await gap.hover()
    await page.waitForFunction(
      (n) => getComputedStyle(document.querySelector('.insertPage[data-after="' + n + '"]')).opacity === '1',
      after,
    )
    if (after === 3) await shot('review-gap')
    await gap.click()
    await page.fill('#opinion', msg)
    if (after === 3) await shot('review-page')
    await page.click('#saveNote')
    await sync()
  }
  await page.reload()
  await page.waitForSelector('#sheet[aria-busy=false]')
  assert.equal(await page.locator('.insertPage.requested').count(), 3)
  await page.click('.note:nth-child(2) .jump')
  await page.click('#sendNow')
  await shot('review-confirm')
  assert.equal(call('status').status, 'reviewing')
  await page.click('#view', { position: { x: 5, y: 20 } })
  assert.equal(await page.textContent('#sendNow'), '提交更改')
  await page.keyboard.press('Control+Enter')
  assert.equal(await page.textContent('#sendNow'), '确认提交')
  await page.keyboard.press('Control+Enter')
  await page.waitForSelector('#activity')
  assert.equal(call('status').status, 'queued')
  await halo(null)
  const job = call('wait', '--timeout', '2')
  await halo('#editor')
  assert.deepEqual(
    job.notes.map((q) => [q.kind, q.afterPage, q.context.after_page, q.context.before_page]),
    [
      ['insert_page', 0, null, 1],
      ['insert_page', 3, 3, 4],
      ['insert_page', 4, 4, null],
    ],
  )
  assert.match(job.notes[1].context.next, /第二章/)
  const revised = path.join(temp, 'changed.docx')
  run(
    '-c',
    String.raw`
import sys
from docx import Document
doc=Document(sys.argv[1])
first=doc.paragraphs[0]
first.insert_paragraph_before("Reading guide")
first.paragraph_format.page_break_before=True
chapter=next(p for p in doc.paragraphs if p.style.name=="Heading 1" and p.text.startswith("第二章"))
chapter.insert_paragraph_before("Test procedure").paragraph_format.page_break_before=True
doc.add_paragraph("Appendix").paragraph_format.page_break_before=True
doc.save(sys.argv[2])
`,
    job.editable_snapshot,
    revised,
  )
  const updated = call(
    'publish',
    '--batch',
    job.batch,
    '--source',
    revised,
    '--summary',
    '在首页前、测试章节前和文末各插入一页。',
  )
  assert.equal(updated.pages, 7)
  await page.waitForFunction(() => document.querySelectorAll('.paper').length === 7)
  assert.equal(await page.locator('#activity').isVisible(), false)
  for (const [n, title] of [
    [1, 'Reading guide'],
    [5, 'Test procedure'],
    [7, 'Appendix'],
  ]) {
    assert.match(await page.textContent('.paper[data-pg="' + n + '"] .textLayer'), new RegExp(title))
  }
  const output = path.join(temp, 'final')
  fs.mkdirSync(output)
  const draft = '尚未提交的补充说明'
  await page.click('#finishBtn')
  await page.check('#finishCheck')
  // A write from a second tab invalidates the version of the draft the user saw.
  await page.evaluate(
    (body) =>
      request('draft', {
        base: server.version,
        revision: server.revision,
        draft: { ...draft(), quick: { body, scope: 1 } },
      }),
    draft,
  )
  await page.waitForSelector('#modal', { state: 'hidden' })
  assert.equal(await page.inputValue('#quickBody'), draft)
  await page.click('#finishBtn')
  const confirm = page.getByRole('button', { name: '确认定稿', exact: true })
  assert.match(await page.textContent('#modal'), /未提交的意见/)
  assert.ok(await confirm.isDisabled())
  await page.check('#finishCheck')
  await confirm.click()
  await page.waitForSelector('#finishError:not(:empty)')
  assert.ok(await page.locator('#finished').isHidden())
  assert.ok(await confirm.isDisabled())
  assert.equal(call('status').status, 'reviewing')
  assert.equal(await page.inputValue('#quickBody'), draft)
  fs.renameSync(output, path.join(temp, 'previous'))
  // Lose the HTTP receipt after the server accepts the request. The state feed must still finish.
  const lastReadPage = await page.locator('#sheet .pdfBase img').elementHandle()
  let posts = 0
  await page.route('**/api/finish', async (route) => {
    posts++
    await route.fetch()
    await route.abort('connectionreset')
  })
  await page.check('#finishCheck')
  await confirm.evaluate((el) => {
    el.click()
    el.click()
  })
  await page.waitForSelector('#finished')
  assert.equal(await page.textContent('#receiptTitle'), call('status').title)
  assert.match(await page.textContent('#receiptFiles'), /7 页.*DOCX \+ PDF/)
  await page.waitForFunction(() => motion.some(([name]) => name === 'receipt'))
  await page.evaluate(() => Promise.all(document.querySelector('#finished').getAnimations().map((a) => a.finished)))
  assert.ok(await page.evaluate(() => motion.some(([name]) => name === 'layDown')))
  assert.ok(await lastReadPage.evaluate((img) => img.matches('#finalPage img:first-child') && img.naturalWidth > 0))
  assert.ok(await page.evaluate(() => !knownUrls.size && document.querySelectorAll('#finalPage img').length <= 3))
  await shot('signed')
  assert.equal(posts, 1)
  assert.ok(await page.locator('.frame').isHidden())
  assert.ok(await page.evaluate(() => S.done && !sessionStorage.getItem('review.ticket')))
  assert.equal(call('status').draft.quick.body, draft)
  assert.equal(fs.readdirSync(output).length, 2)
  const result = call('wait', '--timeout', '3')
  assert.deepEqual(fs.readFileSync(result.delivery.pdf), fs.readFileSync(updated.pdf))
  assert.deepEqual(fs.readFileSync(result.delivery.editable), fs.readFileSync(updated.editable_snapshot))
  assert.deepEqual(error, [])
  console.log(
    'First, interior, last gap, reload, click-away, 4 to 7 pages, finish retry, lost receipt and blocked close passed',
  )
}

;(async () => {
  const browser = await chromium.launch({ channel: 'chrome' })
  try {
    const context = await browser.newContext({
      viewport: { width: 1440, height: 900 }, colorScheme: 'light', reducedMotion: 'no-preference',
    })
    await verify(await context.newPage())
  } finally {
    await browser.close()
    if (fs.existsSync(path.join(session, 'review.sqlite3'))) call('stop')
    fs.rmSync(temp, { recursive: true, force: true })
  }
})().catch((e) => {
  console.error(e)
  process.exitCode = 1
})
