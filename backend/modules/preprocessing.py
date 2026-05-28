import os
import cv2
import numpy as np
import subprocess
import glob
from typing import List, Tuple, AsyncGenerator
from fastapi import WebSocket
from facenet_pytorch import MTCNN
import torch

# Initialize MTCNN for face detection
device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
mtcnn = MTCNN(keep_all=False, device=device)

def extract_frames(video_path: str, every_n: int = 5) -> List[np.ndarray]:
    """
    Extracts frames from a video file using FFmpeg at a specified interval.
    """
    os.makedirs("frames", exist_ok=True)
    
    # Clear existing temporary frames
    for f in glob.glob("frames/*.jpg"):
        os.remove(f)
        
    cmd = [
        "ffmpeg", "-y", "-i", video_path,
        "-vf", f"select=not(mod(n\\,{every_n}))",
        "-vsync", "vfr",
        "frames/frame_%04d.jpg"
    ]
    
    # Run FFmpeg
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    
    frame_files = sorted(glob.glob("frames/*.jpg"))
    frames = []
    for f in frame_files:
        frame = cv2.imread(f)
        if frame is not None:
            # Convert BGR to RGB for consistent processing
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            frames.append(frame_rgb)
            
    return frames

def detect_faces(frame: np.ndarray) -> List[Tuple[int, int, int, int]]:
    """
    Detects faces in a frame using MTCNN.
    Returns a list of bounding boxes.
    """
    boxes, probs = mtcnn.detect(frame)
    if boxes is None:
        return []
    
    valid_boxes = []
    for box, prob in zip(boxes, probs):
        if prob is not None and prob > 0.90:  # Confidence threshold
            x1, y1, x2, y2 = [int(b) for b in box]
            # Ensure coordinates are within frame bounds
            x1 = max(0, x1)
            y1 = max(0, y1)
            x2 = min(frame.shape[1], x2)
            y2 = min(frame.shape[0], y2)
            valid_boxes.append((x1, y1, x2, y2))
            
    return valid_boxes

def crop_face(frame: np.ndarray, bbox: tuple) -> np.ndarray:
    """
    Crops and resizes the detected face to 224x224 pixels.
    Returns a float32 NumPy array normalized to [0,1].
    """
    x1, y1, x2, y2 = bbox
    face_crop = frame[y1:y2, x1:x2]
    
    if face_crop.size == 0:
        return np.zeros((224, 224, 3), dtype=np.float32)
        
    face_resized = cv2.resize(face_crop, (224, 224))
    face_normalized = face_resized.astype(np.float32) / 255.0
    return face_normalized

def process_video(video_path: str, every_n: int = 5) -> List[Tuple[int, np.ndarray, np.ndarray]]:
    """
    Processes an entire video, extracting frames and cropping faces.
    Returns list of (frame_index, original_frame, face_crop_or_None)
    """
    frames = extract_frames(video_path, every_n)
    results = []
    
    for i, frame in enumerate(frames):
        frame_idx = i * every_n
        bboxes = detect_faces(frame)
        
        face_crop_res = None
        if len(bboxes) > 0:
            face_crop_res = crop_face(frame, bboxes[0])
            
        results.append((frame_idx, frame, face_crop_res))
        
    return results

async def webcam_stream(websocket: WebSocket) -> AsyncGenerator[Tuple[int, np.ndarray, np.ndarray], None]:
    """
    Accepts incoming binary frame data over WebSocket.
    Yields (frame_index, original_frame, face_crop_or_None).
    """
    frame_index = 0
    while True:
        try:
            # Receive binary frame data from WebSocket
            data = await websocket.receive_bytes()
            
            # Decode JPEG image to NumPy array
            np_arr = np.frombuffer(data, np.uint8)
            frame_bgr = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
            
            if frame_bgr is None:
                continue
                
            frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
            
            bboxes = detect_faces(frame_rgb)
            face_crop_res = None
            if len(bboxes) > 0:
                face_crop_res = crop_face(frame_rgb, bboxes[0])
                
            yield (frame_index, frame_rgb, face_crop_res)
            frame_index += 1
            
        except Exception as e:
            print(f"WebSocket connection closed or error: {e}")
            break
