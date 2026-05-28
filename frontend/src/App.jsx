import { useState, useEffect } from 'react'
import axios from 'axios'

import VideoUploadCard from './components/VideoUploadCard'
import WebcamCard from './components/WebcamCard'
import ResultPanel from './components/ResultPanel'
import FrameTimeline from './components/FrameTimeline'
import HeatmapOverlay from './components/HeatmapOverlay'
import MetadataTable from './components/MetadataTable'
import HistoryList from './components/HistoryList'
import DownloadButton from './components/DownloadButton'

function App() {
  const [currentAnalysisId, setCurrentAnalysisId] = useState(null)
  const [currentResult, setCurrentResult] = useState(null)
  const [isLoadingResult, setIsLoadingResult] = useState(false)
  
  useEffect(() => {
    if (!currentAnalysisId) return
    
    const fetchResult = async () => {
      setIsLoadingResult(true)
      try {
        const res = await axios.get(`http://localhost:8000/api/result/${currentAnalysisId}`)
        setCurrentResult(res.data)
      } catch (err) {
        console.error("Failed to fetch result", err)
        alert("Failed to load analysis results.")
      } finally {
        setIsLoadingResult(false)
      }
    }
    
    fetchResult()
  }, [currentAnalysisId])
  
  return (
    <div className="min-h-screen bg-gray-900 text-white font-sans p-6 pb-20">
      <header className="max-w-7xl mx-auto mb-8 border-b border-gray-700 pb-4">
        <h1 className="text-3xl font-extrabold text-transparent bg-clip-text bg-gradient-to-r from-blue-400 to-emerald-400 drop-shadow-sm">
          Forensic Fake Video Detection
        </h1>
        <p className="text-gray-400 mt-2">Real-time analysis of deepfakes and video tampering.</p>
      </header>
      
      <main className="max-w-7xl mx-auto grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-1 space-y-6">
          <VideoUploadCard onAnalysisComplete={(id) => setCurrentAnalysisId(id)} />
          <WebcamCard />
          <HistoryList onSelectAnalysis={(id) => setCurrentAnalysisId(id)} />
        </div>
        
        <div className="lg:col-span-2 space-y-6">
          {isLoadingResult ? (
            <div className="p-12 text-center text-blue-400 font-bold animate-pulse">Loading Results...</div>
          ) : currentResult ? (
            <>
              <ResultPanel result={currentResult} />
              
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <FrameTimeline result={currentResult} />
                <HeatmapOverlay result={currentResult} />
              </div>
              
              <MetadataTable result={currentResult} />
              <DownloadButton result={currentResult} />
            </>
          ) : (
            <div className="p-12 text-center border-2 border-dashed border-gray-700 rounded-lg text-gray-500 h-full flex items-center justify-center">
              Upload a video or select an item from history to view the full forensic analysis dashboard.
            </div>
          )}
        </div>
      </main>
    </div>
  )
}

export default App
