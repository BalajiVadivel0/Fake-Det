import { useState, useRef, useEffect } from 'react'

export default function WebcamCard() {
  const videoRef = useRef(null)
  const canvasRef = useRef(null)
  const wsRef = useRef(null)
  const [isActive, setIsActive] = useState(false)
  const [liveResult, setLiveResult] = useState(null)
  
  useEffect(() => {
    return () => stopWebcam()
  }, [])
  
  const startWebcam = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true })
      if (videoRef.current) {
        videoRef.current.srcObject = stream
      }
      setIsActive(true)
      
      // Connect WS
      wsRef.current = new WebSocket('ws://localhost:8000/ws/stream')
      wsRef.current.onmessage = (event) => {
        const data = JSON.parse(event.data)
        setLiveResult(data)
      }
      
      // Capture loop (10fps = 100ms)
      const captureInterval = setInterval(() => {
        if (!isActive || !wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return
        
        const video = videoRef.current
        const canvas = canvasRef.current
        if (video && canvas) {
          canvas.width = video.videoWidth
          canvas.height = video.videoHeight
          const ctx = canvas.getContext('2d')
          ctx.drawImage(video, 0, 0)
          
          canvas.toBlob((blob) => {
            if (blob) wsRef.current.send(blob)
          }, 'image/jpeg', 0.8)
        }
      }, 100)
      
      wsRef.current.captureInterval = captureInterval
      
    } catch (err) {
      console.error("Error accessing webcam:", err)
      alert("Could not access webcam.")
    }
  }
  
  const stopWebcam = () => {
    setIsActive(false)
    if (wsRef.current) {
      clearInterval(wsRef.current.captureInterval)
      wsRef.current.close()
    }
    if (videoRef.current && videoRef.current.srcObject) {
      videoRef.current.srcObject.getTracks().forEach(track => track.stop())
    }
    setLiveResult(null)
  }
  
  let borderColor = "border-gray-600"
  let verdictText = "Scanning..."
  if (liveResult) {
    if (liveResult.final_score <= 0.3) {
      borderColor = "border-green-500"
      verdictText = "REAL"
    } else if (liveResult.final_score <= 0.65) {
      borderColor = "border-amber-500"
      verdictText = "SUSPICIOUS"
    } else {
      borderColor = "border-red-500"
      verdictText = "FAKE"
    }
    if (liveResult.is_splice) {
      borderColor = "border-purple-500"
      verdictText = "TAMPERING (SPLICE)"
    }
  }
  
  return (
    <div className="p-4 bg-gray-800 rounded-lg shadow-md border border-gray-700">
      <div className="flex justify-between items-center mb-4">
        <h2 className="text-xl font-bold text-white">Live Webcam</h2>
        {isActive ? (
          <button onClick={stopWebcam} className="px-3 py-1 bg-red-600 rounded text-sm font-bold hover:bg-red-500">Stop</button>
        ) : (
          <button onClick={startWebcam} className="px-3 py-1 bg-emerald-600 rounded text-sm font-bold hover:bg-emerald-500">Start</button>
        )}
      </div>
      
      <div className={`relative bg-black w-full h-64 rounded flex items-center justify-center border-4 ${borderColor} transition-colors duration-300 overflow-hidden`}>
        {!isActive && <span className="text-gray-500">Webcam feed will appear here.</span>}
        <video ref={videoRef} autoPlay playsInline muted className={`absolute inset-0 w-full h-full object-cover ${isActive ? 'block' : 'hidden'}`} />
        <canvas ref={canvasRef} className="hidden" />
        
        {isActive && liveResult && (
          <div className="absolute bottom-2 left-2 right-2 bg-black/70 p-2 rounded text-left backdrop-blur-sm">
            <div className={`font-bold ${
              verdictText === 'REAL' ? 'text-green-400' : 
              verdictText === 'FAKE' ? 'text-red-400' : 'text-amber-400'
            }`}>
              {verdictText} - {(liveResult.final_score * 100).toFixed(1)}% Fake
            </div>
            <div className="text-xs text-gray-300">
              DF: {liveResult.deepfake_score.toFixed(2)} | TA: {liveResult.tampering_score.toFixed(2)}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
