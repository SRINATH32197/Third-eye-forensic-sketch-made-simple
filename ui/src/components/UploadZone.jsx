import { useCallback } from 'react'
import { motion } from 'framer-motion'
import { CloudArrowUpIcon } from '@heroicons/react/24/outline'

const UploadZone = ({ title, subtitle, icon: Icon, onUpload, preview, previews, multiple }) => {
    const handleDrop = useCallback((e) => {
        e.preventDefault()
        const files = Array.from(e.dataTransfer.files).filter(f => f.type.startsWith('image/'))
        if (files.length > 0) {
            onUpload(multiple ? files : files[0])
        }
    }, [onUpload, multiple])

    const handleChange = useCallback((e) => {
        const files = Array.from(e.target.files)
        if (files.length > 0) {
            onUpload(multiple ? files : files[0])
        }
    }, [onUpload, multiple])

    return (
        <div className="premium-card h-full">
            <div className="flex items-center gap-3 mb-4 pb-4 border-b border-white/10">
                <div className="p-3 rounded-xl bg-gradient-to-br from-blue-500/20 to-purple-500/20">
                    <Icon className="w-6 h-6 text-blue-400" />
                </div>
                <div>
                    <h3 className="font-bold text-white">{title}</h3>
                    <p className="text-sm text-gray-400">{subtitle}</p>
                </div>
            </div>

            <motion.label
                whileHover={{ scale: 1.02 }}
                onDragOver={(e) => e.preventDefault()}
                onDrop={handleDrop}
                className="block cursor-pointer"
            >
                <div className="relative border-2 border-dashed border-blue-500/30 rounded-xl p-8 text-center hover:border-blue-500/60 hover:bg-white/5 transition-all scanner">
                    <input
                        type="file"
                        accept="image/*"
                        multiple={multiple}
                        onChange={handleChange}
                        className="hidden"
                    />

                    {preview && !multiple ? (
                        <motion.div
                            initial={{ scale: 0 }}
                            animate={{ scale: 1 }}
                            className="relative"
                        >
                            <img src={preview} alt="Preview" className="w-full h-48 object-cover rounded-lg" />
                            <div className="absolute top-2 right-2 px-2 py-1 bg-green-500 text-white text-xs font-bold rounded-full">
                                ✓ Uploaded
                            </div>
                        </motion.div>
                    ) : previews && previews.length > 0 ? (
                        <div className="grid grid-cols-3 gap-2">
                            {previews.slice(0, 6).map((prev, idx) => (
                                <motion.img
                                    key={idx}
                                    initial={{ scale: 0, rotate: -10 }}
                                    animate={{ scale: 1, rotate: 0 }}
                                    transition={{ delay: idx * 0.05 }}
                                    src={prev}
                                    alt={`Preview ${idx}`}
                                    className="w-full h-16 object-cover rounded-lg"
                                />
                            ))}
                            {previews.length > 6 && (
                                <div className="w-full h-16 bg-white/5 rounded-lg flex items-center justify-center text-gray-400 text-sm font-bold">
                                    +{previews.length - 6}
                                </div>
                            )}
                        </div>
                    ) : (
                        <div>
                            <CloudArrowUpIcon className="w-16 h-16 mx-auto text-blue-400/50 mb-4 animate-float" />
                            <p className="text-white font-semibold mb-1">Click to upload or drag & drop</p>
                            <p className="text-gray-400 text-sm">JPG, PNG, BMP</p>
                        </div>
                    )}
                </div>
            </motion.label>
        </div>
    )
}

export default UploadZone
