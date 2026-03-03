import { motion } from 'framer-motion'
import { CheckBadgeIcon } from '@heroicons/react/24/solid'
import { DocumentMagnifyingGlassIcon } from '@heroicons/react/24/outline'

const API_URL = 'http://localhost:8000'

const ConfBar = ({ value, delay = 0 }) => (
    <div className="conf-bar-track" style={{ flex: 1, height: 5 }}>
        <motion.div
            className="conf-bar-fill"
            initial={{ width: 0 }}
            animate={{ width: `${Math.min(value, 100)}%` }}
            transition={{ delay, duration: 1, ease: 'easeOut' }}
        />
    </div>
)

const Results = ({ results }) => {
    // Support both ensemble_matches (new) and all_matches (legacy)
    const matches = results?.ensemble_matches ?? results?.all_matches?.[0]?.matches ?? []
    const generatedFaces = results?.all_matches?.map(m => ({
        path: m.generated_face,
        filename: m.generated_face?.split(/[\\/]/).pop(),
    })) ?? []

    return (
        <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            style={{ display: 'flex', flexDirection: 'column', gap: 14, paddingTop: 14 }}
        >
            {/* Pipeline Summary */}
            <div style={{
                display: 'flex',
                gap: 10,
                background: 'rgba(0,212,170,0.06)',
                border: '1px solid rgba(0,212,170,0.15)',
                borderRadius: 9,
                padding: '10px 14px',
                alignItems: 'center',
            }}>
                <CheckBadgeIcon style={{ width: 18, height: 18, color: 'var(--accent-cyan)', flexShrink: 0 }} />
                <div style={{ fontSize: 12, fontWeight: 600, color: 'var(--accent-cyan)' }}>Pipeline Complete</div>
                <div style={{ fontSize: 11, color: 'var(--text-muted)', marginLeft: 4 }}>
                    {results.num_variations} variations generated • {results.database_size} suspects scanned • {matches.length} matches found
                </div>
            </div>

            {/* Generated Faces */}
            {generatedFaces.length > 0 && (
                <div>
                    <div style={{ fontSize: 11, fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: 8 }}>
                        Generated Variations
                    </div>
                    <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                        {generatedFaces.map((face, i) => (
                            <motion.div
                                key={i}
                                initial={{ opacity: 0, scale: 0.85 }}
                                animate={{ opacity: 1, scale: 1 }}
                                transition={{ delay: i * 0.07 }}
                                whileHover={{ scale: 1.05, y: -3 }}
                                style={{ cursor: 'pointer' }}
                            >
                                <div style={{
                                    width: 80, height: 80,
                                    borderRadius: 8,
                                    overflow: 'hidden',
                                    border: '1px solid var(--border)',
                                    background: 'var(--bg-card)',
                                    position: 'relative',
                                }}>
                                    <img
                                        src={`${API_URL}/results/${results.job_id}/${face.filename}`}
                                        alt={`Variation ${i + 1}`}
                                        style={{ width: '100%', height: '100%', objectFit: 'cover' }}
                                    />
                                    <div style={{
                                        position: 'absolute', bottom: 0, left: 0, right: 0,
                                        background: 'linear-gradient(to top, rgba(0,0,0,0.7), transparent)',
                                        padding: '4px 5px',
                                        fontSize: 8, fontWeight: 700, color: '#fff',
                                    }}>
                                        #{i + 1}
                                    </div>
                                </div>
                            </motion.div>
                        ))}
                    </div>
                </div>
            )}

            {/* Top Matches */}
            {matches.length > 0 && (
                <div>
                    <div style={{ fontSize: 11, fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: 8 }}>
                        Top Matches
                    </div>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                        {matches.map((m, i) => {
                            const conf = m.similarity ?? 0
                            const confColor = conf > 60 ? 'var(--accent-cyan)' : conf > 40 ? '#fbbf24' : 'var(--accent-red)'

                            return (
                                <motion.div
                                    key={i}
                                    initial={{ opacity: 0, x: -10 }}
                                    animate={{ opacity: 1, x: 0 }}
                                    transition={{ delay: i * 0.06 }}
                                    whileHover={{ scale: 1.01 }}
                                    className={`match-card ${i === 0 ? 'best' : ''}`}
                                    style={{ padding: '10px 14px', display: 'flex', alignItems: 'center', gap: 12 }}
                                >
                                    {/* Rank */}
                                    <div style={{
                                        width: 24, height: 24, borderRadius: '50%', flexShrink: 0,
                                        background: i === 0 ? 'var(--accent-cyan)' : 'rgba(255,255,255,0.06)',
                                        border: i === 0 ? 'none' : '1px solid var(--border)',
                                        display: 'flex', alignItems: 'center', justifyContent: 'center',
                                        fontSize: 10, fontWeight: 800, color: i === 0 ? '#000' : 'var(--text-muted)',
                                    }}>
                                        {i + 1}
                                    </div>

                                    {/* Photo thumbnail */}
                                    <div style={{ width: 44, height: 44, borderRadius: 7, overflow: 'hidden', border: '1px solid var(--border)', flexShrink: 0 }}>
                                        <img
                                            src={`${API_URL}/database/images/${m.filename}`}
                                            alt={m.filename}
                                            style={{ width: '100%', height: '100%', objectFit: 'cover' }}
                                        />
                                    </div>

                                    {/* Info */}
                                    <div style={{ flex: 1, minWidth: 0 }}>
                                        <div style={{ fontSize: 12, fontWeight: 600, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{m.filename}</div>
                                        <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginTop: 4 }}>
                                            <ConfBar value={conf} delay={i * 0.06 + 0.3} />
                                            <span style={{ fontSize: 11, fontWeight: 700, color: confColor, flexShrink: 0 }}>{conf.toFixed(1)}%</span>
                                        </div>
                                    </div>

                                    {/* Votes badge */}
                                    {m.num_votes != null && (
                                        <span className="badge badge-blue" style={{ flexShrink: 0, fontSize: 9 }}>
                                            {m.num_votes} votes
                                        </span>
                                    )}

                                    {/* View Report */}
                                    <motion.button
                                        whileHover={{ scale: 1.05 }}
                                        whileTap={{ scale: 0.95 }}
                                        style={{
                                            flexShrink: 0, padding: '5px 10px', borderRadius: 6,
                                            background: 'rgba(255,255,255,0.04)', border: '1px solid var(--border)',
                                            color: 'var(--text-primary)', fontSize: 10, fontWeight: 600, cursor: 'pointer',
                                            display: 'flex', alignItems: 'center', gap: 4,
                                        }}
                                    >
                                        <DocumentMagnifyingGlassIcon style={{ width: 12, height: 12 }} />
                                        Report
                                    </motion.button>
                                </motion.div>
                            )
                        })}
                    </div>
                </div>
            )}
        </motion.div>
    )
}

export default Results
