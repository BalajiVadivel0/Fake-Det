export default function ResultPanel({ result }) {
  if (!result) {
    return (
      <div className="p-4 bg-gray-800 rounded-lg shadow-md border border-gray-700 flex items-center justify-center h-48">
        <span className="text-gray-500">Select an analysis or upload a video to see results.</span>
      </div>
    )
  }
  
  const v = result.verdict
  let vColor = "text-green-500"
  let bgGradient = "from-green-900 to-transparent"
  
  if (v === "Fake") {
    vColor = "text-red-500"
    bgGradient = "from-red-900 to-transparent"
  } else if (v === "Suspicious") {
    vColor = "text-amber-500"
    bgGradient = "from-amber-900 to-transparent"
  }
  
  return (
    <div className={`p-6 bg-gradient-to-br ${bgGradient} bg-gray-800 rounded-lg shadow-md border border-gray-700 relative overflow-hidden`}>
      <h2 className="text-xl font-bold mb-2 text-white relative z-10">Final Analysis Result</h2>
      
      <div className={`text-4xl font-extrabold ${vColor} mb-6 relative z-10 drop-shadow-md`}>
        {v.toUpperCase()} <span className="text-2xl text-white/70 font-medium">({(result.final_score * 100).toFixed(1)}% Fake)</span>
      </div>
      
      <div className="space-y-4 relative z-10">
        <div>
          <div className="flex justify-between text-sm mb-1 text-gray-300">
            <span>Deepfake Score</span>
            <span>{(result.deepfake_score * 100).toFixed(1)}%</span>
          </div>
          <div className="w-full bg-gray-700 rounded-full h-2">
            <div className="bg-purple-500 h-2 rounded-full" style={{ width: `${result.deepfake_score * 100}%` }}></div>
          </div>
        </div>
        
        <div>
          <div className="flex justify-between text-sm mb-1 text-gray-300">
            <span>Tampering Score</span>
            <span>{(result.tampering_score * 100).toFixed(1)}%</span>
          </div>
          <div className="w-full bg-gray-700 rounded-full h-2">
            <div className="bg-blue-500 h-2 rounded-full" style={{ width: `${result.tampering_score * 100}%` }}></div>
          </div>
        </div>
        
        <div>
          <div className="flex justify-between text-sm mb-1 text-gray-300">
            <span>Metadata Score</span>
            <span>{(result.metadata_score * 100).toFixed(1)}%</span>
          </div>
          <div className="w-full bg-gray-700 rounded-full h-2">
            <div className="bg-pink-500 h-2 rounded-full" style={{ width: `${result.metadata_score * 100}%` }}></div>
          </div>
        </div>
      </div>
    </div>
  )
}
