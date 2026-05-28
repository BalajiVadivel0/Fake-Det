import { Line } from 'react-chartjs-2'
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
} from 'chart.js'

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Legend)

export default function FrameTimeline({ result }) {
  if (!result || !result.per_frame_timeline) return null
  
  const timeline = result.per_frame_timeline
  const labels = timeline.map(f => `Frame ${f.frame_index}`)
  const dfData = timeline.map(f => f.deepfake)
  const taData = timeline.map(f => f.tampering)
  
  const splices = result.splice_indices || []
  
  const data = {
    labels,
    datasets: [
      {
        label: 'Deepfake Prob',
        data: dfData,
        borderColor: 'rgb(168, 85, 247)', // purple
        backgroundColor: 'rgba(168, 85, 247, 0.5)',
        tension: 0.3,
        pointRadius: 2,
      },
      {
        label: 'Tampering Prob',
        data: taData,
        borderColor: 'rgb(59, 130, 246)', // blue
        backgroundColor: 'rgba(59, 130, 246, 0.5)',
        tension: 0.3,
        pointRadius: 2,
      }
    ]
  }
  
  // Create an annotation plugin to draw splice lines
  const splicePlugin = {
    id: 'spliceLines',
    beforeDraw: (chart) => {
      const { ctx, chartArea, scales } = chart
      splices.forEach(spliceFrameIdx => {
        // Find index of this frame in our labels
        const dataIndex = timeline.findIndex(t => t.frame_index === spliceFrameIdx)
        if (dataIndex !== -1) {
          const x = scales.x.getPixelForValue(dataIndex)
          ctx.save()
          ctx.beginPath()
          ctx.strokeStyle = 'red'
          ctx.lineWidth = 2
          ctx.setLineDash([5, 5])
          ctx.moveTo(x, chartArea.top)
          ctx.lineTo(x, chartArea.bottom)
          ctx.stroke()
          ctx.restore()
        }
      })
    }
  }

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    scales: {
      y: { min: 0, max: 1 }
    },
    plugins: {
      legend: { position: 'top' }
    }
  }
  
  return (
    <div className="p-4 bg-gray-800 rounded-lg shadow-md border border-gray-700 h-64">
      <h2 className="text-sm font-bold mb-2 text-white">Per-Frame Timeline</h2>
      <div className="w-full h-48">
        <Line data={data} options={options} plugins={[splicePlugin]} />
      </div>
    </div>
  )
}
