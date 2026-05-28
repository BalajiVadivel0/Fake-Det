export default function MetadataTable({ result }) {
  if (!result) return null
  
  const flags = result.flags || []
  
  return (
    <div className="p-4 bg-gray-800 rounded-lg shadow-md border border-gray-700">
      <div className="flex justify-between items-center mb-4">
        <h2 className="text-xl font-bold text-white">Metadata Analysis</h2>
        {flags.length > 0 ? (
          <span className="px-2 py-1 bg-amber-900 text-amber-400 text-xs font-bold rounded border border-amber-700">
            {flags.length} Anomalies
          </span>
        ) : (
          <span className="px-2 py-1 bg-green-900 text-green-400 text-xs font-bold rounded border border-green-700">
            Clean
          </span>
        )}
      </div>
      
      {flags.length > 0 && (
        <div className="mb-4 space-y-2">
          {flags.map((flag, idx) => (
            <div key={idx} className="p-2 bg-amber-950/50 border border-amber-800 rounded text-amber-300 text-sm">
              ⚠️ {flag}
            </div>
          ))}
        </div>
      )}
      
      <div className="text-gray-400 text-sm italic">
        (Basic extraction logic implemented. A full viewer would parse the raw EXIF dictionary here.)
      </div>
    </div>
  )
}
