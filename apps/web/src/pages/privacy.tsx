// The privacy page (its text: privacy-text.ts): the policy in the language picked on the page (?lang=), else the dashboard's, else
// the browser's
import { Card, currentLang, startPage } from './page'
import { TEXT } from './privacy-text'

const EFFECTIVE = new Date(2026, 11, 12) // (2.0's policy: change with the text)
const html = (s: string) => ({ __html: s })

function Policy() {
  const lang = currentLang(), t = TEXT[lang]
  const date = new Intl.DateTimeFormat(lang, { dateStyle: 'long' }).format(EFFECTIVE)
  return (
    <Card>
      <h1 data-morphs>{t.title}</h1>
      <p className="doc-date">{t.effective.replace('{date}', date)}</p>
      <div className="doc-summary"><strong>{t.summaryTitle}</strong><p dangerouslySetInnerHTML={html(t.summary)} /></div>
      {t.sections.map(([h, ...blocks], i) => (
        <section key={i}>
          <h2><span className="doc-n">{i + 1}.</span> {h}</h2>
          {blocks.map((b, j) => Array.isArray(b)
            ? <ul key={j}>{b.map((li, k) => <li key={k} dangerouslySetInnerHTML={html(li)} />)}</ul>
            : <p key={j} dangerouslySetInnerHTML={html(b)} />)}
        </section>
      ))}
    </Card>
  )
}

void startPage({ title: () => `tabcat · ${TEXT[currentLang()].title}`, body: () => <Policy /> })
