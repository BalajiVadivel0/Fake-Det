import { useState } from 'react'
import axios from 'axios'

export default function VideoUploadCard({ onAnalysisComplete }) {
  const [isUploading, setIsUploading] = useState(false)
  
  const handleFileChange = async (e) => {
    const file = e.target.files[0]
    if (!file) return
    
    setIsUploading(true)
    const formData = new FormData()
    formData.append('file', file)
    
    try {
      const res = await axios.post('http://localhost:8000/api/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      })
      onAnalysisComplete(res.data.analysis_id)
    } catch (err) {
      console.error(err)
      alert("Error uploading and processing video.")
    } finally {
      setIsUploading(false)
    }
  }
  
  return (
    <div className="p-4 bg-gray-800 rounded-lg shadow-md border border-gray-700">
      <h2 className="text-xl font-bold mb-4 text-white">Upload Video</h2>
      
      <label className={`block border-2 border-dashed border-gray-600 p-8 text-center rounded cursor-pointer hover:bg-gray-700 transition-colors ${isUploading ? 'opacity-50 cursor-not-allowed' : ''}`}>
        <input 
          type="file" 
          accept="video/mp4,video/avi,video/quicktime,video/x-matroska" 
          className="hidden" 
          onChange={handleFileChange}
          disabled={isUploading}
        />
        {isUploading ? (
          <span className="text-blue-400 font-bold animate-pulse">Processing Video... This may take a minute.</span>
        ) : (
          <span className="text-gray-400">Click to browse or drag video here</span>
        )}
      </label>
    </div>
  )
}
