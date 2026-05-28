import cv2
import numpy as np
from typing import Tuple, List

def compute_ela(frame: np.ndarray, quality: int = 90) -> Tuple[np.ndarray, float]:
    """
    Computes Error Level Analysis (ELA).
    Returns (ELA map, tampering score).
    """
    if frame is None or frame.size == 0:
        return np.zeros((10,10,3), dtype=np.uint8), 0.0
        
    # Save frame as JPEG at quality=90
    encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), quality]
    success, encoded = cv2.imencode('.jpg', frame, encode_param)
    if not success:
        return np.zeros_like(frame), 0.0
        
    # Reload the saved JPEG
    reloaded = cv2.imdecode(encoded, cv2.IMREAD_COLOR)
    
    # Compute absolute difference
    diff = cv2.absdiff(frame, reloaded)
    
    # Amplify difference by factor 10
    ela_map = cv2.convertScaleAbs(diff, alpha=10.0, beta=0.0)
    
    # Compute mean pixel intensity
    mean_intensity = np.mean(ela_map)
    
    # Normalize against expected baseline noise of ~15
    score = mean_intensity / 15.0
    score = min(max(score, 0.0), 1.0)
    
    return ela_map, score

def compute_optical_flow(frame1: np.ndarray, frame2: np.ndarray) -> Tuple[np.ndarray, float]:
    """
    Computes dense optical flow between two consecutive frames.
    Returns (flow field, mean flow magnitude).
    """
    if frame1 is None or frame2 is None or frame1.shape != frame2.shape:
        return np.zeros((10,10,2), dtype=np.float32), 0.0
        
    gray1 = cv2.cvtColor(frame1, cv2.COLOR_RGB2GRAY) if len(frame1.shape) == 3 else frame1
    gray2 = cv2.cvtColor(frame2, cv2.COLOR_RGB2GRAY) if len(frame2.shape) == 3 else frame2
    
    # Farneback dense optical flow
    flow = cv2.calcOpticalFlowFarneback(gray1, gray2, None, 0.5, 3, 15, 3, 5, 1.2, 0)
    
    # Compute magnitude
    magnitude, _ = cv2.cartToPolar(flow[..., 0], flow[..., 1])
    mean_magnitude = np.mean(magnitude)
    
    return flow, float(mean_magnitude)

def detect_splice_points(flow_sequence: List[float]) -> List[int]:
    """
    Detects splice points using a rolling window of 10 frames.
    Flags a frame if its flow magnitude > rolling_mean + 3 * rolling_std.
    """
    splice_indices = []
    window_size = 10
    
    for i in range(len(flow_sequence)):
        start_idx = max(0, i - window_size)
        window = flow_sequence[start_idx:i]
        
        if len(window) < 2:
            continue
            
        rolling_mean = np.mean(window)
        rolling_std = np.std(window)
        
        if flow_sequence[i] > (rolling_mean + 3 * rolling_std):
            # Index + 1 because flow[i] corresponds to transition frame[i] -> frame[i+1]
            splice_indices.append(i + 1)
            
    return splice_indices

def score_frame_tampering(ela_score: float, splice_score: float) -> float:
    """
    Computes final per-frame tampering score.
    Returns max(ela_score, splice_score).
    """
    return float(max(ela_score, splice_score))
