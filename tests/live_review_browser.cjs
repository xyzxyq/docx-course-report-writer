// Optional end-to-end test. Requires Playwright, Chrome, Python and LibreOffice.
const { chromium } = require('playwright')
const { execFileSync, spawn } = require('node:child_process')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const { tmpdir } = require('node:os')
const { createHash } = require('node:crypto')

const root = path.join(__dirname, '..')
const work = fs.mkdtempSync(path.join(tmpdir(), 'duedone-review-'))
const output = path.join(work, 'final')
const python = process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3')
const run = (...args) => execFileSync(python, ['-B', ...args], { cwd: root, encoding: 'utf8' })
const command = (action, ...args) => [
  'scripts/live_review.py',
  action,
  '--session',
  path.join(work, 'review'),
  ...args,
]
const call = (...args) => JSON.parse(run(...command(...args)))
const hash = (file) => createHash('sha256').update(fs.readFileSync(file)).digest('hex')
const sample = 'examples/feedback/draft.docx'
const edits = require('../examples/feedback/edits.json').edits[0]
const save = async (name) => {
  if (process.env.REVIEW_SHOTS) {
    await page.waitForSelector('#toast.visible', { state: 'detached' })
    await page.mouse.move(3, 3)
    await page.screenshot({ path: path.join(process.env.REVIEW_SHOTS, name + '.png') })
  }
}
const failures = []
let page
function watch(...args) {
  const events = []
  const watcher = spawn(python, ['-B', ...command(...args, '--timeout', '70')], { cwd: root })
  let announce
  const ready = new Promise((resolve) => {
    announce = resolve
  })
  require('node:readline')
    .createInterface({ input: watcher.stdout })
    .on('line', (line) => {
      const event = JSON.parse(line)
      events.push(event)
      announce(event)
    })
  watcher.stderr.on('data', (e) => failures.push(String(e)))
  const done = new Promise((resolve) =>
    watcher.on('close', () => {
      announce(null)
      resolve(events.at(-1))
    }),
  )
  return { events, done, ready }
}
async function drag(x, y, a, b) {
  const box = await page.locator('#sheet').boundingBox()
  await page.mouse.move(box.x + x * box.width, box.y + y * box.height)
  await page.mouse.down()
  await page.mouse.move(box.x + a * box.width, box.y + b * box.height, { steps: 24 })
  await page.mouse.up()
}
async function checkUI() {
  const first = watch(
    'start',
    '--watch',
    '--source',
    sample,
    '--no-open',
    '--output',
    output,
    '--title',
    '会议室预约系统的时段冲突判定',
  )
  const { url } = await first.ready
  const ticket = new URL(url)
  page.on('pageerror', (e) => failures.push(e.message))
  page.on('response', (r) => {
    if (r.status() >= 400 && r.headers()['x-test-retry'] !== 'yes')
      failures.push(new URL(r.url()).pathname + ' ' + r.status())
  })
  page.on('request', (r) => {
    if (r.url().startsWith('http') && new URL(r.url()).origin !== ticket.origin)
      failures.push('External network request')
  })
  page.setDefaultTimeout(6000)
  const click = (sel) => page.locator(sel).click()
  const button = (container, name) => page.locator(container).getByRole('button', { name, exact: true }).click()
  const ready = () => page.waitForSelector('#sheet[aria-busy=false]')
  const waitVersion = async (v) => {
    await page.waitForFunction((v) => document.querySelector('#versionBtn').textContent.trim() === v, v)
    await ready()
  }
  await page.route('**/api/v/1/pages', (route) => route.abort('connectionreset'), { times: 1 })
  await page.route(
    '**/api/v/1/page-1.png',
    (route) => route.fulfill({ status: 200, contentType: 'image/png', body: 'short' }),
    { times: 1 },
  )
  await page.goto(url)
  await ready()
  assert.equal(await page.locator('#opening.playing').count(), 0)
  assert.equal(page.url(), ticket.origin + '/')
  assert.equal(await page.locator('.thumb').count(), 4)
  // Printed page 2 is physical page 4, with several destinations on the same page.
  const toc = page.getByRole('link', { name: /2\.2\s*结果与局限，跳转到第 4 页/ })
  const openContents = async () => {
    await click('.thumb[data-n="2"]')
    await ready()
    return toc.boundingBox()
  }
  const followContents = async (fraction) => {
    const row = await openContents()
    await page.mouse.click(row.x + row.width * fraction, row.y + row.height / 2)
    await page.waitForSelector('#sheet[data-pg="4"][aria-busy=false]')
    const heading = page.locator('#sheet .textLayer span').filter({ hasText: '结果与局限' }).first()
    const dest = await heading.boundingBox()
    const view = await page.locator('#view').boundingBox()
    assert.ok(dest.y > view.y && dest.y + dest.height < view.y + view.height)
    assert.equal(page.url(), ticket.origin + '/')
  }
  const row = await openContents()
  const y = row.y + row.height / 2
  await page.mouse.move(row.x + 2, y)
  await page.mouse.down()
  await page.mouse.move(row.x + 100, y, { steps: 12 })
  await page.mouse.up()
  await page.waitForSelector('#popup.selection')
  assert.equal(await page.locator('#sheet').getAttribute('data-pg'), '2')
  await page.keyboard.press('Escape')
  await click('[data-mode=comment]')
  await page.mouse.click(row.x + 25, y)
  await click('#discard')
  assert.equal(await page.locator('#sheet').getAttribute('data-pg'), '2')
  await followContents(0.04)
  await click('#larger')
  await followContents(0.995)
  await click('#smaller')
  await page.context().setOffline(true)
  await page.fill('#quickBody', '断线编辑')
  await page.waitForFunction(() => offline && dirty())
  assert.equal(call('status').draft.quick, null)
  await page.context().setOffline(false)
  await page.waitForFunction(() => !offline && !dirty() && !saving)
  assert.equal(call('status').draft.quick.body, '断线编辑')
  await page.fill('#quickBody', '')
  await page.waitForFunction(() => !dirty() && !saving)
  await click('#findBtn')
  await page.fill('#query', '实验结果表明')
  assert.equal(await page.textContent('#matches'), '1 / 1')
  await click('#closeFind')
  await click('#larger')
  await click('#smaller')
  await click('.thumb[data-n="4"]')
  await ready()
  const lineAt = async (text) => {
    const sheet = await page.locator('#sheet').boundingBox()
    const line = await page.locator('#sheet .textLayer span').filter({ hasText: text }).first().boundingBox()
    return (line.y + line.height / 2 - sheet.y) / sheet.height
  }
  const statement = await lineAt('实验结果表明')
  await drag(0.157, statement, 0.818, statement)
  await button('#popup', '批注')
  await page.fill('#opinion', '用第六组举例，解释为什么只检查端点会漏判。')
  await click('#saveNote')
  await click('.thumb[data-n="4"]')
  await click('[data-mode=area]')
  const sixth = await lineAt('申请覆盖原时段')
  await drag(0.117, sixth - 0.016, 0.88, sixth + 0.016)
  await page.selectOption('#kind', 'evidence')
  await page.fill('#opinion', '对照第六组数据，补充申请覆盖原预约的具体时长。')
  await click('#saveNote')
  await click('#undo')
  assert.equal(await page.locator('.note').count(), 1)
  await click('#redo')
  await page.waitForFunction(() => !dirty() && !saving)
  assert.equal(
    first.events.some((e) => e.event === 'batch.submitted'),
    false,
  )
  await page.reload()
  await ready()
  assert.equal(await page.locator('.note').count(), 2)
  await click('.note:first-child .jump')
  await click('.thumb[data-n="4"]')
  await page.mouse.move(3, 3)
  await page.waitForTimeout(350)
  await save('review-comments')
  await click('#sendNow')
  assert.equal(await page.textContent('#sendNow'), '确认提交')
  assert.equal(
    await page.locator('#sendNow').evaluate((el) => getComputedStyle(el).backgroundColor),
    'rgb(199, 50, 50)',
  )
  assert.equal(call('status').status, 'reviewing')
  await click('#fileName')
  assert.equal(await page.textContent('#sendNow'), '提交更改')
  await click('#sendNow')
  await page.keyboard.press('Escape')
  assert.equal(await page.textContent('#sendNow'), '提交更改')
  const finish = page.getByRole('button', { name: '定稿并结束审阅', exact: true })
  await finish.click()
  assert.ok(await page.locator('#modal .draftAlert').isVisible())
  assert.ok(await page.locator('#modal .primary').isDisabled())
  await page.keyboard.press('Enter')
  assert.ok(await page.locator('#modal .primary').isDisabled())
  await page.keyboard.press('Space')
  assert.ok(await page.locator('#modal .primary').isEnabled())
  await page.keyboard.press('Escape')
  assert.ok(await finish.evaluate((el) => el === document.activeElement))
  await finish.click()
  await page.mouse.click(4, 4)
  assert.ok(await page.locator('#modal').isHidden())
  assert.equal(call('status').draft.notes.length, 2)
  assert.ok(!fs.existsSync(output))
  const width = () => page.locator('#sheet').evaluate((el) => el.clientWidth)
  const originalWidth = await width()
  await click('#sendNow')
  await click('#sendNow')
  await page.waitForSelector('#cards [role=status]')
  const job = await first.done
  assert.equal(job.event, 'batch.submitted')
  assert.ok(first.events.some((e) => e.event === 'draft.saved' && e.notes.length))
  assert.equal(job.notes.length, 2)
  assert.equal(job.notes[0].quote, edits.before)
  assert.equal(job.notes[0].context.block, edits.before)
  assert.equal(job.notes[1].kind, 'evidence')
  assert.match(job.notes[1].context.block, /60 分钟/)
  assert.equal(hash(job.pdf), job.pdf_sha)
  console.log('DOCX preview, selection, region, undo, live drafts, reload, submit and anchors passed')
  call('progress', '--batch', job.batch, '--step', '1/3', '--message', '正在核对第六组数据')
  await page.getByText('正在核对第六组数据').waitFor()
  assert.match(await page.innerText('#activity'), /Step 1\/3/)
  assert.ok(await page.isVisible('#activity .typingKeys'))
  assert.equal(await page.locator('#sendNow').isDisabled(), true)
  assert.equal(await page.locator('#addBtn').isDisabled(), true)
  assert.ok(await finish.isHidden())
  assert.equal(await page.locator('.insertPage:enabled').count(), 0)
  assert.equal(await width(), originalWidth)
  assert.equal(await page.locator('#agentHalo').evaluate((el) => getComputedStyle(el).pointerEvents), 'none')
  await followContents(0.5)
  await click('#prev')
  await click('#next')
  await click('#larger')
  await click('#smaller')
  const copy = path.join(work, 'v2.docx')
  run('scripts/revise_docx.py', sample, '--intake', 'examples/feedback/edits.json', '--output', copy)
  // Keep the same viewport throughout an intermediate render and publication.
  await click('#larger')
  await page.evaluate(() => {
    const view = document.querySelector('#view')
    view.scrollTop += 259
    view.scrollLeft += 12
    window.sampleViewport = () => {
      const sheet = document.querySelector('#sheet')
      return [sheet.dataset.pg, sheet.clientWidth, sheet.offsetTop - view.scrollTop, view.scrollLeft].join('/')
    }
    window.positions = new Set()
    requestAnimationFrame(function record() {
      positions.add(sampleViewport())
      window.frame = requestAnimationFrame(record)
    })
  })
  call('progress', '--batch', job.batch, '--source', copy, '--message', '正在核对修订后的结论')
  await page.waitForFunction(
    () => document.querySelector('#sheet .textLayer').textContent.includes('漏掉第六组'),
    null,
    { timeout: 25000 },
  )
  assert.equal(call('status').version, 1)
  assert.equal(await page.locator('#sendNow').isDisabled(), true)
  assert.match(await page.innerText('#activity'), /实时预览/)
  assert.ok(await page.locator('#sheet .tint.diff').count())
  await save('review-working')
  let reads = 0
  await page.route('**/api/v/2/pages', (r) =>
    ++reads === 1
      ? r.fulfill({ status: 503, headers: { 'x-test-retry': 'yes' }, body: 'temporary' })
      : r.continue(),
  )
  const feedback = watch(
    'publish',
    '--wait',
    '--watch',
    '--batch',
    job.batch,
    '--source',
    copy,
    '--summary',
    '补充了第六组的 60 分钟重叠时长，并解释了端点检查的局限。',
  )
  assert.equal((await feedback.ready).event, 'report.published')
  await waitVersion('v2')
  assert.equal(reads, 2)
  const frames = await page.evaluate(() => {
    cancelAnimationFrame(window.frame)
    positions.add(sampleViewport())
    return [...positions]
  })
  assert.equal(frames.length, 1, JSON.stringify(frames))
  assert.equal(await page.locator('#editor.modifying').count(), 0)
  await click('#smaller')
  console.log('Live PDF before publish, read-only controls, stable zoom, scroll and page passed')
  await button('#cards', '对比改动')
  assert.ok((await page.textContent('#modal')).includes('漏掉第六组'))
  await save('review-diff')
  await click('#closeDlg')
  await click('#versionBtn')
  await button('#cards', '回看初稿')
  await waitVersion('v1')
  assert.equal(await page.locator('[data-mode=area]').isDisabled(), true)
  assert.ok(await finish.isHidden())
  await openContents()
  await toc.press('Enter')
  await page.waitForSelector('#sheet[data-pg="4"][aria-busy=false]')
  await click('#sendNow')
  await waitVersion('v2')
  console.log('Progress, revised source, live v2, text diff and read-only v1 passed')

  await click('.thumb[data-n="4"]')
  await click('[data-mode=ink]')
  await drag(0.34, 0.34, 0.53, 0.38)
  await page.fill('#opinion', '请核对这一行。')
  await click('#saveNote')
  await click('#undo')
  await click('.thumb[data-n="4"]')
  await click('[data-mode=image]')
  const line = await page.locator('#sheet .textLayer span').filter({ hasText: '若只检查申请' }).boundingBox()
  await page.mouse.click(line.x + 90, line.y + line.height / 2)
  await page.fill('#opinion', '在第六组说明下方插入会议室预约示意图。')
  assert.equal(await page.inputValue('#method'), 'ai_bitmap')
  await save('review-method')
  await page.fill('#caption', '图 2.1　会议室预约场景')
  await finish.click()
  await button('#modal', '继续审阅')
  assert.ok(await finish.evaluate((el) => el === document.activeElement))
  await button('#cards', '继续填写')
  assert.equal(await page.inputValue('#caption'), '图 2.1　会议室预约场景')
  await click('#saveNote')
  await click('#larger')
  const proofWidth = await width()
  await click('#sendNow')
  await click('#sendNow')
  const batch = await feedback.done
  assert.equal(batch.event, 'batch.submitted')
  assert.equal(batch.notes.length, 1)
  const note = batch.notes[0]
  assert.equal(note.vector, false)
  assert.equal(note.method, 'ai_bitmap')
  assert.equal(note.ai, true)
  assert.equal(note.kind, 'image')
  assert.ok(note.context.block.includes('漏掉第六组'))
  const pic = process.env.REVIEW_IMAGE || path.join(root, 'assets', 'logo.png')
  const present = () => watch('figure', '--batch', batch.batch, '--note', note.id, '--image', pic)
  const proposal = present()
  await page.waitForSelector('.proofbar')
  await page.waitForFunction(() => document.querySelector('.proof img')?.naturalWidth > 0)
  await page.waitForFunction(() => getComputedStyle(document.querySelector('#agentHalo')).opacity === '0')
  await save('review-art')
  assert.equal(await page.locator('.top, #rail, #panel').evaluateAll((ns) => ns.some((n) => n.inert)), false)
  await click('#larger')
  await click('#smaller')
  await click('.thumb[data-n="1"]')
  await page.waitForSelector('#sheet[data-pg="1"]')
  assert.equal(call('status').status, 'preview')
  await button('#activity', '查看插图')
  await page.waitForSelector('.proofbar')
  assert.equal(await width(), proofWidth)
  await click('#sendNow')
  await page.waitForSelector('#activity')
  assert.equal(call('status').status, 'preview')
  await click('#sendNow')
  assert.equal(await width(), proofWidth)
  await click('#smaller')
  await button('.proofbar', '调整要求')
  await page.fill('#feedback', '请保留会议室侧面的留白。')
  await button('#modal', '发给 Agent')
  const adjust = await proposal.done
  assert.equal(adjust.figures.at(-1).choice, 'edit')
  await page.waitForFunction(() => getComputedStyle(document.querySelector('#agentHalo')).opacity === '1')
  const replacement = present()
  await button('.proofbar', '采用插图')
  const approved = (await replacement.done).figures.at(-1)
  assert.equal(approved.choice, 'accept')
  assert.equal(hash(approved.image), hash(pic))
  const v3 = path.join(work, 'reviewed.docx')
  run(
    '-c',
    String.raw`
import sys
from docx import Document
from docx.shared import Cm
from zipfile import ZipFile
doc=Document(sys.argv[1])
anchor=next(p for p in doc.paragraphs if '漏掉第六组' in p.text)
image=doc.add_paragraph()
image.alignment=1
image.add_run().add_picture(sys.argv[2],width=Cm(8))
anchor._p.addnext(image._p)
caption=doc.add_paragraph(sys.argv[3])
caption.alignment=1
image._p.addnext(caption._p)
doc.save(sys.argv[4])
with ZipFile(sys.argv[4]) as saved:
    assert any(saved.read(n)==open(sys.argv[2],'rb').read() for n in saved.namelist() if n.startswith('word/media/'))
`,
    copy,
    approved.image,
    note.caption,
    v3,
  )
  const revise = (job, source, summary) =>
    watch('publish', '--batch', job.batch, '--source', source, '--summary', summary)
  let waiting = revise(batch, v3, '已插入确认过的候选图。')
  let published = await waiting.ready
  console.log('Candidate navigation, return, edit, approval and source insertion passed')
  for (const v of [3, 4]) {
    await waitVersion('v' + v)
    await page.waitForSelector('#quickBody')
    assert.equal(await page.locator('[data-mode=area]').isEnabled(), true)
    assert.equal(await page.locator('.note').count(), 0)
    assert.equal(await page.inputValue('#quickBody'), '')
    const text = '第 ' + v + ' 轮追加说明'
    await page.fill('#quickBody', text)
    await click('#sendNow')
    assert.equal(await page.textContent('#sendNow'), '确认提交')
    await click('#sendNow')
    const next = await waiting.done
    assert.equal(next.event, 'batch.submitted')
    assert.equal(next.version, v)
    assert.equal(next.notes.length, 1)
    assert.equal(next.notes[0].body, text)
    assert.equal(next.pdf_sha, hash(published.pdf))
    const source = path.join(work, 'v' + (v + 1) + '.docx')
    run(
      '-c',
      'import sys,docx; d=docx.Document(sys.argv[1]); d.add_paragraph(sys.argv[2]); d.save(sys.argv[3])',
      next.source,
      text,
      source,
    )
    if (v === 3)
      await page.route(
        '**/api/v/4/pages',
        (r) => r.fulfill({ status: 200, contentType: 'application/json', body: '{"pages":' }),
        { times: 1 },
      )
    if (v === 4)
      await page.route(
        '**/api/v/5/diff',
        async (r) => {
          await page.waitForSelector('#versionBtn:has-text("v5")')
          await r.continue()
        },
        { times: 1 },
      )
    waiting = revise(next, source, text)
    published = await waiting.ready
    assert.equal(published.version, v + 1)
  }
  await waitVersion('v5')
  await page.waitForSelector('#cards .receipt')
  assert.ok(await finish.isEnabled())
  const history = call('status').batches
  assert.deepEqual(
    history.map((b) => [b.base, b.version]),
    [
      [1, 2],
      [2, 3],
      [3, 4],
      [4, 5],
    ],
  )
  assert.equal(new Set(history.map((b) => b.id)).size, 4)
  const finalHash = hash(published.pdf)
  await finish.click()
  const dialog = page.getByRole('dialog', { name: '定稿并结束审阅？' })
  assert.match(await dialog.innerText(), /v5 · \d+ 页 · DOCX 原件 \+ PDF/)
  assert.ok(await dialog.locator('.draftAlert').isHidden())
  assert.ok(await dialog.locator('.primary').isDisabled())
  await dialog.getByRole('checkbox').check()
  await save('review-finish')
  await page.emulateMedia({ reducedMotion: 'no-preference' })
  const receipt = page.waitForSelector('#finished h1:has-text("v5 已定稿")')
  await Promise.all([receipt, page.waitForEvent('close'), button('#modal', '确认定稿')])
  const end = await waiting.done
  assert.equal(end.event, 'review.finished')
  assert.equal(hash(end.delivery.editable), hash(published.editable_snapshot))
  assert.equal(hash(end.delivery.pdf), finalHash)
  assert.equal(fs.readdirSync(output).length, 2)
  run(
    '-c',
    'import pymupdf,sys;pdf=pymupdf.open(sys.argv[1]);assert any(p.get_images() for p in list(pdf)[3:])',
    end.delivery.pdf,
  )
  assert.deepEqual(failures, [])
  console.log(
    'Four rounds in the same tab, connection reset, incomplete cover, 503, truncated JSON, delayed diff, inherited wait, confirmed close and exact v5 DOCX + PDF passed',
  )
}
;(async () => {
  const browser = await chromium.launch({ channel: 'chrome' })
  try {
    const opener = await browser.newPage({
      viewport: { width: 1420, height: 900 },
      deviceScaleFactor: 1.5,
      reducedMotion: 'reduce',
    })
    const popup = opener.waitForEvent('popup')
    await opener.evaluate(() => {
      window.open('about:blank')
    })
    page = await popup
    await checkUI()
    assert.ok(!opener.isClosed())
  } catch (e) {
    if (!page || page.isClosed()) throw e
    await save('browser-error')
    console.error(
      failures,
      await page
        ?.locator('body')
        .innerText()
        .then((t) => t.slice(-340)),
    )
    throw e
  } finally {
    await browser.close()
    if (fs.existsSync(path.join(work, 'review', 'review.sqlite3'))) call('stop')
    fs.rmSync(work, { recursive: true, force: true })
  }
})().catch((e) => {
  console.error(e)
  process.exitCode = 1
})
