import { motion } from 'framer-motion'
import {
    HomeIcon,
    FolderIcon,
    PencilIcon,
    BellIcon,
    ArrowPathIcon,
    ShieldCheckIcon,
    InformationCircleIcon,
} from '@heroicons/react/24/outline'

// ──────────────────────────────────────────────────────
//  Facial feature thumbnail placeholders
// ──────────────────────────────────────────────────────
const EyesSVG = () => (
    <svg viewBox="0 0 80 24" fill="none" xmlns="http://www.w3.org/2000/svg" style={{ width: '100%', height: 24 }}>
        <ellipse cx="22" cy="12" rx="16" ry="7" stroke="#8b949e" strokeWidth="1.5" fill="none" />
        <circle cx="22" cy="12" r="4" fill="#8b949e" opacity="0.6" />
        <ellipse cx="58" cy="12" rx="16" ry="7" stroke="#8b949e" strokeWidth="1.5" fill="none" />
        <circle cx="58" cy="12" r="4" fill="#8b949e" opacity="0.6" />
    </svg>
)

const NoseSVG = () => (
    <svg viewBox="0 0 80 28" fill="none" xmlns="http://www.w3.org/2000/svg" style={{ width: '100%', height: 28 }}>
        <path d="M40 4 C36 12 28 20 24 24 C26 26 30 26 32 24 C34 22 40 18 40 18 C40 18 46 22 48 24 C50 26 54 26 56 24 C52 20 44 12 40 4Z" stroke="#8b949e" strokeWidth="1.5" fill="none" />
    </svg>
)

const MouthSVG = () => (
    <svg viewBox="0 0 80 24" fill="none" xmlns="http://www.w3.org/2000/svg" style={{ width: '100%', height: 24 }}>
        <path d="M20 10 C30 6 50 6 60 10 C55 20 45 24 40 24 C35 24 25 20 20 10Z" stroke="#8b949e" strokeWidth="1.5" fill="none" />
        <path d="M20 10 Q40 15 60 10" stroke="#8b949e" strokeWidth="1" />
    </svg>
)

const EyebrowSVG = () => (
    <svg viewBox="0 0 80 20" fill="none" xmlns="http://www.w3.org/2000/svg" style={{ width: '100%', height: 20 }}>
        <path d="M10 14 Q22 6 34 10" stroke="#8b949e" strokeWidth="2.5" strokeLinecap="round" />
        <path d="M46 10 Q58 6 70 14" stroke="#8b949e" strokeWidth="2.5" strokeLinecap="round" />
    </svg>
)

const FeatureSection = ({ label, SvgComp }) => (
    <div style={{ marginBottom: 10 }}>
        <div style={{ fontSize: 10, color: 'var(--text-muted)', marginBottom: 5, fontWeight: 500, letterSpacing: '0.04em' }}>
            ■ {label}
        </div>
        <div className="feature-strip">
            {[0, 1, 2].map(i => (
                <div
                    key={i}
                    style={{
                        flex: '0 0 60px',
                        height: 36,
                        background: 'rgba(255,255,255,0.03)',
                        borderRadius: 5,
                        display: 'flex',
                        alignItems: 'center',
                        padding: '0 4px',
                        cursor: 'pointer',
                        border: i === 0 ? '1px solid rgba(74,158,255,0.35)' : '1px solid transparent',
                    }}
                >
                    <SvgComp />
                </div>
            ))}
        </div>
    </div>
)

// ──────────────────────────────────────────────────────
//  Sidebar Component
// ──────────────────────────────────────────────────────
const Sidebar = ({ currentView, setCurrentView }) => {
    const menuItems = [
        { id: 'dashboard', label: 'Dashboard', icon: HomeIcon, subtitle: 'Sketch → Face → Matches' },
        { id: 'cases', label: 'Cases', icon: FolderIcon, subtitle: 'Evidence sets & timelines' },
    ]

    const stats = [
        { label: 'Cases', value: '2' },
        { label: 'Suspects', value: '6' },
        { label: 'Matches', value: '1' },
    ]

    return (
        <motion.div
            initial={{ x: -220 }}
            animate={{ x: 0 }}
            transition={{ duration: 0.35, ease: 'easeOut' }}
            className="sidebar scroll-area"
        >
            {/* ── User Profile ── */}
            <div style={{
                padding: '14px 14px 12px',
                borderBottom: '1px solid var(--border)',
            }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 12 }}>
                    {/* Avatar */}
                    <div style={{ position: 'relative', flexShrink: 0 }}>
                        <img
                            src="https://ui-avatars.com/api/?name=Sarah+Patel&background=4a9eff&color=fff&size=96"
                            alt="Detective Patel"
                            style={{ width: 38, height: 38, borderRadius: '50%', border: '2px solid rgba(74,158,255,0.4)' }}
                        />
                        <div className="pulse-dot" style={{ position: 'absolute', bottom: 0, right: 0, border: '2px solid var(--bg-secondary)' }} />
                    </div>
                    <div style={{ flex: 1, minWidth: 0 }}>
                        <div style={{ fontSize: 12, fontWeight: 700, color: 'var(--text-primary)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                            Detective Sarah Patel
                        </div>
                        <div style={{ fontSize: 10, color: 'var(--text-muted)' }}>spatel@example.com</div>
                    </div>
                    <div style={{ display: 'flex', gap: 4 }}>
                        <button className="btn-ghost" style={{ padding: '5px', borderRadius: 6 }}>
                            <BellIcon style={{ width: 14, height: 14 }} />
                        </button>
                        <button className="btn-ghost" style={{ padding: '5px', borderRadius: 6 }}>
                            <ArrowPathIcon style={{ width: 14, height: 14 }} />
                        </button>
                    </div>
                </div>

                {/* Stats Row */}
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 6 }}>
                    {stats.map(s => (
                        <div key={s.label} className="stat-chip">
                            <div style={{ fontSize: 15, fontWeight: 800, color: 'var(--text-primary)' }}>{s.value}</div>
                            <div style={{ fontSize: 9, color: 'var(--text-muted)', fontWeight: 500 }}>{s.label}</div>
                        </div>
                    ))}
                </div>
            </div>

            {/* ── Navigation ── */}
            <div style={{ padding: '10px 10px 6px' }}>
                {menuItems.map((item) => {
                    const Icon = item.icon
                    return (
                        <motion.button
                            key={item.id}
                            whileHover={{ x: 2 }}
                            whileTap={{ scale: 0.97 }}
                            onClick={() => setCurrentView(item.id)}
                            className={`nav-item ${currentView === item.id ? 'active' : ''}`}
                            style={{ width: '100%', marginBottom: 2, border: 'none', background: 'none', textAlign: 'left' }}
                        >
                            <Icon style={{ width: 15, height: 15, flexShrink: 0 }} />
                            <div>
                                <div style={{ fontSize: 12, lineHeight: 1.3 }}>{item.label}</div>
                                <div style={{ fontSize: 9, color: 'var(--text-muted)' }}>{item.subtitle}</div>
                            </div>
                        </motion.button>
                    )
                })}
            </div>

            {/* ── Sketch Input Section ── */}
            <div style={{ padding: '6px 10px 10px', borderTop: '1px solid var(--border)', marginTop: 6 }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                        <PencilIcon style={{ width: 13, height: 13, color: 'var(--accent-blue)' }} />
                        <span style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-primary)' }}>Sketch Input</span>
                    </div>
                    <ArrowPathIcon style={{ width: 12, height: 12, color: 'var(--text-muted)', cursor: 'pointer' }} />
                </div>

                <FeatureSection label="Sketch Tools" SvgComp={EyesSVG} />
                <FeatureSection label="Facial Features" SvgComp={NoseSVG} />
                <FeatureSection label="Eyebrows" SvgComp={EyebrowSVG} />
                <FeatureSection label="Mouths" SvgComp={MouthSVG} />
            </div>

            {/* ── Evidence Hygiene Notice ── */}
            <div style={{ marginTop: 'auto', padding: '10px 10px 14px', borderTop: '1px solid var(--border)' }}>
                <motion.div
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ delay: 0.5 }}
                    style={{
                        background: 'rgba(255,193,7,0.06)',
                        border: '1px solid rgba(255,193,7,0.15)',
                        borderRadius: 8,
                        padding: '10px 12px',
                    }}
                >
                    <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 5 }}>
                        <InformationCircleIcon style={{ width: 13, height: 13, color: '#fbbf24', flexShrink: 0 }} />
                        <span style={{ fontSize: 11, fontWeight: 600, color: '#fbbf24' }}>Evidence Hygiene</span>
                    </div>
                    <p style={{ fontSize: 10, color: 'var(--text-muted)', lineHeight: 1.6, margin: 0 }}>
                        Treat generated outputs as investigative leads. Always corroborate with independent sources and chain-of-custody procedures.
                    </p>
                </motion.div>
            </div>
        </motion.div>
    )
}

export default Sidebar
