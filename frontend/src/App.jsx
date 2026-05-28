import VideoUploadCard from './components/VideoUploadCard'
import WebcamCard from './components/WebcamCard'
import ResultPanel from './components/ResultPanel'
import FrameTimeline from './components/FrameTimeline'
import HeatmapOverlay from './components/HeatmapOverlay'
import MetadataTable from './components/MetadataTable'
import HistoryList from './components/HistoryList'
import DownloadButton from './components/DownloadButton'

function App() {
  return (
    <div className="min-h-screen bg-gray-900 text-white font-sans p-6">
      <header className="mb-8 border-b border-gray-700 pb-4">
        <h1 className="text-3xl font-extrabold text-transparent bg-clip-text bg-gradient-to-r from-blue-400 to-emerald-400">
          Forensic Fake Video Detection
        </h1>
        <p className="text-gray-400 mt-2">Real-time analysis of deepfakes and video tampering.</p>
      </header>
      
      <main className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-1 space-y-6">
          <VideoUploadCard />
          <WebcamCard />
          <HistoryList />
        </div>
        
        <div className="lg:col-span-2 space-y-6">
          <ResultPanel />
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <FrameTimeline />
            <HeatmapOverlay />
          </div>
          <MetadataTable />
          <DownloadButton />
        </div>
      </main>
    </div>
  )
}

export default App
