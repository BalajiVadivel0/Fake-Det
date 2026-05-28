import subprocess
import json
from datetime import datetime
from typing import Dict, Tuple, List

def extract_metadata(video_path: str) -> dict:
    """
    Extracts metadata using ffprobe and exiftool.
    Returns merged metadata dict.
    """
    metadata = {}
    
    # Run ffprobe
    try:
        ffprobe_cmd = [
            "ffprobe", "-v", "quiet", "-print_format", "json",
            "-show_format", "-show_streams", video_path
        ]
        ffprobe_res = subprocess.run(ffprobe_cmd, capture_output=True, text=True)
        if ffprobe_res.returncode == 0:
            ffprobe_data = json.loads(ffprobe_res.stdout)
            metadata['ffprobe'] = ffprobe_data
    except Exception as e:
        print(f"ffprobe execution error: {e}")
        
    # Run exiftool
    try:
        exif_cmd = ["exiftool", "-json", video_path]
        exif_res = subprocess.run(exif_cmd, capture_output=True, text=True)
        if exif_res.returncode == 0:
            exif_data = json.loads(exif_res.stdout)
            if len(exif_data) > 0:
                metadata['exiftool'] = exif_data[0]
    except Exception as e:
        print(f"exiftool execution error: {e}")
        
    return metadata

def check_gps_anomaly(metadata: dict) -> Tuple[float, str]:
    """
    Checks for GPS anomalies. Missing entirely = 0.4, coordinates (0,0) = 0.8
    """
    score = 0.0
    flag = ""
    
    exif = metadata.get('exiftool', {})
    
    if 'GPSLatitude' not in exif or 'GPSLongitude' not in exif:
        score = 0.4
        flag = "GPS data missing"
    else:
        try:
            lat = float(exif.get('GPSLatitude', 0))
            lon = float(exif.get('GPSLongitude', 0))
            if lat == 0.0 and lon == 0.0:
                score = 0.8
                flag = "GPS coordinates are (0,0)"
        except ValueError:
            pass
            
    return score, flag

def check_codec_chain(metadata: dict) -> Tuple[float, str]:
    """
    Parses codec history to check for re-encoding or unknown codecs.
    """
    score = 0.0
    flag = ""
    
    ffprobe = metadata.get('ffprobe', {})
    streams = ffprobe.get('streams', [])
    
    codecs_found = set()
    for s in streams:
        if s.get('codec_type') == 'video':
            codecs_found.add(s.get('codec_name', '').lower())
            
    if 'h264' in codecs_found and 'hevc' in codecs_found:
        score = 0.6
        flag = "Multiple re-encoding events detected (h264 and hevc)"
        
    for s in streams:
        if s.get('codec_type') == 'video':
            tag = str(s.get('codec_tag_string', '')).lower()
            if 'unknown' in tag:
                score = 0.8
                flag = "Unknown codec tag detected"
                
    return score, flag

def check_software_signature(metadata: dict) -> Tuple[float, str]:
    """
    Checks metadata fields against known deepfake tools.
    """
    score = 0.0
    flag = ""
    suspicious_tools = ['deepfacelab', 'faceswap', 'simswap', 'avatarify', 'roop', 'reface']
    
    exif = metadata.get('exiftool', {})
    software = str(exif.get('Software', '')).lower()
    encoding_tool = str(exif.get('EncodingTool', '')).lower()
    writing_app = str(exif.get('WritingApp', '')).lower()
    
    for tool in suspicious_tools:
        if tool in software or tool in encoding_tool or tool in writing_app:
            score = 1.0
            flag = f"Suspicious software signature detected: {tool}"
            break
            
    return score, flag

def check_timestamp_inconsistency(metadata: dict) -> Tuple[float, str]:
    """
    Compares Exif CreateDate with ffprobe creation_time.
    """
    score = 0.0
    flag = ""
    
    exif = metadata.get('exiftool', {})
    ffprobe = metadata.get('ffprobe', {})
    
    try:
        create_date_str = exif.get('CreateDate')
        format_tags = ffprobe.get('format', {}).get('tags', {})
        creation_time_str = format_tags.get('creation_time')
        
        if create_date_str and creation_time_str:
            # Exiftool typically provides "YYYY:MM:DD HH:MM:SS" or "YYYY:MM:DD HH:MM:SS±HH:MM"
            dt_exif_str = str(create_date_str).replace("-", ":")[:19]
            dt_exif = datetime.strptime(dt_exif_str, "%Y:%m:%d %H:%M:%S")
            
            # FFprobe format "YYYY-MM-DDTHH:MM:SS.xxxxxxZ"
            dt_ffprobe_str = str(creation_time_str)[:19]
            dt_ffprobe = datetime.strptime(dt_ffprobe_str, "%Y-%m-%dT%H:%M:%S")
            
            diff_hours = abs((dt_exif - dt_ffprobe).total_seconds()) / 3600.0
            if diff_hours > 48:
                score = 0.5
                flag = f"Timestamp inconsistency > 48h ({diff_hours:.1f}h diff)"
    except Exception as e:
        print(f"Date parsing error: {e}")
        
    return score, flag

def generate_metadata_score(metadata: dict) -> Tuple[float, List[str]]:
    """
    Computes weighted final metadata score and collects anomaly flags.
    """
    gps_score, gps_flag = check_gps_anomaly(metadata)
    codec_score, codec_flag = check_codec_chain(metadata)
    software_score, sw_flag = check_software_signature(metadata)
    time_score, time_flag = check_timestamp_inconsistency(metadata)
    
    final_score = (0.2 * gps_score) + (0.3 * codec_score) + (0.4 * software_score) + (0.1 * time_score)
    final_score = min(max(final_score, 0.0), 1.0)
    
    flags = [f for f in [gps_flag, codec_flag, sw_flag, time_flag] if f]
    
    return final_score, flags
