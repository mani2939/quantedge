import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'

const browser = await chromium.launch({channel:'chrome',headless:true})
try {
  for (const width of [1440,390]) {
    const page = await browser.newPage({viewport:{width,height:900}})
    page.setDefaultTimeout(15000)
    const errors=[]
    page.on('pageerror',e=>errors.push(e.message))
    await page.goto('http://127.0.0.1:3000')
    const click = name => page.getByRole('button',{name,exact:true}).click()
    await page.getByRole('img',{name:'Daily candles and volume'}).waitFor()
    assert.ok(await page.locator('svg rect').count()>40)
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
    await click('ETFs')
    await page.getByRole('heading',{name:/SPY|XLK|XLE|XLF/}).waitFor()
    await click('Backtest')
    await page.getByRole('img',{name:'Portfolio and gross benchmark'}).waitFor()
    await page.locator('input[name=fast]').fill('7')
    await click('Run backtest')
    await page.getByText(/Showing SMA 7/).waitFor()
    await click('Watchlist')
    await click('UK')
    await click('Watch HSBA')
    await page.getByRole('button',{name:'Remove HSBA'}).waitFor()
    await page.reload()
    await page.getByRole('img').waitFor()
    await click('Watchlist')
    await click('Remove HSBA')
    await page.getByRole('button',{name:'Watch HSBA'}).waitFor()
    assert.deepEqual(errors,[])
    await page.close()
  }
} finally {
  await browser.close()
}
