export default function VideoUploadCard() {
  return (
    <div className="p-4 bg-gray-800 rounded-lg shadow-md border border-gray-700">
      <h2 className="text-xl font-bold mb-4 text-white">Upload Video</h2>
      <div className="border-2 border-dashed border-gray-600 p-8 text-center rounded text-gray-400">
        Drag and drop a video file here or click to browse.
      </div>
    </div>
  );
}
