export default function HistoryList() {
  return (
    <div className="p-4 bg-gray-800 rounded-lg shadow-md border border-gray-700">
      <h2 className="text-xl font-bold mb-4 text-white">Analysis History</h2>
      <ul className="text-gray-300 space-y-2 text-left">
        <li className="p-2 bg-gray-700 rounded hover:bg-gray-600 cursor-pointer">
          video_01.mp4 - <span className="text-green-400">REAL</span>
        </li>
        <li className="p-2 bg-gray-700 rounded hover:bg-gray-600 cursor-pointer">
          deepfake_sample.mp4 - <span className="text-red-400">FAKE</span>
        </li>
      </ul>
    </div>
  );
}
