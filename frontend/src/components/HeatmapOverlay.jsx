import { useState, useEffect } from 'react'

export default function HeatmapOverlay({ result }) {
  const [currentIndex, setCurrentIndex] = useState(0)
  const [imageError, setImageError] = useState(false)
  
  // Reset index when result changes
  useEffect(() => {
    setCurrentIndex(0)
    setImageError(false)
  }, [result])
  
  if (!result || !result.per_frame_timeline || result.per_frame_timeline.length === 0) return null
  
  const timeline = result.per_frame_timeline
  const currentFrameInfo = timeline[currentIndex]
  
  // The backend API routes mapping: i = frame_idx // 5 (which is the index in extracted list).
  // Fortunately, currentIndex maps directly to `i` in backend if we saved them sequentially.
  const imageUrl = `http://localhost:8000/api/heatmap/${result.id}/${currentFrameInfo.frame_index}`
  
  return (
    <div className="p-4 bg-gray-800 rounded-lg shadow-md border border-gray-700 h-64 flex flex-col">
      <div className="flex justify-between items-center mb-2">
        <h2 className="text-sm font-bold text-white">Grad-CAM Heatmap</h2>
        <span className="text-xs text-gray-400">Frame: {currentFrameInfo.frame_index}</span>
      </div>
      
      <div className="flex-1 bg-black rounded flex items-center justify-center overflow-hidden relative">
        {!imageError ? (
          <img 
            src={imageUrl} 
            alt="Grad-CAM" 
            className="h-full object-contain"
            onError={() => setImageError(true)}
          />
        ) : (
          <span className="text-gray-600 text-sm">No Face Detected / No Map</span>
        )}
      </div>
      
      <div className="flex justify-between mt-2">
        <button 
          disabled={currentIndex === 0}
          onClick={() => { setCurrentIndex(c => c - 1); setImageError(false) }}
          className="px-2 py-1 bg-gray-700 rounded text-xs hover:bg-gray-600 disabled:opacity-50"
        >
          Prev
        </button>
        <button 
          disabled={currentIndex === timeline.length - 1}
          onClick={() => { setCurrentIndex(c => c + 1); setImageError(false) }}
          className="px-2 py-1 bg-gray-700 rounded text-xs hover:bg-gray-600 disabled:opacity-50"
        >
          Next
        </button>
      </div>
    </div>
  )
}
