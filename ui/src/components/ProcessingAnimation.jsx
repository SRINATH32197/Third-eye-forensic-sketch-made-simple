import { motion } from 'framer-motion'

const ProcessingAnimation = () => {
    const stages = [
        { label: 'Preprocessing sketch', icon: '📸', progress: 0 },
        { label: 'Generating faces', icon: '🎨', progress: 0 },
        { label: 'Extracting features', icon: '🧬', progress: 0 },
        { label: 'Matching suspects', icon: '🔍', progress: 0 },
    ]

    return (
        <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.9 }}
            className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-xl"
        >
            <div className="w-full max-w-2xl p-8">
                <motion.div
                    className="premium-card text-center"
                    initial={{ y: 20 }}
                    animate={{ y: 0 }}
                >
                    <div className="mb-8">
                        <motion.div
                            animate={{
                                scale: [1, 1.2, 1],
                                rotate: [0, 180, 360],
                            }}
                            transition={{
                                duration: 2,
                                repeat: Infinity,
                                ease: "easeInOut"
                            }}
                            className="w-24 h-24 mx-auto mb-6 rounded-full bg-gradient-to-r from-blue-600 via-purple-600 to-pink-600 flex items-center justify-center"
                        >
                            <span className="text-4xl">⚡</span>
                        </motion.div>

                        <h2 className="text-3xl font-bold text-white mb-2 neon-text">Processing Pipeline</h2>
                        <p className="text-gray-400">Please wait while we analyze the sketch and match suspects...</p>
                    </div>

                    {/* Pipeline Stages */}
                    <div className="space-y-4 mb-8">
                        {stages.map((stage, index) => (
                            <motion.div
                                key={stage.label}
                                initial={{ x: -20, opacity: 0 }}
                                animate={{ x: 0, opacity: 1 }}
                                transition={{ delay: index * 0.1 }}
                                className="flex items-center gap-4 p-4 rounded-lg bg-white/5 hover:bg-white/10 transition-all"
                            >
                                <motion.div
                                    animate={{
                                        scale: [1, 1.2, 1],
                                    }}
                                    transition={{
                                        duration: 1.5,
                                        repeat: Infinity,
                                        delay: index * 0.2
                                    }}
                                    className="text-3xl"
                                >
                                    {stage.icon}
                                </motion.div>
                                <div className="flex-1 text-left">
                                    <div className="font-semibold text-white mb-2">{stage.label}</div>
                                    <div className="h-2 bg-white/10 rounded-full overflow-hidden">
                                        <motion.div
                                            className="h-full bg-gradient-to-r from-blue-600 to-purple-600"
                                            animate={{
                                                x: ['-100%', '100%']
                                            }}
                                            transition={{
                                                duration: 1.5,
                                                repeat: Infinity,
                                                ease: "linear",
                                                delay: index * 0.3
                                            }}
                                            style={{ width: '50%' }}
                                        />
                                    </div>
                                </div>
                            </motion.div>
                        ))}
                    </div>

                    <div className="text-sm text-gray-400">
                        ⏱️ Estimated time: 2-5 minutes (GPU) • 40-60 minutes (CPU)
                    </div>
                </motion.div>
            </div>
        </motion.div>
    )
}

export default ProcessingAnimation
