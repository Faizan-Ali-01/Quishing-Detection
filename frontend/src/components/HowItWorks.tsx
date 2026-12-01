const STEPS = [
  {
    title: 'Give it something to check',
    body: 'Paste a URL, upload a QR code image, or take a photo with your camera.',
  },
  {
    title: 'A model reads it',
    body: 'URLs go to a URL model. Images go to a QR image model, and the link inside the QR code goes to the URL model too.',
  },
  {
    title: 'You get an answer and a score',
    body: 'Benign or malicious, with the model score. Treat it as a second opinion, not proof.',
  },
]

export function HowItWorks() {
  return (
    <section className="glass rounded-3xl p-6 sm:p-7" aria-labelledby="how-title">
      <h2 id="how-title" className="font-display text-lg font-bold">
        How it works
      </h2>
      <ol className="mt-4 grid gap-6 md:grid-cols-3">
        {STEPS.map((s, i) => (
          <li key={s.title} className="flex gap-3">
            <span className="font-mono text-sm font-semibold text-ink-3" aria-hidden="true">
              0{i + 1}
            </span>
            <div>
              <h3 className="text-sm font-semibold">{s.title}</h3>
              <p className="mt-1 text-sm leading-relaxed text-ink-2">{s.body}</p>
            </div>
          </li>
        ))}
      </ol>
    </section>
  )
}
