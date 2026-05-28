import { useState, useEffect } from 'react'
import axios from 'axios'

export default function HistoryList({ onSelectAnalysis }) {
  const [history, setHistory] = useState([])
  
  const fetchHistory = async () => {
    try {
      const res = await axios.get('http://localhost:8000/api/history')
      setHistory(res.data)
    } catch (err) {
      console.error(err)
    }
  }
  
  useEffect(() => {
    fetchHistory()
    // Poll every 10 seconds to keep updated
    const t = setInterval(fetchHistory, 10000)
    return () => clearInterval(t)
  }, [])
  
  return (
    <div className="p-4 bg-gray-800 rounded-lg shadow-md border border-gray-700 h-64 flex flex-col">
      <div className="flex justify-between items-center mb-4">
        <h2 className="text-xl font-bold text-white">Analysis History</h2>
        <button onClick={fetchHistory} className="text-xs text-blue-400 hover:text-blue-300">Refresh</button>
      </div>
      
      <div className="overflow-y-auto flex-1 pr-2 space-y-2 custom-scrollbar">
        {history.length === 0 ? (
          <div className="text-gray-500 text-sm text-center mt-8">No history found.</div>
        ) : (
          history.map(item => {
            const vColor = item.verdict === 'Fake' ? 'text-red-400' : (item.verdict === 'Suspicious' ? 'text-amber-400' : 'text-green-400')
            return (
              <div 
                key={item.id} 
                onClick={() => onSelectAnalysis(item.id)}
                className="p-3 bg-gray-700/50 rounded border border-gray-600 hover:bg-gray-600 cursor-pointer transition-colors"
              >
                <div className="flex justify-between mb-1">
                  <span className="font-semibold text-gray-200 truncate w-3/4 text-sm" title={item.video_name}>{item.video_name}</span>
                  <span className={`font-bold text-xs ${vColor}`}>{item.verdict}</span>
                </div>
                <div className="text-xs text-gray-400 flex justify-between">
                  <span>{new Date(item.timestamp).toLocaleString()}</span>
                  <span>Score: {(item.final_score * 100).toFixed(0)}%</span>
                </div>
              </div>
            )
          })
        )}
      </div>
    </div>
  )
}
