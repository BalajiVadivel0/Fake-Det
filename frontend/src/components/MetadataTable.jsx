export default function MetadataTable() {
  return (
    <div className="p-4 bg-gray-800 rounded-lg shadow-md border border-gray-700">
      <h2 className="text-xl font-bold mb-4 text-white">Metadata Analysis</h2>
      <table className="w-full text-left text-gray-300 border-collapse">
        <thead>
          <tr className="border-b border-gray-600">
            <th className="p-2">Property</th>
            <th className="p-2">Value</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td className="p-2">Codec</td>
            <td className="p-2">H.264</td>
          </tr>
        </tbody>
      </table>
    </div>
  );
}
