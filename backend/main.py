import os
import io
import uuid
import shutil
import sqlite3
import json
import asyncio
from fastapi import FastAPI, UploadFile, File, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse, Response, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import cv2
import numpy as np

from modules.preprocessing import process_video, detect_faces, crop_face
from modules.deepfake import batch_predict, predict, generate_gradcam, model_instance
from modules.tampering import compute_ela, compute_optical_flow, detect_splice_points, score_frame_tampering
from modules.metadata import extract_metadata, generate_metadata_score
from modules.aggregation import aggregate_scores, get_verdict, save_result, generate_report, DB_PATH

app = FastAPI(title="Forensic Fake Video Detection API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173", "http://127.0.0.1:5173", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs("uploads", exist_ok=True)
os.makedirs("heatmaps", exist_ok=True)

@app.post("/api/upload")
async def upload_video(file: UploadFile = File(...)):
    analysis_id = str(uuid.uuid4())
    file_path = f"uploads/{analysis_id}_{file.filename}"
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    # MOD-01: Preprocessing
    # Returns List[(frame_idx, frame, face_crop)]
    video_data = process_video(file_path, every_n=5)
    
    if not video_data:
        return JSONResponse(status_code=400, content={"detail": "Failed to extract frames from video."})
        
    # MOD-02: Deepfake Detection
    crops = [v[2] for v in video_data]
    df_scores_full = batch_predict(crops, batch_size=16)
    
    # Generate Grad-CAM for each face and save to disk
    os.makedirs(f"heatmaps/{analysis_id}", exist_ok=True)
    for i, (_, frame, crop) in enumerate(video_data):
        if crop is not None and np.any(crop):
            hm = generate_gradcam(crop, model_instance)
            cv2.imwrite(f"heatmaps/{analysis_id}/{i}.jpg", cv2.cvtColor(hm, cv2.COLOR_RGB2BGR))
            
    # MOD-03: Tampering
    ta_scores_full = []
    flow_sequence = []
    ela_scores = []
    
    for _, frame, _ in video_data:
        _, score = compute_ela(frame)
        ela_scores.append(score)
        
    for i in range(len(video_data)-1):
        _, mag = compute_optical_flow(video_data[i][1], video_data[i+1][1])
        flow_sequence.append(mag)
        
    splice_indices = detect_splice_points(flow_sequence)
    for i in range(len(video_data)):
        is_splice = i in splice_indices
        ta_score = score_frame_tampering(ela_scores[i], 1.0 if is_splice else 0.0)
        ta_scores_full.append(ta_score)
        
    # MOD-04: Metadata
    metadata = extract_metadata(file_path)
    metadata_score, flags = generate_metadata_score(metadata)
    
    # MOD-05: Aggregation
    final_score = aggregate_scores(df_scores_full, ta_scores_full, metadata_score)
    verdict = get_verdict(final_score)
    
    frame_scores = []
    for i, (f_idx, _, _) in enumerate(video_data):
        frame_scores.append({
            'frame_index': f_idx,
            'deepfake': float(df_scores_full[i]),
            'tampering': float(ta_scores_full[i])
        })
        
    scores_dict = {
        'mean_deepfake': float(np.mean(df_scores_full) if df_scores_full else 0.0),
        'mean_tampering': float(np.mean(ta_scores_full) if ta_scores_full else 0.0),
        'metadata_score': float(metadata_score),
        'final_score': float(final_score),
        'frame_data': frame_scores
    }
    
    real_splice_indices = [video_data[si][0] for si in splice_indices if si < len(video_data)]
    
    save_result(analysis_id, file.filename, scores_dict, verdict, flags, real_splice_indices)
    
    return {"analysis_id": analysis_id}

@app.get("/api/result/{analysis_id}")
async def get_result(analysis_id: str):
    try:
        report = generate_report(analysis_id, format='json')
        return Response(content=report, media_type="application/json")
    except ValueError as e:
        return JSONResponse(status_code=404, content={"detail": str(e)})

@app.get("/api/report/{analysis_id}/pdf")
async def get_pdf_report(analysis_id: str):
    try:
        pdf_bytes = generate_report(analysis_id, format='pdf')
        return StreamingResponse(
            io.BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=report_{analysis_id}.pdf"}
        )
    except ValueError as e:
        return JSONResponse(status_code=404, content={"detail": str(e)})

@app.get("/api/history")
async def get_history():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT id, video_name, timestamp, verdict, final_score FROM analyses ORDER BY timestamp DESC")
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows

@app.get("/api/heatmap/{analysis_id}/{frame_idx}")
async def get_heatmap(analysis_id: str, frame_idx: int):
    # Mapping real frame_idx back to sequential index used during save
    i = frame_idx // 5
    path = f"heatmaps/{analysis_id}/{i}.jpg"
    if os.path.exists(path):
        with open(path, "rb") as f:
            return Response(content=f.read(), media_type="image/jpeg")
    return Response(status_code=404)

@app.websocket("/ws/stream")
async def websocket_stream(websocket: WebSocket):
    await websocket.accept()
    prev_gray = None
    flow_sequence = []
    frame_counter = 0
    
    try:
        while True:
            data = await websocket.receive_bytes()
            np_arr = np.frombuffer(data, np.uint8)
            frame_bgr = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
            
            if frame_bgr is None:
                continue
                
            frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
            gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
            
            df_score = 0.0
            
            if frame_counter % 5 == 0:
                bboxes = detect_faces(frame_rgb)
                if len(bboxes) > 0:
                    crop = crop_face(frame_rgb, bboxes[0])
                    df_score = predict(crop)
            
            mag = 0.0
            if prev_gray is not None:
                _, mag = compute_optical_flow(prev_gray, gray)
                flow_sequence.append(mag)
            prev_gray = gray.copy()
            
            is_splice = False
            if len(flow_sequence) >= 10:
                window = flow_sequence[-10:]
                mean = np.mean(window)
                std = np.std(window)
                if mag > (mean + 3 * std):
                    is_splice = True
            
            _, ela_score = compute_ela(frame_rgb)
            ta_score = score_frame_tampering(ela_score, 1.0 if is_splice else 0.0)
            
            mf_score = 0.0
            final_score = aggregate_scores([df_score], [ta_score], mf_score)
            
            await websocket.send_json({
                "frame_index": frame_counter,
                "deepfake_score": float(df_score),
                "tampering_score": float(ta_score),
                "final_score": float(final_score),
                "is_splice": is_splice
            })
            
            frame_counter += 1
            
    except WebSocketDisconnect:
        pass
    except Exception as e:
        print(f"WebSocket error: {e}")
