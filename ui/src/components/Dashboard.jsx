import { useState, useRef, useEffect, useCallback } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import axios from 'axios'

const API = 'http://localhost:8000'
const M = "'Share Tech Mono',monospace"
const T = "'Orbitron',sans-serif"
const G = '#00ff88', C = '#00e5ff', A = '#ffb300', R = '#ff1744'

// ─── Tiny helpers ───────────────────────────────────────────
const fmt = s => `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`
const rnd = (lo, hi) => (Math.random() * (hi - lo) + lo).toFixed(1)
const hex4 = () => Math.floor(Math.random() * 0xffff).toString(16).toUpperCase().padStart(4, '0')

// ─── HUD corner-bracket wrapper ─────────────────────────────
const HUD = ({ children, col = G, style = {}, className = '' }) => {
    const s = { position: 'absolute', width: 12, height: 12, zIndex: 3 }
    return (
        <div style={{ position: 'relative', ...style }} className={className}>
            <div style={{ ...s, top: 0, left: 0, borderTop: `2px solid ${col}`, borderLeft: `2px solid ${col}` }} />
            <div style={{ ...s, top: 0, right: 0, borderTop: `2px solid ${col}`, borderRight: `2px solid ${col}` }} />
            <div style={{ ...s, bottom: 0, left: 0, borderBottom: `2px solid ${col}`, borderLeft: `2px solid ${col}` }} />
            <div style={{ ...s, bottom: 0, right: 0, borderBottom: `2px solid ${col}`, borderRight: `2px solid ${col}` }} />
            {children}
        </div>
    )
}

// ─── Panel with header ───────────────────────────────────────
const Panel = ({ title, sub, col = G, children, style = {}, bodyStyle = {} }) => (
    <HUD col={col} style={{
        background: 'rgba(6,13,6,0.94)', border: `1px solid ${col}22`,
        borderRadius: 2, display: 'flex', flexDirection: 'column', overflow: 'hidden', ...style
    }}>
        <div style={{
            padding: '5px 8px', borderBottom: `1px solid ${col}18`, flexShrink: 0,
            display: 'flex', alignItems: 'center', justifyContent: 'space-between'
        }}>
            <div>
                <div style={{
                    fontFamily: T, fontSize: 8, fontWeight: 700, letterSpacing: '0.12em',
                    color: col, textShadow: `0 0 8px ${col}80`
                }}>{title}</div>
                {sub && <div style={{ fontFamily: M, fontSize: 7, color: C, marginTop: 1 }}>{sub}</div>}
            </div>
            <motion.div animate={{ opacity: [1, 0.3, 1] }} transition={{ duration: 1.4, repeat: Infinity }}
                style={{ width: 5, height: 5, borderRadius: '50%', background: col, boxShadow: `0 0 6px ${col}` }} />
        </div>
        <div style={{ flex: 1, overflow: 'hidden', ...bodyStyle }}>{children}</div>
    </HUD>
)

// ─── Spinning ring ───────────────────────────────────────────
const Ring = ({ size, color, duration, rev }) => (
    <motion.div animate={{ rotate: rev ? -360 : 360 }} transition={{ duration, repeat: Infinity, ease: 'linear' }}
        style={{
            position: 'absolute', inset: size, borderRadius: '50%',
            border: `1px solid ${color}`, boxShadow: `0 0 6px ${color}50`
        }} />
)

// ─── Scan line ───────────────────────────────────────────────
const ScanLine = ({ col = G }) => (
    <motion.div animate={{ top: ['-3px', '103%'] }} transition={{ duration: 2.2, repeat: Infinity, ease: 'linear' }}
        style={{
            position: 'absolute', left: 0, right: 0, height: 2, pointerEvents: 'none', zIndex: 5,
            background: `linear-gradient(transparent,${col},transparent)`, boxShadow: `0 0 8px ${col}`
        }} />
)

// ─── Confidence bar ──────────────────────────────────────────
const Bar = ({ pct, col = G, height = 4 }) => (
    <div style={{ height, background: 'rgba(255,255,255,0.06)', borderRadius: 1, overflow: 'hidden' }}>
        <motion.div initial={{ width: 0 }} animate={{ width: `${pct}%` }} transition={{ duration: 1.2, ease: 'easeOut' }}
            style={{ height: '100%', background: col, boxShadow: `0 0 6px ${col}80` }} />
    </div>
)

// ─── Live data stream lines ──────────────────────────────────
const LOGS = [
    '[08:05:02] Scrolling treesitting...   019000000 ...',
    '[08:05:02] Scrolling proseening...    0200352800',
    '[08:01:02] Scrolling Logs logs...     000831111  001390001111010',
    '[08:00:01] Preboosting b0xoreeing...  010000001  0000000100100',
    '[08:05:02] Retouting Streat Togs...   315510011  000000101002010',
    '[08:03:02] Scrollong Streat Togs...   01011000   ...',
    '[08:00:02] Real-time packet analysi.. 001102010  ...',
    '[08:05:02] Scrolling treesitting...   019000000 ...',
    '[08:05:02] Scrolling proseening...    0200352800',
    '[08:01:02] Scanning biometrics DB...  000831111  001390001111010',
    '[08:00:01] Ensemble scoring match...  010000001  0000000101001',
    '[08:05:02] ArcFace embedding pass...  315510011  000000101002010',
    '[08:03:02] FAISS index query done...  01011000   ...',
    '[08:00:02] Top-K match returned...    001102010  ...',
]
const DataStream = () => (
    <div style={{ height: '100%', overflow: 'hidden', position: 'relative' }}>
        <motion.div animate={{ y: ['0%', '-50%'] }} transition={{ duration: 10, repeat: Infinity, ease: 'linear' }}>
            {[...LOGS, ...LOGS].map((l, i) => (
                <div key={i} style={{
                    fontFamily: M, fontSize: 8, color: 'rgba(0,255,136,0.65)',
                    padding: '2px 8px', lineHeight: 1.6, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis'
                }}>
                    {l}
                </div>
            ))}
        </motion.div>
    </div>
)

// ─── Waveform SVG ────────────────────────────────────────────
const Waveform = ({ col = G }) => {
    const [pts, setPts] = useState([])
    useEffect(() => {
        const gen = () => {
            const arr = []
            for (let i = 0; i <= 120; i++) arr.push({ x: i * (400 / 120), y: 40 + Math.sin(i * 0.4) * 12 + Math.sin(i * 1.1) * 8 + Math.random() * 6 })
            setPts(arr)
        }
        gen(); const t = setInterval(gen, 600); return () => clearInterval(t)
    }, [])
    const d = pts.length ? 'M' + pts.map(p => `${p.x},${p.y}`).join('L') : ''
    return (
        <svg viewBox="0 0 400 80" style={{ width: '100%', height: 56, display: 'block' }}>
            <defs>
                <linearGradient id="wg" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor={col} stopOpacity="0.4" />
                    <stop offset="100%" stopColor={col} stopOpacity="0" />
                </linearGradient>
            </defs>
            {pts.length && <>
                <motion.path d={d + 'L400,80 L0,80 Z'} fill="url(#wg)" animate={{ opacity: [0.3, 0.6, 0.3] }} transition={{ duration: 1.5, repeat: Infinity }} />
                <motion.path d={d} fill="none" stroke={col} strokeWidth="1.5"
                    style={{ filter: `drop-shadow(0 0 3px ${col})` }}
                    animate={{ opacity: [0.7, 1, 0.7] }} transition={{ duration: 0.8, repeat: Infinity }} />
            </>}
        </svg>
    )
}

// ─── Threat gauge ────────────────────────────────────────────
const Gauge = ({ pct = 72 }) => {
    const col = pct > 75 ? R : pct > 45 ? A : G
    const angle = -135 + pct * 2.7
    return (
        <div style={{ textAlign: 'center', padding: '8px 0' }}>
            <svg viewBox="0 0 120 70" style={{ width: '100%', maxWidth: 120, display: 'block', margin: '0 auto' }}>
                {/* arc background */}
                {[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11].map(i => {
                    const a = (-135 + i * 22.5) * Math.PI / 180
                    const x = 60 + 46 * Math.cos(a), y = 60 + 46 * Math.sin(a)
                    const segCol = i < 4 ? G : i < 8 ? A : R
                    return <circle key={i} cx={x} cy={y} r={3} fill={pct > i * 9 ? segCol : 'rgba(255,255,255,0.08)'} />
                })}
                {/* needle */}
                <motion.line initial={{ rotate: -135, originX: '60px', originY: '60px' }}
                    animate={{ rotate: angle, originX: '60px', originY: '60px' }} transition={{ duration: 1.5, ease: 'easeOut' }}
                    x1="60" y1="60" x2="60" y2="20" stroke={col} strokeWidth="2" strokeLinecap="round"
                    style={{ transformOrigin: '60px 60px' }} />
                <circle cx="60" cy="60" r="4" fill={col} style={{ filter: `drop-shadow(0 0 4px ${col})` }} />
                <text x="60" y="72" textAnchor="middle" fill={col} fontSize="6" fontFamily={T} fontWeight="700">
                    {pct > 75 ? 'HIGH' : pct > 45 ? 'MEDIUM-HIGH' : 'LOW'}
                </text>
            </svg>
        </div>
    )
}

// ─── Incident timeline ───────────────────────────────────────
const EVENTS = ['CYBER EVENT', 'CYBER EVENTS', 'CYBER CAGER EVENT', 'CYBER EVENT', 'CYBER EVENT EVENTS', 'CYBER EVENT DATA', 'CYBER EVENT ERROS']
const MONTHS = ['OCT', 'MAR', 'NUKE', 'DEC', 'JAN', 'FEB', 'RON', 'APR']
const Timeline = () => (
    <div style={{ padding: '4px 6px', overflow: 'auto', height: '100%' }}>
        <div style={{ display: 'flex', gap: 4, marginBottom: 4, paddingLeft: 80 }}>
            {MONTHS.map(m => <span key={m} style={{ fontFamily: M, fontSize: 6, color: 'rgba(0,255,136,.4)', minWidth: 28, textAlign: 'center' }}>{m}</span>)}
        </div>
        {EVENTS.map((e, i) => (
            <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 4, marginBottom: 3 }}>
                <span style={{
                    fontFamily: M, fontSize: 7, color: 'rgba(0,255,136,.5)', width: 76, flexShrink: 0,
                    overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap'
                }}>{e}</span>
                <div style={{ position: 'relative', flex: 1, height: 6, background: 'rgba(0,255,136,0.06)', borderRadius: 1 }}>
                    <motion.div initial={{ width: 0, x: `${20 + i * 8}%` }}
                        animate={{ width: `${15 + Math.random() * 25}%` }} transition={{ duration: 1, delay: i * 0.1 }}
                        style={{
                            position: 'absolute', height: '100%',
                            background: i % 3 === 0 ? C : i % 3 === 1 ? G : A,
                            borderRadius: 1, left: `${15 + i * 5}%`,
                            boxShadow: `0 0 4px ${i % 3 === 0 ? C : i % 3 === 1 ? G : A}`
                        }} />
                </div>
            </div>
        ))}
    </div>
)

// ─── System diagnostics ──────────────────────────────────────
const DiagRow = ({ label, value, pct, col = G }) => (
    <div style={{ marginBottom: 8 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 3 }}>
            <span style={{ fontFamily: M, fontSize: 8, color: 'rgba(0,255,136,.5)', letterSpacing: '0.04em' }}>{label}</span>
            <span style={{ fontFamily: T, fontSize: 8, fontWeight: 700, color: col }}>{value}</span>
        </div>
        <Bar pct={pct} col={col} height={5} />
    </div>
)

// ─── Fingerprint display ─────────────────────────────────────
const FingerPrint = ({ sketch }) => (
    <div style={{
        position: 'relative', height: 160, display: 'flex', alignItems: 'center', justifyContent: 'center',
        background: 'rgba(0,0,0,0.4)'
    }}>
        {/* rings */}
        <div style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            {[0, 1, 2].map(i => (
                <motion.div key={i} animate={{ opacity: [0.3 + i * 0.2, 0.8 + i * 0.1, 0.3 + i * 0.2], scale: [1, 1.04, 1] }}
                    transition={{ duration: 2 + i * 0.5, repeat: Infinity, delay: i * 0.4 }}
                    style={{
                        position: 'absolute', width: 120 - i * 28, height: 120 - i * 28, borderRadius: '50%',
                        border: `1px solid ${G}`, boxShadow: `0 0 ${8 + i * 4}px ${G}60`
                    }} />
            ))}
        </div>
        {sketch?.preview ? (
            <div style={{ position: 'relative', width: 100, height: 120, zIndex: 2 }}>
                <img src={sketch.preview} alt="" style={{
                    width: '100%', height: '100%', objectFit: 'cover',
                    filter: 'grayscale(1) brightness(1.2) contrast(1.3)', borderRadius: 2
                }} />
                <ScanLine />
                {/* grid overlay */}
                <div style={{
                    position: 'absolute', inset: 0,
                    backgroundImage: `linear-gradient(${G}08 1px,transparent 1px),linear-gradient(90deg,${G}08 1px,transparent 1px)`,
                    backgroundSize: '12px 12px'
                }} />
            </div>
        ) : (
            <div style={{ zIndex: 2, textAlign: 'center' }}>
                <div style={{ fontFamily: M, fontSize: 32, color: `${G}30`, lineHeight: 1 }}>◎</div>
                <div style={{ fontFamily: M, fontSize: 7, color: `${G}40`, marginTop: 6, letterSpacing: '0.08em' }}>AWAITING INPUT</div>
            </div>
        )}
        <ScanLine />
    </div>
)

// ─── Face matching grid ──────────────────────────────────────
const FaceGrid = ({ results }) => {
    const ms = results?.ensemble_matches ?? []
    return (
        <div style={{ padding: '4px 6px', display: 'flex', flexDirection: 'column', gap: 4, height: '100%', overflow: 'auto' }}>
            {ms.slice(0, 3).map((m, i) => {
                const conf = Math.min(m.similarity ?? 0, 100)
                const col = conf >= 60 ? G : conf >= 35 ? A : R
                return (
                    <div key={i} style={{
                        display: 'flex', gap: 4, alignItems: 'stretch',
                        background: i === 0 ? 'rgba(0,255,136,0.04)' : 'rgba(0,0,0,0.3)',
                        border: `1px solid ${col}22`, borderRadius: 2, padding: 4
                    }}>
                        {/* 3 face slots */}
                        {[0, 1, 2].map(j => (
                            <div key={j} style={{
                                width: 56, height: 64, borderRadius: 2, overflow: 'hidden', flexShrink: 0,
                                border: `1px solid ${j === 0 ? col : 'rgba(0,255,136,0.1)'}`, background: 'rgba(0,0,0,0.5)',
                                position: 'relative'
                            }}>
                                {j === 0 && <img src={`${API}/database/images/${m.filename}`} alt=""
                                    style={{ width: '100%', height: '100%', objectFit: 'cover', objectPosition: 'top' }}
                                    onError={e => { e.target.style.display = 'none' }} />}
                                {j > 0 && <div style={{
                                    width: '100%', height: '100%', display: 'flex', alignItems: 'center',
                                    justifyContent: 'center', fontFamily: M, fontSize: 9, color: `${G}20`
                                }}>◈</div>}
                                {j === 0 && i === 0 && <ScanLine />}
                            </div>
                        ))}
                        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 3 }}>
                            <div style={{
                                fontFamily: T, fontSize: 14, fontWeight: 900, color: col,
                                textShadow: `0 0 10px ${col}80`
                            }}>{conf.toFixed(0)}%</div>
                            <Bar pct={conf} col={col} height={3} />
                            <div style={{
                                fontFamily: M, fontSize: 7, color: `${col}80`, letterSpacing: '0.04em',
                                overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap'
                            }}>
                                #{i + 1} · {m.filename?.replace(/\.[^.]+$/, '')}
                            </div>
                        </div>
                    </div>
                )
            })}
            {ms.length === 0 && (
                <div style={{
                    flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center',
                    fontFamily: M, fontSize: 8, color: `${G}30`, letterSpacing: '0.08em'
                }}>
                    NO MATCHES — RUN PIPELINE
                </div>
            )}
            {ms.length > 0 && (
                <div style={{
                    padding: '3px 0', borderTop: `1px solid ${G}15`, fontFamily: M, fontSize: 7,
                    color: `${G}50`, letterSpacing: '0.06em'
                }}>
                    SUBJECT ID: {ms[0]?.filename?.replace(/\.[^.]+$/, '') ?? '—'} · CONFIDENCE: {Math.min(ms[0]?.similarity ?? 0, 100).toFixed(0)}%
                </div>
            )}
        </div>
    )
}

// ─── Threat intelligence feed ────────────────────────────────
const ThreatFeed = () => {
    const items = [
        { title: 'EMERGING INTELLIGENCE FEED', txt: 'Emerging threats updates aqooces awocing cyber-attacks apetises continually emerging.' },
        { title: 'UPDATED INTELLIGENCE ATTACK MAP', txt: 'Reccepting threats-arendeavot on target pretesned to yentllacks.' },
        { title: "THREAT'S INTELLIGENCE FEED", txt: 'Emerging threats ndseets satoonery exist eraconea-tion eetos continue to to umentiest cybers cyberattacks.' },
    ]
    return (
        <div style={{ padding: '4px 6px', display: 'flex', flexDirection: 'column', gap: 6, height: '100%', overflow: 'auto' }}>
            {items.map((it, i) => (
                <div key={i} style={{ paddingBottom: 5, borderBottom: i < items.length - 1 ? `1px solid ${G}10` : 'none' }}>
                    <div style={{ fontFamily: T, fontSize: 7, fontWeight: 700, color: C, marginBottom: 2, letterSpacing: '0.06em' }}>{it.title}</div>
                    <div style={{ fontFamily: M, fontSize: 7, color: 'rgba(0,255,136,.45)', lineHeight: 1.5 }}>{it.txt}</div>
                </div>
            ))}
        </div>
    )
}

// ─── Geo map (SVG world outline placeholder) ─────────────────
const GeoMap = () => {
    const [lines, setLines] = useState([])
    useEffect(() => {
        setLines([{ x1: 30, y1: 30, x2: 160, y2: 50 }, { x1: 160, y1: 50, x2: 200, y2: 70 }, { x1: 80, y1: 20, x2: 200, y2: 70 }])
    }, [])
    return (
        <div style={{ padding: '4px 6px', height: '100%', background: 'rgba(0,0,0,0.4)', position: 'relative' }}>
            <svg viewBox="0 0 240 90" style={{ width: '100%', height: '100%', display: 'block' }}>
                {/* simple continent shapes */}
                <path d="M20,20 Q40,15 60,22 Q80,28 85,20 Q90,12 100,18 Q110,24 105,32 Q95,40 75,38 Q55,36 40,42 Q25,48 20,38 Z"
                    fill="none" stroke={`${G}30`} strokeWidth="0.5" />
                <path d="M110,15 Q125,10 145,18 Q165,26 170,22 Q180,15 195,20 Q205,25 200,35 Q190,45 175,43 Q160,41 148,38 Q130,34 115,30 Q105,25 110,15 Z"
                    fill="none" stroke={`${G}30`} strokeWidth="0.5" />
                <path d="M50,50 Q65,46 80,55 Q90,62 85,70 Q75,78 60,75 Q45,72 42,62 Q38,52 50,50 Z"
                    fill="none" stroke={`${G}30`} strokeWidth="0.5" />
                <path d="M150,50 Q165,46 180,55 Q190,62 185,70 Q175,78 160,75 Q145,72 142,62 Q138,52 150,50 Z"
                    fill="none" stroke={`${G}30`} strokeWidth="0.5" />
                {/* attack lines */}
                {lines.map((l, i) => (
                    <motion.line key={i} x1={l.x1} y1={l.y1} x2={l.x2} y2={l.y2}
                        stroke={i % 2 === 0 ? A : C} strokeWidth="0.8" opacity="0.8"
                        strokeDasharray="4 2"
                        animate={{ strokeDashoffset: [0, -12] }} transition={{ duration: 1.5, repeat: Infinity, ease: 'linear' }} />
                ))}
                {/* nodes */}
                {lines.map((l, i) => [
                    <motion.circle key={`a${i}`} cx={l.x1} cy={l.y1} r="2" fill={A}
                        animate={{ r: [1.5, 3, 1.5] }} transition={{ duration: 1.2, repeat: Infinity, delay: i * 0.3 }} />,
                    <motion.circle key={`b${i}`} cx={l.x2} cy={l.y2} r="2" fill={C}
                        animate={{ r: [1.5, 3, 1.5] }} transition={{ duration: 1.2, repeat: Infinity, delay: i * 0.5 }} />,
                ])}
                <text x="100" y="40" textAnchor="middle" fill="rgba(0,255,136,0.2)" fontSize="5" fontFamily={M}>ORIGIN</text>
                <text x="200" y="68" textAnchor="middle" fill="rgba(0,229,255,0.2)" fontSize="5" fontFamily={M}>KRAGET</text>
            </svg>
        </div>
    )
}

// ─── Processing overlay ──────────────────────────────────────
const STAGES = ['SKETCH PRE-PROCESSING', 'FACE SYNTHESIS (SD 1.5)', 'BIOMETRIC ENCODING', 'DATABASE SWEEP', 'ENSEMBLE SCORING']
const ProcOverlay = ({ stage, elapsed }) => {
    const [d, setD] = useState('')
    useEffect(() => { const t = setInterval(() => setD(x => x.length < 3 ? x + '.' : ''), 400); return () => clearInterval(t) }, [])
    return (
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            style={{
                position: 'absolute', inset: 0, zIndex: 60, background: 'rgba(6,13,6,0.97)', backdropFilter: 'blur(10px)',
                display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 28
            }}>
            <div style={{ fontFamily: T, fontSize: 24, fontWeight: 900, color: G, textShadow: `0 0 20px ${G}60`, letterSpacing: '0.12em' }}>
                ANALYZING{d}
            </div>
            <div style={{ position: 'relative', width: 130, height: 130 }}>
                {[0, 1, 2].map(i => (
                    <motion.div key={i} animate={{ rotate: i % 2 == 0 ? 360 : -360 }} transition={{ duration: 2 + i * .8, repeat: Infinity, ease: 'linear' }}
                        style={{
                            position: 'absolute', inset: i * 18, borderRadius: '50%',
                            border: `1px solid ${i === 0 ? G : i === 1 ? C : A}`, boxShadow: `0 0 ${10 + i * 6}px ${i === 0 ? G : i === 1 ? C : A}50`
                        }} />
                ))}
                <div style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', flexDirection: 'column', gap: 4 }}>
                    <div style={{ fontFamily: T, fontSize: 20, fontWeight: 900, color: G }}>{fmt(elapsed)}</div>
                    <div style={{ fontFamily: M, fontSize: 7, color: `${G}50`, letterSpacing: '0.1em' }}>ELAPSED</div>
                </div>
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 7, width: 320 }}>
                {STAGES.map((s, i) => {
                    const done = i < stage, act = i === stage
                    const col = done ? G : act ? C : 'rgba(255,255,255,0.15)'
                    return (
                        <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                            <div style={{
                                width: 18, height: 18, borderRadius: '50%', flexShrink: 0,
                                background: done ? G : act ? 'rgba(0,229,255,0.15)' : 'rgba(255,255,255,0.05)',
                                border: `1px solid ${col}`, display: 'flex', alignItems: 'center', justifyContent: 'center',
                                fontFamily: M, fontSize: 9, fontWeight: 800, color: done ? '#000' : col
                            }}>
                                {done ? '✓' : i + 1}
                            </div>
                            <div style={{ fontFamily: M, fontSize: 10, color: col, flex: 1, letterSpacing: '0.05em' }}>{s}</div>
                            {act && <motion.div animate={{ rotate: 360 }} transition={{ duration: .8, repeat: Infinity, ease: 'linear' }}
                                style={{ width: 10, height: 10, borderRadius: '50%', border: `2px solid ${C}30`, borderTopColor: C }} />}
                        </div>
                    )
                })}
            </div>
        </motion.div>
    )
}

// ─── Upload zone ─────────────────────────────────────────────
const UploadZone = ({ sketch, onUpload, onErr, processing }) => {
    const ref = useRef(null)
    const [drag, setDrag] = useState(false)
    const [busy, setBusy] = useState(false)
    const [err, setErr] = useState(null)
    const handle = async file => {
        if (!file) return
        const ext = (file.name.split('.').pop() || '').toLowerCase()
        if (!['jpg', 'jpeg', 'png', 'bmp', 'webp'].includes(ext) && !file.type.startsWith('image/')) {
            setErr('INVALID FORMAT'); onErr?.('Not an image'); return
        }
        setErr(null); setBusy(true)
        try {
            const fd = new FormData(); fd.append('file', file)
            const r = await axios.post(`${API}/api/upload-sketch`, fd, { timeout: 30000 })
            if (r.data?.success) onUpload({ file, filename: r.data.filename, preview: URL.createObjectURL(file) })
            else throw new Error(r.data?.message)
        } catch (e) { const m = e.response?.data?.detail || e.message || 'Upload failed'; setErr(m); onErr?.(m) }
        finally { setBusy(false) }
    }
    return (
        <div onDragOver={e => { e.preventDefault(); setDrag(true) }} onDragLeave={() => setDrag(false)}
            onDrop={e => { e.preventDefault(); setDrag(false); handle(e.dataTransfer.files[0]) }}
            onClick={() => !busy && !processing && ref.current?.click()}
            className="upload-zone"
            style={{
                border: `1px dashed ${err ? R : drag ? C : sketch ? G : `${G}25`}`, borderRadius: 3,
                cursor: (busy || processing) ? 'not-allowed' : 'pointer', padding: '8px 10px',
                background: drag ? `${C}08` : err ? `${R}05` : 'rgba(0,0,0,0.3)', transition: 'all .2s',
                display: 'flex', alignItems: 'center', gap: 10
            }}>
            <input ref={ref} type="file" accept="image/*" style={{ display: 'none' }}
                onChange={e => { handle(e.target.files[0]); e.target.value = '' }} disabled={busy || processing} />
            <div style={{
                width: 30, height: 30, borderRadius: '50%', border: `1px solid ${err ? R : G}40`,
                display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0, fontSize: 14,
                color: err ? R : `${G}60`
            }}>{busy ? '⟳' : err ? '✕' : sketch ? '✓' : '⊕'}</div>
            <div>
                <div style={{ fontFamily: M, fontSize: 9, color: err ? R : sketch ? G : `${G}60`, letterSpacing: '0.06em' }}>
                    {busy ? 'UPLOADING…' : sketch ? `LOADED: ${sketch.filename}` : err ? `ERR: ${err}` : 'UPLOAD FORENSIC SKETCH'}
                </div>
                {!sketch && !err && <div style={{ fontFamily: M, fontSize: 7, color: `${G}30`, marginTop: 2 }}>JPG · PNG · BMP · CLICK OR DRAG</div>}
            </div>
        </div>
    )
}

// ─── Main Dashboard ──────────────────────────────────────────
export default function Dashboard() {
    const [sketch, setSketch] = useState(null)
    const [results, setResults] = useState(null)
    const [processing, setProcessing] = useState(false)
    const [stage, setStage] = useState(0)
    const [elapsed, setElapsed] = useState(0)
    const [alert, setAlert] = useState(null)
    const [cfg, setCfg] = useState({ gender: 'male', vars: 6 })
    const [report, setReport] = useState(false)
    const [time, setTime] = useState(new Date())
    const [threatPct] = useState(72)

    useEffect(() => { const t = setInterval(() => setTime(new Date()), 1000); return () => clearInterval(t) }, [])

    const flash = (msg, type) => { setAlert({ msg, type }); setTimeout(() => setAlert(null), 5000) }

    useEffect(() => {
        ; (async () => {
            try {
                const r = await axios.get(`${API}/api/latest-result`, { timeout: 4000 })
                if (r.data?.success && r.data?.results) { setResults(r.data.results); return }
            } catch { }
            try {
                const r = await axios.get(`${API}/api/jobs`, { timeout: 4000 })
                const jobs = r.data?.jobs ?? []
                if (jobs.length) {
                    const r2 = await axios.get(`${API}/api/results/${jobs[0].job_id}`, { timeout: 4000 })
                    setResults({ ...r2.data, job_id: jobs[0].job_id })
                }
            } catch { }
        })()
    }, [])

    useEffect(() => {
        if (!processing) { setElapsed(0); return }
        const t = setInterval(() => setElapsed(s => s + 1), 1000); return () => clearInterval(t)
    }, [processing])
    useEffect(() => {
        if (!processing) { setStage(0); return }
        const t = setInterval(() => setStage(s => Math.min(s + 1, STAGES.length - 1)), 28000); return () => clearInterval(t)
    }, [processing])

    const runPipeline = async () => {
        if (!sketch) { flash('NO SKETCH — UPLOAD EVIDENCE FIRST', 'err'); return }
        setProcessing(true); setResults(null); setStage(0)
        try {
            const fd = new FormData()
            fd.append('sketch_filename', sketch.filename)
            fd.append('num_variations', cfg.vars)
            fd.append('gender', cfg.gender)
            fd.append('top_k', 5)
            const r = await axios.post(`${API}/api/run-pipeline`, fd, { timeout: 1800000 })
            setResults(r.data.results); flash('PIPELINE COMPLETE · MATCH IDENTIFIED', 'ok')
        } catch (e) { flash(e.response?.data?.detail || 'PIPELINE FAILURE', 'err') }
        finally { setProcessing(false) }
    }

    const ms = results?.ensemble_matches ?? []
    const best = ms[0]
    const bestConf = best ? Math.min(best.similarity ?? 0, 100) : 0
    const confCol = bestConf >= 60 ? G : bestConf >= 35 ? A : R

    return (
        <div style={{
            height: '100vh', overflow: 'hidden', background: '#060d06', fontFamily: M,
            display: 'flex', flexDirection: 'column', position: 'relative'
        }}>

            {/* BG effects */}
            <div className="grid-bg" /><div className="scanlines" />

            {/* ── TOP BAR ── */}
            <div style={{
                flexShrink: 0, background: 'rgba(6,13,6,0.97)', borderBottom: `1px solid ${G}20`,
                padding: '4px 12px', display: 'flex', alignItems: 'center', justifyContent: 'space-between',
                zIndex: 20, position: 'relative'
            }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
                    <div>
                        <div className="glitch" style={{
                            fontFamily: T, fontSize: 12, fontWeight: 900, color: G,
                            textShadow: `0 0 15px ${G}70`, letterSpacing: '0.15em'
                        }}>CYBERTRACK FORENSIC INTELLIGENCE</div>
                        <div style={{ fontFamily: M, fontSize: 7, color: `${G}40`, letterSpacing: '0.1em', marginTop: 1 }}>
                            {processing ? `⚡ ANALYSIS IN PROGRESS · ${fmt(elapsed)} ELAPSED` : `SECURE CHANNEL ACTIVE · ${time.toTimeString().slice(0, 8)} · CLEARANCE LV.4`}
                        </div>
                    </div>
                </div>
                {/* Threat bar */}
                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                    <span style={{ fontFamily: T, fontSize: 7, fontWeight: 700, color: A, letterSpacing: '0.1em' }}>THREAT LEVEL:</span>
                    <div style={{ display: 'flex', gap: 2 }}>
                        {Array.from({ length: 14 }, (_, i) => (
                            <div key={i} style={{
                                width: 14, height: 8, background: i < 10 ? A : `${A}20`,
                                borderRadius: 1, boxShadow: i < 10 ? `0 0 4px ${A}60` : 'none'
                            }} />
                        ))}
                    </div>
                    <span style={{ fontFamily: T, fontSize: 8, fontWeight: 700, color: A }}>{threatPct}%</span>
                </div>
                {/* Run button */}
                <motion.button whileHover={{ scale: 1.03, boxShadow: `0 0 20px ${G}50` }} whileTap={{ scale: .97 }}
                    onClick={runPipeline} disabled={processing}
                    style={{
                        padding: '6px 16px', borderRadius: 2, fontFamily: T, fontSize: 9, fontWeight: 700,
                        letterSpacing: '0.1em', cursor: processing ? 'not-allowed' : 'pointer', textTransform: 'uppercase',
                        background: processing ? `${G}08` : `${G}12`, border: `1px solid ${processing ? `${G}20` : `${G}50`}`,
                        color: processing ? `${G}40` : G, textShadow: processing ? 'none' : `0 0 8px ${G}60`
                    }}>
                    {processing ? 'RUNNING…' : '▶ INITIATE PIPELINE'}
                </motion.button>
            </div>

            {/* Alert */}
            <AnimatePresence>
                {alert && (
                    <motion.div initial={{ height: 0, opacity: 0 }} animate={{ height: 'auto', opacity: 1 }} exit={{ height: 0, opacity: 0 }}
                        style={{
                            flexShrink: 0, padding: '4px 12px', fontFamily: M, fontSize: 9, letterSpacing: '0.06em', zIndex: 20,
                            color: alert.type === 'ok' ? G : R,
                            background: alert.type === 'ok' ? `${G}08` : `${R}08`,
                            borderBottom: `1px solid ${alert.type === 'ok' ? `${G}20` : `${R}20`}`
                        }}>
                        [{alert.type === 'ok' ? 'OK' : 'ERR'}] {alert.msg}
                    </motion.div>
                )}
            </AnimatePresence>

            {/* ── MAIN GRID ── */}
            <div style={{
                flex: 1, overflow: 'hidden', display: 'grid', position: 'relative', zIndex: 5,
                gridTemplateColumns: '220px 1fr 220px', gridTemplateRows: '1fr 1fr', gap: 6, padding: 6
            }}>

                {/* COL 1 ROW 1 — Subject ID + Fingerprint scanner */}
                <Panel title="SUBJECT IDENTIFICATION" sub={processing ? "ANALYSIS IN PROGRESS" : (best ? "MATCH CONFIRMED" : "AWAITING INPUT")}
                    col={best ? G : processing ? C : `${G}50`}
                    style={{ gridRow: '1', gridColumn: '1' }}>
                    <div style={{ padding: '4px 6px', fontFamily: M, fontSize: 8, color: `${G}60`, marginBottom: 2 }}>
                        FINGERPRINT BIOMETRIC SCANNER
                    </div>
                    <FingerPrint sketch={sketch} />
                    <div style={{ padding: '6px 8px' }}>
                        <UploadZone sketch={sketch}
                            onUpload={d => { setSketch(d); flash('EVIDENCE LOADED', 'ok') }}
                            onErr={m => flash(m, 'err')} processing={processing} />
                        <div style={{ display: 'flex', gap: 4, marginTop: 6 }}>
                            <button onClick={() => setSketch(null)}
                                style={{
                                    flex: 1, padding: '5px', borderRadius: 2, fontFamily: M, fontSize: 8, cursor: 'pointer',
                                    background: `${R}08`, border: `1px solid ${R}20`, color: `${R}60`, letterSpacing: '0.06em'
                                }}>
                                CLEAR
                            </button>
                            <button onClick={runPipeline} disabled={processing || !sketch}
                                style={{
                                    flex: 2, padding: '5px', borderRadius: 2, fontFamily: M, fontSize: 8, cursor: 'pointer',
                                    background: (!processing && sketch) ? `${G}10` : `${G}04`,
                                    border: `1px solid ${(!processing && sketch) ? `${G}40` : `${G}10`}`,
                                    color: (!processing && sketch) ? G : `${G}30`, letterSpacing: '0.06em',
                                    display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 6
                                }}>
                                {processing ? 'RUNNING…' : '▶ ANALYZE'}
                            </button>
                        </div>
                        {/* config */}
                        <div style={{ marginTop: 8, display: 'flex', alignItems: 'center', gap: 6 }}>
                            <span style={{ fontFamily: M, fontSize: 7, color: `${G}40` }}>GENDER:</span>
                            {['male', 'female'].map(g => (
                                <button key={g} onClick={() => setCfg(c => ({ ...c, gender: g }))}
                                    style={{
                                        fontFamily: M, fontSize: 7, padding: '2px 7px', cursor: 'pointer',
                                        background: cfg.gender === g ? `${C}15` : 'transparent',
                                        border: `1px solid ${cfg.gender === g ? `${C}50` : `${C}15`}`,
                                        color: cfg.gender === g ? C : `${C}30`, borderRadius: 2, textTransform: 'uppercase'
                                    }}>
                                    {g}
                                </button>
                            ))}
                        </div>
                        <div style={{ marginTop: 6, display: 'flex', alignItems: 'center', gap: 6 }}>
                            <span style={{ fontFamily: M, fontSize: 7, color: `${G}40` }}>VARIANTS: {cfg.vars}</span>
                            <input type="range" min="2" max="8" value={cfg.vars}
                                onChange={e => setCfg(c => ({ ...c, vars: +e.target.value }))}
                                style={{ flex: 1, accentColor: G }} />
                        </div>
                        <div style={{ marginTop: 6, fontFamily: M, fontSize: 7, color: `${G}30`, lineHeight: 1.8 }}>
                            MATCHING…<br />DATABASE: INTERPOL, FBI, EUROPOL
                        </div>
                    </div>
                </Panel>

                {/* COL 1 ROW 2 — Face identification matching */}
                <Panel title="FACE IDENTIFICATION MATCHING" col={G}
                    style={{ gridRow: '2', gridColumn: '1' }}>
                    <FaceGrid results={results} />
                </Panel>

                {/* COL 2 ROW 1 — Data stream visualization (globe area) */}
                <Panel title="DATA STREAM VISUALIZATIONS" sub="NETWORK THREAT ANALYSIS" col={C}
                    style={{ gridRow: '1', gridColumn: '2' }}>
                    <div style={{
                        position: 'relative', height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center',
                        background: 'radial-gradient(ellipse at center, rgba(0,100,80,0.15) 0%, transparent 70%)'
                    }}>
                        {/* Globe simulation */}
                        <div style={{ position: 'relative', width: 220, height: 220 }}>
                            {[0, 1, 2, 3].map(i => (
                                <motion.div key={i} animate={{ rotate: i % 2 === 0 ? 360 : -360 }}
                                    transition={{ duration: 6 + i * 2, repeat: Infinity, ease: 'linear' }}
                                    style={{
                                        position: 'absolute', inset: i * 24, borderRadius: '50%',
                                        border: `1px solid ${i === 0 ? G : i === 1 ? C : i === 2 ? A : G}${i === 0 ? '40' : '25'}`,
                                        boxShadow: `0 0 ${8 + i * 4}px ${C}20`
                                    }} />
                            ))}
                            {/* Center */}
                            <div style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                                <motion.div animate={{ scale: [1, 1.05, 1], opacity: [0.7, 1, 0.7] }} transition={{ duration: 2, repeat: Infinity }}
                                    style={{
                                        width: 60, height: 60, borderRadius: '50%', background: `radial-gradient(circle,${C}30,${G}10,transparent)`,
                                        border: `1px solid ${C}50`, display: 'flex', alignItems: 'center', justifyContent: 'center',
                                        fontFamily: T, fontSize: 10, fontWeight: 700, color: C
                                    }}>
                                    LIVE
                                </motion.div>
                            </div>
                            {/* Pulsing nodes */}
                            {[{ x: '20%', y: '30%' }, { x: '75%', y: '20%' }, { x: '85%', y: '65%' }, { x: '15%', y: '70%' }, { x: '50%', y: '85%' }].map((pos, i) => (
                                <motion.div key={i} animate={{ scale: [1, 2, 1], opacity: [0.8, 0.2, 0.8] }}
                                    transition={{ duration: 2, repeat: Infinity, delay: i * 0.4 }}
                                    style={{
                                        position: 'absolute', left: pos.x, top: pos.y, width: 6, height: 6, borderRadius: '50%',
                                        background: i % 2 === 0 ? G : C, boxShadow: `0 0 8px ${i % 2 === 0 ? G : C}`
                                    }} />
                            ))}
                            <ScanLine col={C} />
                        </div>
                    </div>
                </Panel>

                {/* COL 2 ROW 2 — Live data streams + waveform + timeline */}
                <div style={{ gridRow: '2', gridColumn: '2', display: 'flex', flexDirection: 'column', gap: 6, overflow: 'hidden' }}>
                    <Panel title="LIVE DATA STREAMS" col={G} style={{ flex: '0 0 120px' }}>
                        <DataStream />
                    </Panel>
                    <Panel title="REAL-TIME PACKET ANALYSIS" col={C} style={{ flex: '0 0 80px' }}>
                        <div style={{ padding: '0 6px' }}><Waveform col={C} /></div>
                    </Panel>
                    <Panel title="INCIDENT TIMELINE" col={A} style={{ flex: 1 }}>
                        <Timeline />
                    </Panel>
                </div>

                {/* COL 3 ROW 1 — Threat feed + match detail */}
                <div style={{ gridRow: '1', gridColumn: '3', display: 'flex', flexDirection: 'column', gap: 6, overflow: 'hidden' }}>
                    <Panel title="THREAT INTELLIGENCE FEED" col={C} style={{ flex: 1 }}>
                        <ThreatFeed />
                    </Panel>
                    <Panel title="GEOLOCATION ATTACK MAP" col={A} style={{ flex: '0 0 110px' }}>
                        <GeoMap />
                    </Panel>
                </div>

                {/* COL 3 ROW 2 — Threat level + diagnostics */}
                <div style={{ gridRow: '2', gridColumn: '3', display: 'flex', flexDirection: 'column', gap: 6, overflow: 'hidden' }}>
                    <Panel title="THREAT LEVEL INDICATOR" col={confCol} style={{ flex: '0 0 130px' }}>
                        <Gauge pct={bestConf || threatPct} />
                    </Panel>
                    <Panel title="SYSTEM DIAGNOSTICS" col={G} style={{ flex: 1 }}>
                        <div style={{ padding: '6px 8px' }}>
                            <DiagRow label="SERVER HEALTH" value="160%" pct={Math.min(160, 100)} col={G} />
                            <DiagRow label="MEMORY USAGE" value="100/1RD" pct={65} col={C} />
                            <DiagRow label="GPU USAGE" value="84%" pct={84} col={A} />
                            <DiagRow label="PIPELINE READY" value={sketch ? "YES" : "NO"} pct={sketch ? 100 : 0} col={sketch ? G : R} />
                            {best && <DiagRow label="MATCH CONF" value={`${bestConf.toFixed(1)}%`} pct={bestConf} col={confCol} />}
                        </div>
                    </Panel>
                </div>

                {/* Processing overlay */}
                <AnimatePresence>
                    {processing && (
                        <div style={{ position: 'absolute', inset: 0, zIndex: 50 }}>
                            <ProcOverlay stage={stage} elapsed={elapsed} />
                        </div>
                    )}
                </AnimatePresence>
            </div>

            {/* Report modal */}
            <AnimatePresence>
                {report && results && (
                    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
                        onClick={() => setReport(false)}
                        style={{
                            position: 'fixed', inset: 0, zIndex: 100, background: 'rgba(6,13,6,0.95)', backdropFilter: 'blur(8px)',
                            display: 'flex', alignItems: 'center', justifyContent: 'center', padding: 20
                        }}>
                        <HUD col={G} style={{
                            background: 'rgba(6,13,6,0.99)', border: `1px solid ${G}30`,
                            borderRadius: 3, width: 760, maxHeight: '82vh', overflow: 'auto', padding: 20
                        }}>
                            <div onClick={e => e.stopPropagation()}>
                                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
                                    <div style={{ fontFamily: T, fontSize: 12, fontWeight: 700, color: G, letterSpacing: '0.12em' }}>
                                        FULL INVESTIGATION REPORT
                                    </div>
                                    <button onClick={() => setReport(false)}
                                        style={{
                                            fontFamily: M, fontSize: 10, padding: '3px 10px', borderRadius: 2, cursor: 'pointer',
                                            background: `${R}08`, border: `1px solid ${R}30`, color: `${R}80`
                                        }}>✕ CLOSE</button>
                                </div>
                                <div style={{ fontFamily: M, fontSize: 8, color: `${G}40`, marginBottom: 12 }}>
                                    CASE REF: {results?.job_id} · CLASSIFICATION: RESTRICTED
                                </div>
                                {ms.map((m, i) => {
                                    const c = Math.min(m.similarity ?? 0, 100)
                                    const col = c >= 60 ? G : c >= 35 ? A : R
                                    return (
                                        <div key={i} style={{
                                            display: 'flex', alignItems: 'center', gap: 10, padding: '8px 10px',
                                            background: i === 0 ? `${G}05` : 'rgba(255,255,255,0.01)',
                                            border: `1px solid ${col}20`, borderRadius: 2, marginBottom: 5
                                        }}>
                                            <div style={{
                                                width: 22, height: 22, borderRadius: '50%', flexShrink: 0,
                                                background: i === 0 ? G : `${G}10`, border: `1px solid ${col}`,
                                                display: 'flex', alignItems: 'center', justifyContent: 'center',
                                                fontFamily: M, fontSize: 9, fontWeight: 800, color: i === 0 ? '#000' : col
                                            }}>{i + 1}</div>
                                            <div style={{ width: 38, height: 44, borderRadius: 2, overflow: 'hidden', flexShrink: 0, border: `1px solid ${col}30` }}>
                                                <img src={`${API}/database/images/${m.filename}`} alt=""
                                                    style={{ width: '100%', height: '100%', objectFit: 'cover' }}
                                                    onError={e => { e.target.style.display = 'none' }} />
                                            </div>
                                            <div style={{ flex: 1 }}>
                                                <div style={{ fontFamily: M, fontSize: 10, color: '#b0ffcc', marginBottom: 3 }}>{m.filename}</div>
                                                <Bar pct={c} col={col} height={3} />
                                            </div>
                                            <div style={{ fontFamily: T, fontSize: 14, fontWeight: 900, color: col, minWidth: 54, textAlign: 'right' }}>
                                                {c.toFixed(1)}%
                                            </div>
                                        </div>
                                    )
                                })}
                                <button onClick={() => setReport(false)}
                                    style={{
                                        marginTop: 12, width: '100%', padding: '8px', fontFamily: T, fontSize: 9, fontWeight: 700,
                                        letterSpacing: '0.1em', cursor: 'pointer', borderRadius: 2,
                                        background: `${G}10`, border: `1px solid ${G}40`, color: G
                                    }}>
                                    ▶ CLOSE REPORT
                                </button>
                            </div>
                        </HUD>
                    </motion.div>
                )}
            </AnimatePresence>
        </div>
    )
}
