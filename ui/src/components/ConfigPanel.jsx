import { motion } from 'framer-motion'
import { Cog6ToothIcon } from '@heroicons/react/24/outline'

const ConfigPanel = ({ config, setConfig }) => {
    return (
        <div className="premium-card h-full">
            <div className="flex items-center gap-3 mb-4 pb-4 border-b border-white/10">
                <div className="p-3 rounded-xl bg-gradient-to-br from-purple-500/20 to-pink-500/20">
                    <Cog6ToothIcon className="w-6 h-6 text-purple-400 animate-spin" style={{ animationDuration: '3s' }} />
                </div>
                <div>
                    <h3 className="font-bold text-white">⚙️ Configuration</h3>
                    <p className="text-sm text-gray-400">Pipeline settings</p>
                </div>
            </div>

            <div className="space-y-4">
                {/* Gender */}
                <div>
                    <label className="block text-sm font-medium text-gray-300 mb-2">Gender</label>
                    <div className="grid grid-cols-2 gap-2">
                        {['male', 'female'].map(gender => (
                            <motion.button
                                key={gender}
                                whileHover={{ scale: 1.05 }}
                                whileTap={{ scale: 0.95 }}
                                onClick={() => setConfig({ ...config, gender })}
                                className={`px-4 py-3 rounded-lg font-semibold transition-all relative overflow-hidden ${config.gender === gender
                                        ? 'bg-gradient-to-r from-blue-600 to-purple-600 text-white shadow-lg'
                                        : 'bg-white/5 text-gray-400 hover:bg-white/10'
                                    }`}
                            >
                                {config.gender === gender && (
                                    <motion.div
                                        layoutId="genderActive"
                                        className="absolute inset-0 bg-gradient-to-r from-blue-600 to-purple-600"
                                    />
                                )}
                                <span className="relative z-10 capitalize">{gender}</span>
                            </motion.button>
                        ))}
                    </div>
                </div>

                {/* Variations */}
                <div>
                    <label className="block text-sm font-medium text-gray-300 mb-2">
                        Face Variations: {config.numVariations}
                    </label>
                    <input
                        type="range"
                        min="1"
                        max="8"
                        value={config.numVariations}
                        onChange={(e) => setConfig({ ...config, numVariations: parseInt(e.target.value) })}
                        className="w-full h-2 bg-white/10 rounded-lg appearance-none cursor-pointer slider"
                        style={{
                            background: `linear-gradient(to right, #6366f1 0%, #6366f1 ${(config.numVariations / 8) * 100}%, rgba(255,255,255,0.1) ${(config.numVariations / 8) * 100}%, rgba(255,255,255,0.1) 100%)`
                        }}
                    />
                    <div className="flex justify-between text-xs text-gray-500 mt-1">
                        <span>1</span>
                        <span>8</span>
                    </div>
                </div>

                {/* Top K */}
                <div>
                    <label className="block text-sm font-medium text-gray-300 mb-2">
                        Top Matches: {config.topK}
                    </label>
                    <input
                        type="range"
                        min="1"
                        max="10"
                        value={config.topK}
                        onChange={(e) => setConfig({ ...config, topK: parseInt(e.target.value) })}
                        className="w-full h-2 bg-white/10 rounded-lg appearance-none cursor-pointer"
                        style={{
                            background: `linear-gradient(to right, #8b5cf6 0%, #8b5cf6 ${(config.topK / 10) * 100}%, rgba(255,255,255,0.1) ${(config.topK / 10) * 100}%, rgba(255,255,255,0.1) 100%)`
                        }}
                    />
                    <div className="flex justify-between text-xs text-gray-500 mt-1">
                        <span>1</span>
                        <span>10</span>
                    </div>
                </div>

                {/* Info Box */}
                <motion.div
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    className="mt-4 p-3 rounded-lg bg-blue-500/10 border border-blue-500/20"
                >
                    <p className="text-xs text-blue-300 leading-relaxed">
                        💡 More variations = better chance of match, but slower processing (~1 min per face on GPU)
                    </p>
                </motion.div>
            </div>
        </div>
    )
}

export default ConfigPanel
