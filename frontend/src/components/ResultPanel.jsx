export default function ResultPanel() {
  return (
    <div className="p-4 bg-gray-800 rounded-lg shadow-md border border-gray-700">
      <h2 className="text-xl font-bold mb-4 text-white">Analysis Result</h2>
      <div className="text-3xl font-bold text-green-500 mb-4">REAL (12% Fake)</div>
      <div className="space-y-2 text-left text-gray-300">
        <div>Deepfake Score: 0.12</div>
        <div>Tampering Score: 0.05</div>
        <div>Metadata Score: 0.00</div>
      </div>
    </div>
  );
}
