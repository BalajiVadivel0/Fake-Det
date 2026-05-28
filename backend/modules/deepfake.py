import torch
import torch.nn as nn
import torchvision.transforms as transforms
import timm
import cv2
import numpy as np
import warnings
from typing import List

# Transforms as specified
transform = transforms.Compose([
    transforms.ToPILImage(),
    transforms.Resize(224),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
])

def load_model(weights_path: str = "models/efficientnet_b4_ff++.pth") -> nn.Module:
    """
    Loads EfficientNet-B4 and the pretrained FaceForensics++ weights.
    """
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    if device.type == 'cpu':
        warnings.warn("GPU unavailable! Falling back to CPU. Inference will be slow.")
        
    model = timm.create_model('efficientnet_b4', pretrained=False, num_classes=1)
    
    try:
        model.load_state_dict(torch.load(weights_path, map_location=device))
        print(f"Successfully loaded model weights from {weights_path}")
    except FileNotFoundError:
        warnings.warn(f"Weights file not found at {weights_path}. Model will use random initialization for now.")
    except Exception as e:
        warnings.warn(f"Error loading weights: {e}")
        
    model = model.to(device)
    model.eval()
    return model

# Global model instance
model_instance = load_model()

def predict(face_crop: np.ndarray) -> float:
    """
    Classifies a face crop. Returns fake probability 0.0-1.0.
    Expects a face crop from MOD-01.
    """
    if face_crop is None or face_crop.size == 0:
        return 0.0
        
    # MOD-01 crop_face returns float32 [0,1]. ToPILImage expects uint8 [0,255] or float32 [0,1].
    # But usually it's safer to provide uint8 to torchvision transforms.
    if face_crop.dtype == np.float32:
        face_crop_uint8 = (face_crop * 255).astype(np.uint8)
    else:
        face_crop_uint8 = face_crop
        
    tensor = transform(face_crop_uint8).unsqueeze(0)
    device = next(model_instance.parameters()).device
    tensor = tensor.to(device)
    
    with torch.no_grad():
        logit = model_instance(tensor)
        score = torch.sigmoid(logit).item()
        
    return score

def batch_predict(frame_list: List[np.ndarray], batch_size: int = 16) -> List[float]:
    """
    Batch inference for uploaded files. Groups face crops into batches of 16.
    """
    scores = []
    
    for i in range(0, len(frame_list), batch_size):
        batch_crops = frame_list[i:i+batch_size]
        tensors = []
        valid_indices = []
        
        for idx, crop in enumerate(batch_crops):
            if crop is None or crop.size == 0:
                continue
                
            if crop.dtype == np.float32:
                crop_uint8 = (crop * 255).astype(np.uint8)
            else:
                crop_uint8 = crop
                
            t = transform(crop_uint8)
            tensors.append(t)
            valid_indices.append(idx)
            
        # Initialize scores for this batch with 0.0
        batch_scores = [0.0] * len(batch_crops)
        
        if len(tensors) > 0:
            batch_tensor = torch.stack(tensors)
            device = next(model_instance.parameters()).device
            batch_tensor = batch_tensor.to(device)
            
            with torch.no_grad():
                logits = model_instance(batch_tensor)
                probs = torch.sigmoid(logits).squeeze(-1).cpu().numpy()
                
                # Assign probabilities back to their correct positions
                for v_idx, prob in zip(valid_indices, probs):
                    batch_scores[v_idx] = float(prob)
                    
        scores.extend(batch_scores)
        
    return scores

def generate_gradcam(face_crop: np.ndarray, model: nn.Module) -> np.ndarray:
    """
    Generates a Grad-CAM heatmap overlay.
    Hooks the last convolutional block of EfficientNet-B4.
    """
    if face_crop is None or face_crop.size == 0:
        return np.zeros((224, 224, 3), dtype=np.uint8)
        
    if face_crop.dtype == np.float32:
        face_crop_uint8 = (face_crop * 255).astype(np.uint8)
    else:
        face_crop_uint8 = face_crop
        
    tensor = transform(face_crop_uint8).unsqueeze(0)
    device = next(model.parameters()).device
    tensor = tensor.to(device)
    
    # Hooks to store gradients and activations
    gradients = []
    activations = []
    
    def backward_hook(module, grad_input, grad_output):
        gradients.append(grad_output[0].detach())
        
    def forward_hook(module, input, output):
        activations.append(output.detach())
        
    # Hook the last convolutional block in EfficientNet (blocks[-1])
    try:
        target_layer = model.blocks[-1]
    except AttributeError:
        # Fallback if structure is different
        target_layer = list(model.children())[-3]
        
    h1 = target_layer.register_forward_hook(forward_hook)
    h2 = target_layer.register_backward_hook(backward_hook)
    
    # Forward pass
    model.eval()
    # Need to require grad for input? No, we hook the layer directly.
    # Wait, PyTorch might not compute gradients if the model is in eval mode and no tensors require grad.
    # We must enable grad temporarily
    with torch.enable_grad():
        logit = model(tensor)
        # We compute gradients w.r.t the "Fake" class (which is the only output since num_classes=1)
        score = torch.sigmoid(logit)
        model.zero_grad()
        score.backward()
        
    h1.remove()
    h2.remove()
    
    if len(gradients) == 0 or len(activations) == 0:
        return face_crop_uint8
        
    grads = gradients[0].cpu().numpy()
    acts = activations[0].cpu().numpy()
    
    # Global average pooling on gradients
    weights = np.mean(grads, axis=(2, 3))[0, :]
    
    # Weighted combination of activation maps
    cam = np.zeros(acts.shape[2:], dtype=np.float32)
    for i, w in enumerate(weights):
        cam += w * acts[0, i, :, :]
        
    # ReLU
    cam = np.maximum(cam, 0)
    
    # Normalize
    cam = cam - np.min(cam)
    if np.max(cam) != 0:
        cam = cam / np.max(cam)
        
    # Resize and apply colormap
    cam = cv2.resize(cam, (face_crop_uint8.shape[1], face_crop_uint8.shape[0]))
    cam = np.uint8(255 * cam)
    heatmap = cv2.applyColorMap(cam, cv2.COLORMAP_JET)
    
    # Overlay
    overlay = cv2.addWeighted(face_crop_uint8, 0.6, heatmap, 0.4, 0)
    return overlay
