import { useEffect, useState, type CSSProperties, type ReactNode } from 'react'

const iconPaths = {
  pulse: <path d="M2 12h4l3-7 4 14 3-7h6" />,
  overview: <><rect x="3" y="3" width="7" height="7" rx="1" /><rect x="14" y="3" width="7" height="7" rx="1" /><rect x="3" y="14" width="7" height="7" rx="1" /><rect x="14" y="14" width="7" height="7" rx="1" /></>,
  performance: <path d="M4 4v16h16M7 15l4-5 4 2 5-6" />,
  settings: <><path d="m9.5 3-.7 2.4-2 .9-2.3-.7-2 3.4 1.7 1.7v2.6l-1.7 1.7 2 3.4 2.3-.7 2 .9.7 2.4h5l.7-2.4 2-.9 2.3.7 2-3.4-1.7-1.7v-2.6l1.7-1.7-2-3.4-2.3.7-2-.9-.7-2.4z" /><circle cx="12" cy="12" r="3" /></>,
  about: <><circle cx="12" cy="12" r="9" /><path d="M12 11v5m0-8h.01" /></>,
  cpu: <><rect x="6" y="6" width="12" height="12" rx="2" /><rect x="9.5" y="9.5" width="5" height="5" rx=".5" /><path d="M9 3v3m6-3v3M9 18v3m6-3v3M3 9h3m-3 6h3m12-6h3m-3 6h3" /></>,
  ram: <path d="m12 3 9 5-9 5-9-5 9-5Zm-9 9 9 5 9-5M3 16l9 5 9-5" />,
  disk: <><rect x="3" y="12" width="18" height="7" rx="2" /><path d="m3.5 13 3-7a2 2 0 0 1 2-1h7a2 2 0 0 1 2 1l3 7M7 15.5h.01m4 0h.01" /></>,
  refresh: <><path d="M20 7v5h-5M4 17v-5h5" /><path d="M6 7a7 7 0 0 1 12-1l2 4M4 14l2 4a7 7 0 0 0 12-1" /></>,
  check: <path d="m5 12 4 4L19 6" />,
  warning: <path d="m10.3 4-8 14a1.5 1.5 0 0 0 1.3 2.2h16.8a1.5 1.5 0 0 0 1.3-2.2l-8-14a2 2 0 0 0-3.4 0ZM12 9v4m0 3.5h.01" />,
  minus: <path d="M6 12h12" />,
  back: <path d="m12 5-7 7 7 7M5 12h15" />,
  next: <path d="m9 6 6 6-6 6" />,
  system: <><rect x="3" y="4" width="18" height="13" rx="2" /><path d="M8 21h8m-4-4v4" /></>,
  appearance: <><circle cx="12" cy="12" r="4" /><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5" /></>,
  notifications: <><path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9Zm-8 12a2 2 0 0 0 4 0" /></>,
}

type IconName = keyof typeof iconPaths
type Metric = 'cpu' | 'ram' | 'disk'
type Page = 'overview' | 'performance' | 'settings' | 'about'
type Theme = 'Dark' | 'Light' | 'System'
type Tone = 'normal' | 'warning' | 'unavailable' | 'muted'
type Reading = { usage: number | null; total?: number; used?: number }
type Thresholds = Record<Metric, number>
type WarningPreferences = Record<Metric, boolean> & { enabled: boolean }
type StartupPage = 'overview' | 'performance'

const metrics: Metric[] = ['cpu', 'ram', 'disk']
const metricInfo = {
  cpu: { name: 'CPU', section: 'CPU Monitoring', warning: 'High CPU Usage', color: 'text-mint', wash: 'bg-mint-wash' },
  ram: { name: 'RAM', section: 'Memory Monitoring', warning: 'High Memory Usage', color: 'text-lilac', wash: 'bg-lilac-wash' },
  disk: { name: 'Disk', section: 'Disk Monitoring', warning: 'High Storage Usage', color: 'text-blue', wash: 'bg-blue-wash' },
}
const nav = {
  overview: { label: 'Overview', sub: 'A quick look at your system performance.' },
  performance: { label: 'Performance', sub: 'Monitor and configure performance-related settings.' },
  settings: { label: 'Settings', sub: 'Customize your System Monitor experience.' },
  about: { label: 'About', sub: 'Application and project information.' },
}
const pages: Page[] = ['overview', 'performance', 'settings', 'about']
const initialThresholds = { cpu: 80, ram: 85, disk: 90 }
const toneInfo = {
  normal: { label: 'Normal', color: 'text-mint', wash: 'bg-mint-wash', icon: 'check' },
  warning: { label: 'Warning', color: 'text-amber', wash: 'bg-amber-wash', icon: 'warning' },
  unavailable: { label: 'Unavailable', color: 'text-muted', wash: 'bg-raised', icon: 'minus' },
  muted: { label: 'Available', color: 'text-muted', wash: 'bg-raised', icon: 'check' },
} satisfies Record<Tone, { label: string; color: string; wash: string; icon: IconName }>

const timerFormat = new Intl.DateTimeFormat(undefined, { hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23' })
const formatNumber = new Intl.NumberFormat(undefined, { maximumFractionDigits: 1 })
const formatUsage = (usage: number) => `${formatNumber.format(usage)}%`
const toneFor = (reading: Reading, threshold: number, showWarning: boolean): Tone =>
  reading.usage === null ? 'unavailable' : !showWarning ? 'muted' : reading.usage >= threshold ? 'warning' : 'normal'

function simulatedReadings(index: number): Record<Metric, Reading> {
  const frame = index % 12
  const memoryUsed = frame === 0 ? 9.2 : frame === 5 ? 14.2 : 8.5 + ((frame * 7) % 35) / 10
  const diskUsed = frame === 0 ? 310 : frame === 6 ? 470 : 310 + (frame * 11) % 37
  return {
    cpu: { usage: frame === 7 ? null : frame === 0 ? 42 : frame === 4 ? 83 : 32 + (frame * 13) % 41 },
    ram: { usage: frame === 9 ? null : memoryUsed / 16 * 100, used: memoryUsed, total: 16 },
    disk: { usage: frame === 11 ? null : diskUsed / 512 * 100, used: diskUsed, total: 512 },
  }
}

function makeFrame(index: number, date: Date) {
  return { index, date, readings: simulatedReadings(index) }
}

function Icon({ name, size = 18 }: { name: IconName; size?: number }) {
  return <svg aria-hidden="true" width={size} height={size} viewBox="0 0 24 24" className="shrink-0" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">{iconPaths[name]}</svg>
}

const box = 'rounded-lg border border-line bg-panel'
const control = 'inline-flex min-h-11 items-center justify-center gap-2 rounded-md border border-line bg-panel px-3 py-1.5 text-sm font-semibold transition-colors hover:bg-raised'
const grid = 'grid grid-cols-[repeat(auto-fit,minmax(min(100%,calc(13rem*var(--ui-scale,1))),1fr))] gap-3.5'

function Sidebar({ page, navigate }: { page: Page; navigate: (page: Page) => void }) {
  return (
    <aside className="sticky top-0 flex h-dvh w-[62px] shrink-0 flex-col border-r border-line bg-sidebar px-2 py-[18px] min-[900px]:w-[max(178px,calc(10rem*var(--ui-scale,1)))] min-[900px]:px-3 min-[1120px]:w-[208px] min-[1120px]:px-3.5">
      <div aria-label="System Monitor" className="flex items-center gap-2.5 px-0.5 min-[900px]:px-0">
        <span className="grid size-10 shrink-0 place-items-center rounded-[9px] bg-mint-wash text-mint"><Icon name="pulse" size={23} /></span>
        <span className="hidden min-w-0 text-base leading-tight font-extrabold min-[900px]:block">
          <span className="block">System</span><span className="block">Monitor</span>
        </span>
      </div>
      <nav aria-label="Main navigation" className="mt-7 space-y-1">
        {pages.map(item => (
              <button type="button" key={item} title={nav[item].label} aria-label={nav[item].label} aria-current={page === item ? 'page' : undefined}
                onClick={() => navigate(item)}
                className={`flex min-h-11 w-full items-center justify-center gap-2.5 rounded-md border border-l-2 py-1 text-sm font-semibold transition-colors min-[900px]:justify-start min-[900px]:px-3 ${page === item ? 'border-line border-l-mint bg-mint-wash text-mint' : 'border-transparent text-muted hover:bg-raised hover:text-ink'}`}>
                <Icon name={item} /><span className="hidden min-[900px]:inline">{nav[item].label}</span>
              </button>
        ))}
      </nav>
      <p className="mt-auto hidden px-2 pt-5 text-sm leading-snug text-muted min-[900px]:flex min-[900px]:items-baseline min-[900px]:gap-2"><span className="size-1.5 shrink-0 rounded-full bg-mint" />Simulated data</p>
    </aside>
  )
}

function Intro({ title, desc }: { title: string; desc: string }) {
  return (
    <header className="border-b border-line pb-5">
      <h1 tabIndex={-1} className="text-2xl leading-tight font-[750] tracking-[-0.035em] [overflow-wrap:anywhere] min-[420px]:text-3xl sm:text-4xl">{title}</h1>
      <p className="mt-1.5 text-sm text-muted">{desc}</p>
    </header>
  )
}

function Status({ tone, detail }: { tone: Tone; detail?: string }) {
  const status = toneInfo[tone]
  return (
    <span className={`inline-flex items-center gap-1.5 text-sm font-bold ${status.color}`}>
      <Icon name={status.icon} size={15} />{detail ?? status.label}
    </span>
  )
}

function MetricCard({ metric, reading, tone }: { metric: Metric; reading: Reading; tone: Tone }) {
  const info = metricInfo[metric]
  const status = toneInfo[tone]
  const { usage, used, total } = reading
  const gb = (value: number | undefined) => usage === null || value === undefined ? '—' : `${formatNumber.format(value)} GB`
  const details = [['Used', gb(used)], ['Total', gb(total)]]
  return (
    <article className={`${box} flex min-w-0 flex-col gap-3 px-4 pt-3.5 pb-3`}>
      <div className="flex items-center gap-2.5">
        <span className={`grid size-[38px] shrink-0 place-items-center rounded-lg ${info.wash} ${info.color}`}><Icon name={metric} size={21} /></span>
        <h2 className="text-base font-extrabold">{info.name}</h2>
      </div>
      <div className="flex min-h-11 items-center">
        <span className={`font-mono font-semibold leading-none tracking-[-0.05em] ${usage === null ? 'text-base' : 'text-4xl'}`}>{usage === null ? 'Unavailable' : formatUsage(usage)}</span>
      </div>
      <div className="h-[7px] overflow-hidden rounded-full bg-track" role={usage === null ? undefined : 'meter'} aria-label={usage === null ? undefined : info.name} aria-valuemin={usage === null ? undefined : 0} aria-valuemax={usage === null ? undefined : 100} aria-valuenow={usage ?? undefined}>
        {usage !== null && <div className={`h-full rounded-full bg-current transition-[width,color] duration-300 ${tone === 'warning' ? status.color : info.color}`} style={{ width: `${usage}%` }} />}
      </div>
      {metric === 'cpu'
        ? <div className="mt-auto border-t border-line pt-3"><Status tone={tone} detail={tone === 'warning' ? info.warning : undefined} /></div>
        : <dl className="mt-auto grid grid-cols-2 gap-2 border-t border-line pt-3">{details.map(([name, value]) => <div key={name}><dt className="text-sm text-muted">{name}</dt><dd className="mt-0.5 font-mono text-sm">{value}</dd></div>)}</dl>}
    </article>
  )
}

function Overview({ frame, thresholds, warnings }: {
  frame: ReturnType<typeof makeFrame>; thresholds: Thresholds; warnings: WarningPreferences
}) {
  const metricTone = (metric: Metric) => toneFor(frame.readings[metric], thresholds[metric], warnings.enabled && warnings[metric])
  return (
    <>
      <Intro title={nav.overview.label} desc={nav.overview.sub} />
      <section aria-label="Resource usage" className={grid}>
        {metrics.map(metric => <MetricCard key={metric} metric={metric} reading={frame.readings[metric]} tone={metricTone(metric)} />)}
      </section>
      <section aria-labelledby="performance-status-title">
        <h2 id="performance-status-title" className="mb-2.5 text-lg font-extrabold">Performance Status</h2>
        <ul className="divide-y divide-line border-y border-line">
          {metrics.map(metric => <li key={metric} className="flex min-h-11 flex-wrap items-center justify-between gap-2 py-2">
            <span className="flex items-center gap-2.5 font-semibold"><Icon name={metric} size={16} />{metricInfo[metric].name}</span>
            <Status tone={metricTone(metric)} />
          </li>)}
        </ul>
      </section>
    </>
  )
}

function RangeControl({ label, value, min, max, setValue }: {
  label: string; value: number; min: number; max: number; setValue: (value: number) => void
}) {
  return (
    <div className="flex w-full max-w-sm items-center gap-3">
      <input type="range" aria-label={label} aria-valuetext={`${value}%`} min={min} max={max} value={value}
        onChange={event => setValue(Number(event.target.value))} className="h-11 min-w-0 flex-1 cursor-pointer accent-mint" />
      <output className="min-w-[5ch] text-right font-mono text-sm font-semibold">{value}%</output>
    </div>
  )
}

function Performance({ frame, thresholds, setThreshold, warnings }: {
  frame: ReturnType<typeof makeFrame>; thresholds: Thresholds; setThreshold: (metric: Metric, value: number) => void; warnings: WarningPreferences
}) {
  return (
    <>
      <Intro title={nav.performance.label} desc={nav.performance.sub} />
      <div className={`${box} divide-y divide-line px-4 sm:px-5`}>
        {metrics.map(metric => {
          const info = metricInfo[metric]
          const reading = frame.readings[metric]
          const tone = toneFor(reading, thresholds[metric], warnings.enabled && warnings[metric])
          return (
            <section key={metric} className="py-4">
              <div className="flex flex-wrap items-center justify-between gap-2.5">
                <h2 className="flex items-center gap-2.5 text-lg font-extrabold"><span className={`grid size-9 shrink-0 place-items-center rounded-md ${info.wash} ${info.color}`}><Icon name={metric} /></span>{info.section}</h2>
                <Status tone={tone} detail={tone === 'warning' ? info.warning : undefined} />
              </div>
              <p className="mt-2 text-sm text-muted">Current usage <span className="ml-1 font-mono font-semibold text-ink">{reading.usage === null ? 'Unavailable' : formatUsage(reading.usage)}</span></p>
              <div className="mt-3">
                <p className="text-sm font-bold">{info.name} warning threshold</p>
                <RangeControl label={`${info.name} warning threshold`} min={1} max={100} value={thresholds[metric]} setValue={value => setThreshold(metric, value)} />
              </div>
            </section>
          )
        })}
      </div>
    </>
  )
}

function SettingRow({ title, detail, children }: { title: string; detail: string; children: ReactNode }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-2 py-2.5">
      <div className="max-w-full flex-[1_0_220px]">
        <p className="text-sm font-bold">{title}</p>
        <p className="mt-1 text-sm text-muted">{detail}</p>
      </div>
      {children}
    </div>
  )
}

function AboutCard() {
  return (
    <article className={`${box} p-4`}>
      <div className="mb-3 flex items-center gap-2.5">
        <span className="grid size-10 place-items-center rounded-lg bg-mint-wash text-mint"><Icon name="pulse" size={23} /></span>
        <h2 className="mr-auto text-lg font-extrabold">System Monitor App</h2>
        <span className="font-mono text-sm text-muted">Version 0.1.0</span>
      </div>
      <p className="text-sm">A desktop-style workspace for previewing processor, memory, and storage usage.</p>
      <p className="mt-2 text-sm">Desktop frontend: <span className="font-bold">Python + PySide6</span></p>
      <p className="mt-1.5 text-sm text-muted">Project: a Windows desktop UI prototype in Figma Make. This preview uses simulated readings.</p>
    </article>
  )
}

const settingsCategories = [
  { id: 'system', title: 'System', icon: 'system', description: 'General, startup, and refresh preferences.' },
  { id: 'personalization', title: 'Personalization', icon: 'appearance', description: 'Theme, text size, and appearance preview.' },
  { id: 'monitoring', title: 'Monitoring', icon: 'performance', description: 'Update status and monitoring refresh options.' },
  { id: 'notifications', title: 'Notifications', icon: 'notifications', description: 'Performance notifications for CPU, RAM, and disk.' },
  { id: 'about', title: 'About', icon: 'about', description: 'Application version and project information.' },
] as const
type Category = (typeof settingsCategories)[number]['id']

const themeModes = [
  { value: 'Light', label: 'Light', description: 'Warm surfaces with dark text.' },
  { value: 'Dark', label: 'Dark', description: 'Charcoal surfaces with light text.' },
  { value: 'System', label: 'Use System Settings', description: 'Follow your device’s appearance.' },
] as const

const textPresets = [
  { label: 'Small', value: 90 }, { label: 'Default', value: 100 },
  { label: 'Large', value: 110 }, { label: 'Extra Large', value: 125 },
] as const

function Switch({ label, checked, change, disabled = false }: {
  label: string; checked: boolean; change: (value: boolean) => void; disabled?: boolean
}) {
  return (
    <button type="button" role="switch" aria-checked={checked} aria-label={label} disabled={disabled} onClick={() => change(!checked)}
      className="flex min-h-11 min-w-[92px] items-center gap-2.5 rounded-md px-1 text-sm font-semibold text-muted enabled:hover:text-ink disabled:cursor-not-allowed">
      <span aria-hidden="true" className={`flex h-[22px] w-10 items-center rounded-full border p-[3px] ${checked && !disabled ? 'justify-end border-mint bg-mint' : checked ? 'justify-end border-muted bg-raised' : 'justify-start border-muted bg-panel'}`}>
        <span className={`size-3.5 rounded-full ${checked && !disabled ? 'bg-on-mint' : 'bg-muted'}`} />
      </span>
      {checked ? 'On' : 'Off'}
    </button>
  )
}

function SettingsGroup({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className={`${box} px-4 py-3.5`}>
      <h2 className="mb-1 text-lg font-extrabold">{title}</h2>
      <div className="divide-y divide-line">{children}</div>
    </section>
  )
}

function AppearanceSettings({ theme, changeTheme, textSize, changeTextSize }: {
  theme: Theme; changeTheme: (value: Theme) => void; textSize: number; changeTextSize: (size: number) => void
}) {
  return (
    <>
      <fieldset className="min-w-0">
        <legend className="text-lg font-extrabold">Choose Your Mode</legend>
        <div className={`${grid} mt-3`}>
          {themeModes.map(mode => (
            <label key={mode.value} className={`flex min-h-11 cursor-pointer items-start gap-2.5 rounded-md border p-3 focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-mint ${theme === mode.value ? 'border-mint bg-mint-wash' : 'border-line bg-panel hover:bg-raised'}`}>
              <input type="radio" name="interface-theme" value={mode.value} checked={theme === mode.value} onChange={() => changeTheme(mode.value)}
                aria-labelledby={`mode-${mode.value}`} aria-describedby={`mode-detail-${mode.value}`} className="mt-0.5 size-4 shrink-0 accent-mint" />
              <span className="min-w-0">
                <span id={`mode-${mode.value}`} className="block text-sm font-extrabold">{mode.label}</span>
                <span id={`mode-detail-${mode.value}`} className="mt-1 block text-sm text-muted">{mode.description}</span>
              </span>
            </label>
          ))}
        </div>
      </fieldset>
      <section className="border-t border-line pt-4">
        <h2 className="text-lg font-extrabold">Make Everything Easier to See</h2>
        <p className="mt-1 text-sm text-muted">Adjust the text size throughout the application to make information easier to read.</p>
        <div role="group" aria-label="Text size presets" className="mt-3 flex flex-wrap gap-2">
          {textPresets.map(preset => <button key={preset.value} type="button" aria-pressed={textSize === preset.value} onClick={() => changeTextSize(preset.value)}
            className={`${control} ${textSize === preset.value ? 'border-mint bg-mint-wash text-mint hover:bg-mint-wash' : ''}`}>
            {preset.label}<span className="font-mono text-sm">{preset.value}%</span>
          </button>)}
        </div>
        <div className="mt-3">
          <p className="text-sm font-bold">Interface text size</p>
          <RangeControl label="Interface text size" value={textSize} min={90} max={125} setValue={changeTextSize} />
        </div>
      </section>
      <section aria-label="Appearance preview" className={`${box} p-4`}>
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line pb-2.5">
          <h2 className="text-base font-extrabold">Appearance Preview</h2>
          <span className="font-mono text-sm text-muted">{textSize}%</span>
        </div>
        <div className="flex flex-wrap items-center justify-between gap-2 pt-3">
          <div><p className="font-extrabold">CPU usage</p><p className="text-sm text-muted">Sample system reading</p></div>
          <span className="font-mono text-2xl font-semibold text-mint">42%</span>
        </div>
      </section>
    </>
  )
}

function focusPage() {
  window.requestAnimationFrame(() => {
    window.scrollTo({ top: 0 })
    document.querySelector<HTMLElement>('#workspace h1')?.focus({ preventScroll: true })
  })
}

function Settings({ theme, changeTheme, automatic, setAutomatic, interval, setIntervalSeconds, date, warnings, setWarning, textSize, changeTextSize, startup, setStartup, openStartup, refresh }: {
  theme: Theme; changeTheme: (theme: Theme) => void; automatic: boolean; setAutomatic: (on: boolean) => void; interval: number;
  setIntervalSeconds: (seconds: number) => void;
  date: Date; warnings: WarningPreferences; setWarning: (key: keyof WarningPreferences, on: boolean) => void;
  textSize: number; changeTextSize: (size: number) => void; startup: StartupPage; setStartup: (page: StartupPage) => void;
  openStartup: () => void; refresh: () => void
}) {
  const [active, setActive] = useState<Category | null>(null)
  const category = settingsCategories.find(item => item.id === active)
  const open = (next: Category | null) => {
    setActive(next)
    focusPage()
  }
  const lastUpdated = <time dateTime={date.toISOString()} className="font-mono text-sm">{timerFormat.format(date)}</time>
  if (!category) return (
    <>
      <Intro title={nav.settings.label} desc={nav.settings.sub} />
      <nav aria-label="Settings categories" className="grid grid-cols-[repeat(auto-fit,minmax(min(100%,max(30%,calc(13.5rem*var(--ui-scale,1)))),1fr))] gap-3">
        {settingsCategories.map(item => (
          <button key={item.id} type="button" onClick={() => open(item.id)} aria-label={item.title}
            className={`${box} flex min-h-24 items-start gap-3 p-4 text-left transition-colors hover:border-muted hover:bg-raised`}>
            <span className="grid size-9 shrink-0 place-items-center rounded-md bg-mint-wash text-mint"><Icon name={item.icon} /></span>
            <span className="min-w-0 flex-1 [overflow-wrap:anywhere]">
              <span className="block text-base font-extrabold">{item.title}</span>
              <span className="mt-1 block text-sm text-muted">{item.description}</span>
            </span>
            <span className="mt-1 hidden text-muted min-[420px]:block"><Icon name="next" size={15} /></span>
          </button>
        ))}
      </nav>
    </>
  )
  return (
    <>
      <div className="space-y-2">
        <button type="button" onClick={() => open(null)} className={`${control} border-transparent bg-transparent px-2 text-mint`}>
          <Icon name="back" size={17} /> Back to Settings
        </button>
        <Intro title={category.title} desc={category.description} />
      </div>

          {active === 'system' && <>
            <SettingsGroup title="General">
              <dl className="space-y-2.5 py-2.5 text-sm">
                <div className="flex flex-wrap items-baseline justify-between gap-x-3"><dt className="text-muted">Application</dt><dd className="font-bold">System Monitor App</dd></div>
                <div className="flex flex-wrap items-baseline justify-between gap-x-3"><dt className="text-muted">Version</dt><dd className="font-mono">0.1.0</dd></div>
                <div className="flex flex-wrap items-baseline justify-between gap-x-3"><dt className="text-muted">Desktop frontend</dt><dd className="font-bold">Python + PySide6</dd></div>
              </dl>
              <p className="py-2.5 text-sm text-muted">A desktop workspace for tracking processor, memory, and storage usage. This Figma Make prototype uses simulated readings.</p>
              <SettingRow title="Startup view" detail="Try the selected startup page in the prototype. This does not change Windows startup settings.">
                <div className="flex max-w-full flex-wrap items-center gap-2">
                  <select aria-label="Startup view" value={startup} onChange={event => setStartup(event.target.value as StartupPage)}
                    className="min-h-11 max-w-full rounded-md border border-line bg-panel px-3 text-sm font-semibold">
                    <option value="overview">Overview</option><option value="performance">Performance</option>
                  </select>
                  <button type="button" onClick={openStartup} className={control}>Preview startup</button>
                </div>
              </SettingRow>
            </SettingsGroup>
            <SettingsGroup title="Refresh Preferences">
              <SettingRow title="Automatic refresh" detail="Automatically advance the simulated readings.">
                <Switch label="Automatic refresh" checked={automatic} change={setAutomatic} />
              </SettingRow>
              <SettingRow title="Refresh interval" detail="Time between automatic updates.">
                <select aria-label="Refresh interval" value={interval} onChange={event => setIntervalSeconds(Number(event.target.value))}
                  className="min-h-11 max-w-full rounded-md border border-line bg-panel px-3 font-mono text-sm">
                  {[2, 5, 10, 15, 30, 60].map(seconds => <option key={seconds} value={seconds}>{seconds} seconds</option>)}
                </select>
              </SettingRow>
              <SettingRow title="Last update" detail="Local time of the most recent simulated reading.">
                {lastUpdated}
              </SettingRow>
            </SettingsGroup>
          </>}

          {active === 'personalization' && <AppearanceSettings theme={theme} changeTheme={changeTheme} textSize={textSize} changeTextSize={changeTextSize} />}

          {active === 'monitoring' && <SettingsGroup title="Update Status">
            <SettingRow title="Automatic monitoring updates" detail={automatic ? 'The prototype is refreshing simulated readings automatically.' : 'Automatic refresh is paused. You can still refresh readings manually.'}>
              <span className={`flex items-center gap-2 text-sm font-bold ${automatic ? 'text-mint' : 'text-amber'}`}><span className="size-1.5 rounded-full bg-current" />{automatic ? 'Active' : 'Paused'}</span>
            </SettingRow>
            <SettingRow title="Refresh interval" detail="Set the interval or turn automatic updates on or off in System.">
              <span className="font-mono text-sm">{interval} seconds</span>
            </SettingRow>
            <SettingRow title="Last update" detail="Local time of the most recent simulated reading.">{lastUpdated}</SettingRow>
            <div className="flex flex-wrap gap-2 py-3">
              <button type="button" className={control} onClick={() => open('system')}>Manage refresh preferences<Icon name="next" size={15} /></button>
              <button type="button" className={control} onClick={refresh}><Icon name="refresh" size={16} /> Refresh now</button>
            </div>
          </SettingsGroup>}

          {active === 'notifications' && <SettingsGroup title="Performance Notifications">
            <SettingRow title="Enable performance notifications" detail="Show threshold warnings in Overview and Performance.">
              <Switch label="Enable performance notifications" checked={warnings.enabled} change={value => setWarning('enabled', value)} />
            </SettingRow>
            {metrics.map(metric => {
              const title = `${metricInfo[metric].name} warning notifications`
              return <SettingRow key={metric} title={title} detail={`Show a warning when ${metricInfo[metric].name} usage meets or exceeds its threshold.`}>
                <Switch label={title} checked={warnings[metric]} change={value => setWarning(metric, value)} disabled={!warnings.enabled} />
              </SettingRow>
            })}
            {!warnings.enabled && <p className="py-2.5 text-sm text-muted">Warnings are off. Your individual selections will apply when warnings are turned back on.</p>}
          </SettingsGroup>}

          {active === 'about' && <AboutCard />}
    </>
  )
}

function About() {
  return (
    <>
      <Intro title={nav.about.label} desc={nav.about.sub} />
      <AboutCard />
      <section className={`${box} p-4`}>
        <h2 className="text-lg font-extrabold">About preview mode</h2>
        <p className="mt-2 max-w-3xl text-sm leading-relaxed text-muted">The prototype does not read your hardware or connect to a monitoring service. Its simulation cycles through normal, warning, and unavailable readings so you can explore the interface without real system data.</p>
      </section>
    </>
  )
}

export default function App() {
  const [page, setPage] = useState<Page>('overview')
  const [theme, setTheme] = useState<Theme>('Dark')
  const [systemDark, setSystemDark] = useState(() => window.matchMedia('(prefers-color-scheme: dark)').matches)
  const [automatic, setAutomatic] = useState(true)
  const [interval, setIntervalSeconds] = useState(5)
  const [thresholds, setThresholds] = useState<Thresholds>(initialThresholds)
  const [warnings, setWarnings] = useState<WarningPreferences>({ enabled: true, cpu: true, ram: true, disk: true })
  const [textSize, setTextSize] = useState(100)
  const [startup, setStartup] = useState<StartupPage>('overview')
  const [frame, setFrame] = useState(() => makeFrame(0, new Date()))
  const refresh = () => {
    const date = new Date()
    setFrame(previous => makeFrame(previous.index + 1, date))
  }

  useEffect(() => {
    const query = window.matchMedia('(prefers-color-scheme: dark)')
    const update = (event: MediaQueryListEvent) => setSystemDark(event.matches)
    query.addEventListener('change', update)
    return () => query.removeEventListener('change', update)
  }, [])

  useEffect(() => {
    if (!automatic) return
    const timer = window.setInterval(refresh, interval * 1000)
    return () => window.clearInterval(timer)
  }, [automatic, interval])

  const navigate = (destination: Page) => {
    setPage(destination)
    focusPage()
  }
  const dark = theme === 'System' ? systemDark : theme === 'Dark'
  const updateThreshold = (metric: Metric, value: number) => setThresholds(previous => ({ ...previous, [metric]: value }))

  return (
    <div data-appearance={dark ? 'dark' : 'light'} style={{ '--ui-scale': textSize / 100 } as CSSProperties}
      className="flex min-h-dvh bg-canvas font-sans text-sm text-ink">
      <a href="#workspace" className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-10 focus:rounded-lg focus:bg-panel focus:p-3">Skip to content</a>
      <Sidebar page={page} navigate={navigate} />
      <div className="min-w-0 flex-1">
        <main id="workspace" tabIndex={-1} className="mx-auto max-w-[1080px] space-y-5 px-4 pt-7 pb-8 sm:px-7 sm:pt-9 min-[1120px]:px-9">
          {page === 'overview' && <Overview frame={frame} thresholds={thresholds} warnings={warnings} />}
          {page === 'performance' && <Performance frame={frame} thresholds={thresholds} warnings={warnings} setThreshold={updateThreshold} />}
          {page === 'settings' && (
            <Settings theme={theme} changeTheme={setTheme} automatic={automatic} setAutomatic={setAutomatic}
              interval={interval} setIntervalSeconds={setIntervalSeconds} date={frame.date}
              warnings={warnings} setWarning={(key, value) => setWarnings(previous => ({ ...previous, [key]: value }))}
              textSize={textSize} changeTextSize={setTextSize} startup={startup} setStartup={setStartup}
              openStartup={() => navigate(startup)} refresh={refresh} />
          )}
          {page === 'about' && <About />}
        </main>
      </div>
    </div>
  )
}
