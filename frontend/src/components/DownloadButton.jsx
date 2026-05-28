export default function DownloadButton({ result }) {
  if (!result) return null
  
  const handleDownload = () => {
    window.open(`http://localhost:8000/api/report/${result.id}/pdf`, '_blank')
  }
  
  return (
    <button 
      onClick={handleDownload}
      className="w-full mt-4 py-3 bg-blue-600 hover:bg-blue-500 active:bg-blue-700 text-white font-bold rounded-lg shadow transition-colors flex items-center justify-center gap-2"
    >
      <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"></path>
      </svg>
      Download Comprehensive PDF Report
    </button>
  )
}
