import json
D=json.load(open('h1_grid.json'));N=json.load(open('h1_null.json'));A=json.load(open('ablation.json'));SEC=json.load(open('secondary.json'))
def code(slug, rows, body):
    data=json.dumps(rows,separators=(',',':'))
    js=" ".join(l.strip() for l in body.strip().split("\n"))
    return "export default () => <claude.Visualize data-claude-component='%s' sources={{rows:{kind:'data', data:%s}}}>{({rows, datum}) => { %s }}</claude.Visualize>;" % (slug,data,js)

# ---------- Fig 2
f2rows=[dict(window='Development',est=-0.181,lo=-0.251,hi=-0.113,anchors=70,mde=1.125,cls='exploratory'),
        dict(window='Validation',est=-0.193,lo=-0.265,hi=-0.125,anchors=83,mde=1.154,cls='confirmatory'),
        dict(window='Locked test',est=-0.230,lo=-0.421,hi=-0.056,anchors=49,mde=1.325,cls='confirmatory')]
b2="""
const left=70, right=30, y0=92, h=230, ymin=-0.5, ymax=0.3;
const sy = v => y0 + (ymax - v) / (ymax - ymin) * h;
const band = (760 - left - right) / rows.length;
const cx = i => left + band * i + band / 2;
const delta = Math.log(1.25);
const ticks = [-0.4, -0.2, 0, 0.2];
return <svg viewBox='0 0 760 400' role='img' aria-label='KOL anchors have fewer recurring early wallets than size-matched placebos in all three windows' fontSize='12'>
<text data-claude-text-id='title' x='20' y='28' fontSize='16' fill='var(--cds-text-primary)'>Anchors have fewer recurring early wallets than size-matched placebos, in all three windows</text>
<text data-claude-text-id='subtitle' x='20' y='50' fill='var(--cds-text-secondary)'>Size-adjusted log-ratio at the primary cell (e = 15, m = 5), 95% interval; below 0 = fewer recurrers</text>
<g data-claude-anchor='y-axis'>{ticks.map(t => <g key={'t' + t}><line x1={left} x2={760 - right} y1={sy(t)} y2={sy(t)} stroke={t === 0 ? 'var(--cds-chart-axis)' : 'var(--cds-chart-grid)'} /><text x={left - 8} y={sy(t) + 4} textAnchor='end' fill='var(--cds-text-secondary)'>{t.toFixed(1)}</text></g>)}</g>
<g data-claude-anchor='margin-lines'>{[delta, -delta].map(v => <g key={'d' + v}><line x1={left} x2={760 - right} y1={sy(v)} y2={sy(v)} stroke='var(--cds-chart-reference)' strokeDasharray='5 4' /></g>)}<text data-claude-text-id='margin-label' x={760 - right - 4} y={sy(-delta) + 14} textAnchor='end' fill='var(--cds-text-secondary)'>equivalence margin, log 1.25 (25%)</text></g>
<g data-claude-anchor='windows'>{rows.map((r, i) => <g key={r.window}><line x1={cx(i)} x2={cx(i)} y1={sy(r.lo)} y2={sy(r.hi)} stroke='var(--cds-chart-categorical-1)' strokeWidth='2' {...datum(r, 'lo')} /><circle cx={cx(i)} cy={sy(r.est)} r='6' fill='var(--cds-chart-categorical-1)' {...datum(r, 'est')}><title>{`${r.window}: ${r.est.toFixed(3)} (${r.lo.toFixed(3)}, ${r.hi.toFixed(3)}); ${r.anchors} anchors; ${r.cls}`}</title></circle><text x={cx(i) + 12} y={sy(r.est) + 4} fill='var(--cds-text-primary)'>{r.est.toFixed(3)}</text><text x={cx(i)} y={y0 + h + 24} textAnchor='middle' fill='var(--cds-text-primary)'>{r.window}</text><text x={cx(i)} y={y0 + h + 42} textAnchor='middle' fill='var(--cds-text-secondary)'>{`${r.anchors} anchors, ${r.cls}`}</text><text x={cx(i)} y={y0 + h + 60} textAnchor='middle' fill='var(--cds-text-secondary)'>{`placebo-only MDE ratio ${r.mde.toFixed(3)}`}</text></g>)}</g>
</svg>;
"""
# ---------- Fig 3
rows3=[dict(window=d['window'],e=d['e'],arm=d['arm'],m=d['m'],rho=d['rho']) for d in D]
b3="""
const left=60, right=24, y0=90, h=250, ymin=1.0, ymax=2.4;
const sy = v => y0 + (ymax - v) / (ymax - ymin) * h;
const wins = rows.reduce((a, r) => a.includes(r.window) ? a : [...a, r.window], []);
const arms = ['loose', 'events', 'crowd'];
const es = [10, 15, 20];
const slot = r => (arms.indexOf(r.arm) * 3 + es.indexOf(r.e)) * 3 + (r.m - 4);
const step = (760 - left - right) / 27;
const sx = r => left + step * slot(r) + step / 2;
const ticks = [1.0, 1.25, 1.5, 2.0];
const opac = w => wins.indexOf(w) === 0 ? 0.35 : wins.indexOf(w) === 1 ? 0.65 : 1;
const lo = Math.min(...rows.map(r => r.rho)), hi = Math.max(...rows.map(r => r.rho));
return <svg viewBox='0 0 760 430' role='img' aria-label='How small the H1 deficit can be shown to be varies by cell and window' fontSize='12'>
<text data-claude-text-id='title' x='20' y='28' fontSize='16' fill='var(--cds-text-primary)'>How small the deficit can be shown to be varies a lot by cell and window</text>
<text data-claude-text-id='subtitle' x='20' y='50' fill='var(--cds-text-secondary)'>Smallest ratio margin rho_min whose limits contain the cell's 95% interval; lower is tighter. Declared margin 1.25.</text>
<g data-claude-anchor='y-axis'>{ticks.map(t => <g key={'t' + t}><line x1={left} x2={760 - right} y1={sy(t)} y2={sy(t)} stroke={t === 1.25 ? 'var(--cds-chart-reference)' : 'var(--cds-chart-grid)'} strokeDasharray={t === 1.25 ? '5 4' : ''} /><text x={left - 8} y={sy(t) + 4} textAnchor='end' fill='var(--cds-text-secondary)'>{t.toFixed(2)}</text></g>)}</g>
<text data-claude-text-id='delta-label' x={760 - right - 2} y={sy(1.25) - 5} textAnchor='end' fill='var(--cds-text-secondary)'>declared margin 1.25</text>
<g data-claude-anchor='cells'>{rows.map((r, i) => <circle key={i} cx={sx(r)} cy={sy(r.rho)} r='3.6' fill='var(--cds-chart-categorical-1)' fillOpacity={opac(r.window)} {...datum(r, 'rho')}><title>{`${r.window}, e = ${r.e}, ${r.arm} arm, m = ${r.m}: rho_min ${r.rho.toFixed(3)}`}</title></circle>)}</g>
<g data-claude-anchor='groups'>{arms.map((a, ai) => <g key={a}>{es.map((e, ei) => <text key={e} x={left + step * ((ai * 3 + ei) * 3 + 1.5)} y={y0 + h + 18} textAnchor='middle' fill='var(--cds-text-secondary)'>{`e = ${e}`}</text>)}<text x={left + step * (ai * 9 + 4.5)} y={y0 + h + 38} textAnchor='middle' fill='var(--cds-text-primary)'>{`${a} arm`}</text></g>)}</g>
<g data-claude-anchor='legend'>{wins.map((w, i) => <g key={w}><circle cx={left + 20 + i * 130} cy={y0 + h + 66} r='4' fill='var(--cds-chart-categorical-1)' fillOpacity={opac(w)} /><text x={left + 30 + i * 130} y={y0 + h + 70} fill='var(--cds-text-primary)'>{w}</text></g>)}</g>
<text x={left + 420} y={y0 + h + 70} fill='var(--cds-text-secondary)'>{`range ${lo.toFixed(2)} to ${hi.toFixed(2)}; m = 4, 5, 6 within each e`}</text>
</svg>;
"""
# ---------- Fig 4
rows4=[dict(window=d['window'],e=d['e'],arm=d['arm'],m=d['m'],mean=d['mean'],lo=d['lo'],hi=d['hi']) for d in D if d['arm']!='loose']
b4="""
const left=70, right=24, y0=84, ph=128, gap=44;
const wins = rows.reduce((a, r) => a.includes(r.window) ? a : [...a, r.window], []);
const arms = ['events', 'crowd'];
const es = [10, 15, 20];
const slot = r => (arms.indexOf(r.arm) * 3 + es.indexOf(r.e)) * 3 + (r.m - 4);
const step = (760 - left - right) / 18;
const sx = r => left + step * slot(r) + step / 2;
const ymin = Math.min(...rows.map(r => r.lo)) - 0.04, ymax = 0.12;
const sy = (v, p) => y0 + p * (ph + gap) + (ymax - v) / (ymax - ymin) * ph;
const defic = w => rows.filter(r => r.window === w && r.hi < 0).length;
const tot = w => rows.filter(r => r.window === w).length;
const ticks = [-0.8, -0.4, 0];
return <svg viewBox='0 0 760 570' role='img' aria-label='The H1 deficit appears in every grid cell on validation and in most cells on the locked test' fontSize='12'>
<text data-claude-text-id='title' x='20' y='28' fontSize='16' fill='var(--cds-text-primary)'>The deficit holds across the grid: every cell on validation, most cells on the locked test</text>
<text data-claude-text-id='subtitle' x='20' y='48' fill='var(--cds-text-secondary)'>Size-adjusted log-ratio with 95% interval; filled = interval below 0, hollow = interval includes 0.</text>
{wins.map((w, p) => <g key={w} data-claude-anchor={'panel-' + w.toLowerCase().replace(' ', '-')}><text x={left} y={sy(ymax, p) - 8} fill='var(--cds-text-primary)'>{`${w}: deficit in ${defic(w)} of ${tot(w)} cells`}</text>{ticks.map(t => <g key={'t' + t}><line x1={left} x2={760 - right} y1={sy(t, p)} y2={sy(t, p)} stroke={t === 0 ? 'var(--cds-chart-axis)' : 'var(--cds-chart-grid)'} /><text x={left - 8} y={sy(t, p) + 4} textAnchor='end' fill='var(--cds-text-secondary)'>{t.toFixed(1)}</text></g>)}{rows.filter(r => r.window === w).map((r, i) => <g key={i}><line x1={sx(r)} x2={sx(r)} y1={sy(r.lo, p)} y2={sy(r.hi, p)} stroke='var(--cds-chart-categorical-1)' strokeWidth='1.5' /><circle cx={sx(r)} cy={sy(r.mean, p)} r='4' fill={r.hi < 0 ? 'var(--cds-chart-categorical-1)' : 'none'} stroke='var(--cds-chart-categorical-1)' strokeWidth='1.5' {...datum(r, 'mean')}><title>{`${r.window}, ${r.arm} arm, e = ${r.e}, m = ${r.m}: ${r.mean.toFixed(3)} (${r.lo.toFixed(3)}, ${r.hi.toFixed(3)})`}</title></circle></g>)}</g>)}
<g data-claude-anchor='x-axis'>{arms.map((a, ai) => <g key={a}>{es.map((e, ei) => <text key={e} x={left + step * ((ai * 3 + ei) * 3 + 1.5)} y={y0 + 3 * (ph + gap) - gap + 16} textAnchor='middle' fill='var(--cds-text-secondary)'>{`e = ${e}`}</text>)}<text x={left + step * (ai * 9 + 4.5)} y={y0 + 3 * (ph + gap) - gap + 36} textAnchor='middle' fill='var(--cds-text-primary)'>{`${a} arm (m = 4, 5, 6 within each e)`}</text></g>)}</g>
</svg>;
"""
# ---------- Fig 5
rows5=[dict(window=d['window'],e=d['e'],m=d['m'],mean=d['mean'],fpr=d['fpr']) for d in N if d['e'] in(10,15,20) and d['m'] in(4,5,6)]
b5="""
const left=64, right=24, y0=88, h=220, ymax=12;
const sy = v => y0 + (ymax - v) / ymax * h;
const wins = rows.reduce((a, r) => a.includes(r.window) ? a : [...a, r.window], []);
const es = [10, 15, 20];
const slot = r => es.indexOf(r.e) * 3 + (r.m - 4);
const step = (760 - left - right) / 9;
const sx = r => left + step * slot(r) + step / 2 + (wins.indexOf(r.window) - 1) * 9;
const opac = w => wins.indexOf(w) === 0 ? 0.35 : wins.indexOf(w) === 1 ? 0.65 : 1;
const ticks = [0, 5, 10];
const mx = w => Math.max(...rows.filter(r => r.window === w).map(r => Math.abs(r.mean)));
return <svg viewBox='0 0 760 400' role='img' aria-label='On placebo-versus-placebo contrasts the bootstrap false-positive rate runs from 3% to 10% against 5% nominal' fontSize='12'>
<text data-claude-text-id='title' x='20' y='28' fontSize='16' fill='var(--cds-text-primary)'>On placebo-versus-placebo contrasts the interval excludes 0 in 3% to 10% of draws, not 5%</text>
<text data-claude-text-id='subtitle' x='20' y='48' fill='var(--cds-text-secondary)'>Bootstrap false-positive rate of the size-adjusted statistic per grid cell; 100 draws per cell, so each rate is coarse.</text>
<g data-claude-anchor='y-axis'>{ticks.map(t => <g key={'t' + t}><line x1={left} x2={760 - right} y1={sy(t)} y2={sy(t)} stroke={t === 5 ? 'var(--cds-chart-reference)' : 'var(--cds-chart-grid)'} strokeDasharray={t === 5 ? '5 4' : ''} /><text x={left - 8} y={sy(t) + 4} textAnchor='end' fill='var(--cds-text-secondary)'>{`${t}%`}</text></g>)}</g>
<text data-claude-text-id='nominal-label' x={760 - right - 2} y={sy(5) - 5} textAnchor='end' fill='var(--cds-text-secondary)'>5% nominal</text>
<g data-claude-anchor='cells'>{rows.map((r, i) => <circle key={i} cx={sx(r)} cy={sy(r.fpr)} r='4.5' fill='var(--cds-chart-categorical-1)' fillOpacity={opac(r.window)} {...datum(r, 'fpr')}><title>{`${r.window}, e = ${r.e}, m = ${r.m}: false-positive rate ${r.fpr}%, mean null contrast ${r.mean.toFixed(4)}`}</title></circle>)}</g>
<g data-claude-anchor='x-axis'>{es.map((e, ei) => <g key={e}><text x={left + step * (ei * 3 + 1.5)} y={y0 + h + 38} textAnchor='middle' fill='var(--cds-text-primary)'>{`e = ${e}`}</text>{[4, 5, 6].map((m, mi) => <text key={m} x={left + step * (ei * 3 + mi + 0.5)} y={y0 + h + 18} textAnchor='middle' fill='var(--cds-text-secondary)'>{`m = ${m}`}</text>)}</g>)}</g>
<g data-claude-anchor='legend'>{wins.map((w, i) => <g key={w}><circle cx={left + 20 + i * 220} cy={y0 + h + 66} r='4.5' fill='var(--cds-chart-categorical-1)' fillOpacity={opac(w)} /><text x={left + 30 + i * 220} y={y0 + h + 70} fill='var(--cds-text-primary)'>{`${w}: mean null contrast within ${mx(w).toFixed(3)}`}</text></g>)}</g>
</svg>;
"""
# ---------- Fig 7
rows7=[dict(signal=a['signal'],kind=a['kind'],group=a['group'],auc=a['auc']) for a in A]
b7="""
const left=96, right=30, y0=84, rh=22, gap=44, xmin=0.55, xmax=1.0;
const sg = rows.reduce((a, r) => a.includes(r.signal) ? a : [...a, r.signal], []);
const gr = s => rows.filter(r => r.signal === s && r.kind === 'only');
const off = p => sg.slice(0, p).reduce((a, s) => a + gr(s).length * rh + gap, 0);
const sx = v => left + (v - xmin) / (xmax - xmin) * (760 - left - right);
const full = s => rows.filter(r => r.signal === s && r.kind === 'all').at(0).auc;
const wo = (s, g) => rows.filter(r => r.signal === s && r.kind === 'without' && r.group === g).at(0).auc;
const tot = off(sg.length);
const ticks = [0.6, 0.7, 0.8, 0.9, 1.0];
return <svg viewBox={`0 0 760 ${y0 + tot + 10}`} role='img' aria-label='No single behaviour group is essential for funder or transfer, but bundle depends on trade size' fontSize='12'>
<text data-claude-text-id='title' x='20' y='28' fontSize='16' fill='var(--cds-text-primary)'>No single behaviour group is essential for funder or transfer, but bundle depends on trade size</text>
<text data-claude-text-id='subtitle' x='20' y='48' fill='var(--cds-text-secondary)'>B2 configuration C, development, out of fold, AUC. Filled = group alone; hollow = all groups except it; dashed line = full model.</text>
{sg.map((s, p) => <g key={s} data-claude-anchor={'panel-' + s}><text x={left} y={y0 + off(p) - 10} fill='var(--cds-text-primary)'>{`${s}: full model AUC ${full(s).toFixed(3)}`}</text><line x1={sx(full(s))} x2={sx(full(s))} y1={y0 + off(p)} y2={y0 + off(p) + gr(s).length * rh} stroke='var(--cds-chart-reference)' strokeDasharray='5 4' />{ticks.map(t => <line key={t} x1={sx(t)} x2={sx(t)} y1={y0 + off(p)} y2={y0 + off(p) + gr(s).length * rh} stroke='var(--cds-chart-grid)' />)}{gr(s).map((r, i) => <g key={r.group}><text x={left - 8} y={y0 + off(p) + i * rh + rh / 2 + 4} textAnchor='end' fill='var(--cds-text-secondary)'>{r.group}</text><circle cx={sx(wo(s, r.group))} cy={y0 + off(p) + i * rh + rh / 2} r='4.5' fill='none' stroke='var(--cds-chart-muted)' strokeWidth='1.8'><title>{`${s}, without ${r.group}: AUC ${wo(s, r.group).toFixed(3)}`}</title></circle><circle cx={sx(r.auc)} cy={y0 + off(p) + i * rh + rh / 2} r='4.5' fill='var(--cds-chart-categorical-1)' {...datum(r, 'auc')}><title>{`${s}, only ${r.group}: AUC ${r.auc.toFixed(3)}`}</title></circle></g>)}{p === sg.length - 1 ? ticks.map(t => <text key={t} x={sx(t)} y={y0 + off(p) + gr(s).length * rh + 16} textAnchor='middle' fill='var(--cds-text-secondary)'>{t.toFixed(1)}</text>) : null}</g>)}
</svg>;
"""
# ---------- Fig 8
rows8=[dict(signal=s['signal'],variant=s['variant'],mean=s['mean'],lo=s['lo'],hi=s['hi'],auc=s['auc']) for s in SEC]
b8="""
const left=190, right=40, y0=84, rh=21, gap=42, xmin=-0.15, xmax=0.75;
const sg = rows.reduce((a, r) => a.includes(r.signal) ? a : [...a, r.signal], []);
const fl = v => Number(v.split(' ')[1].replace(',', ''));
const key = r => (r.variant.includes('template') ? 100 : 0) + fl(r.variant);
const ord = s => rows.filter(r => r.signal === s).sort((a, b) => key(a) - key(b));
const n = ord(sg.at(0)).length;
const sx = v => left + (v - xmin) / (xmax - xmin) * (760 - left - right);
const ticks = [0, 0.2, 0.4, 0.6];
const pOff = p => p * (n * rh + gap);
const frag = s => ord(s).filter(r => r.lo <= 0).length;
const colr = r => r.variant.includes('primary') ? 'var(--cds-chart-categorical-1)' : 'var(--cds-chart-muted)';
return <svg viewBox={`0 0 760 ${y0 + sg.length * (n * rh + gap)}`} role='img' aria-label='Transfer stays supported in every locked-test variant; funder and bundle are positive but fragile' fontSize='12'>
<text data-claude-text-id='title' x='20' y='28' fontSize='16' fill='var(--cds-text-primary)'>Transfer holds in every variant; funder and bundle stay positive but their intervals can reach 0</text>
<text data-claude-text-id='subtitle' x='20' y='48' fill='var(--cds-text-secondary)'>Locked test, configuration C, AUPRC difference B2 minus best baseline, 95% interval (500 resamples). Exploratory; cannot change a class.</text>
{sg.map((s, p) => <g key={s} data-claude-anchor={'panel-' + s}><text x={left} y={y0 + pOff(p) - 10} fill='var(--cds-text-primary)'>{`${s}: interval includes 0 in ${frag(s)} of ${n} variants`}</text>{ticks.map(t => <g key={t}><line x1={sx(t)} x2={sx(t)} y1={y0 + pOff(p)} y2={y0 + pOff(p) + n * rh} stroke={t === 0 ? 'var(--cds-chart-axis)' : 'var(--cds-chart-grid)'} />{p === sg.length - 1 ? <text x={sx(t)} y={y0 + pOff(p) + n * rh + 16} textAnchor='middle' fill='var(--cds-text-secondary)'>{t.toFixed(1)}</text> : null}</g>)}{ord(s).map((r, i) => <g key={r.variant}><text x={left - 8} y={y0 + pOff(p) + i * rh + rh / 2 + 4} textAnchor='end' fill='var(--cds-text-secondary)'>{r.variant}</text><line x1={sx(r.lo)} x2={sx(r.hi)} y1={y0 + pOff(p) + i * rh + rh / 2} y2={y0 + pOff(p) + i * rh + rh / 2} stroke={colr(r)} strokeWidth='2' /><circle cx={sx(r.mean)} cy={y0 + pOff(p) + i * rh + rh / 2} r='4.5' fill={r.lo <= 0 ? 'none' : colr(r)} stroke={colr(r)} strokeWidth='1.8' {...datum(r, 'mean')}><title>{`${r.signal}, ${r.variant}: ${r.mean.toFixed(3)} (${r.lo.toFixed(3)}, ${r.hi.toFixed(3)}); AUC ${r.auc.toFixed(3)}`}</title></circle></g>)}</g>)}
</svg>;
"""
charts={'f2':('h1-primary-by-window',f2rows,b2),'f3':('h1-equivalence-by-cell',rows3,b3),'f4':('h1-grid-by-window',rows4,b4),'f5':('h1-null-calibration',rows5,b5),'f7':('rqa-group-ablation',rows7,b7),'f8':('rqa-locked-test-sensitivity',rows8,b8)}
out={k:code(*v) for k,v in charts.items()}
json.dump(out,open('charts.json','w'))
for k,v in out.items(): print(k,len(v))
