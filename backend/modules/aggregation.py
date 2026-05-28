import sqlite3
import json
import statistics
from datetime import datetime
from typing import List, Union
import io
import os
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

DB_PATH = "forensics.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS analyses (
            id TEXT PRIMARY KEY,
            video_name TEXT,
            timestamp DATETIME,
            deepfake_score REAL,
            tampering_score REAL,
            metadata_score REAL,
            final_score REAL,
            verdict TEXT,
            flags TEXT,
            splice_indices TEXT
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS frame_scores (
            analysis_id TEXT,
            frame_index INTEGER,
            deepfake REAL,
            tampering REAL,
            FOREIGN KEY(analysis_id) REFERENCES analyses(id)
        )
    ''')
    conn.commit()
    conn.close()

# Auto-initialize on import
init_db()

def aggregate_scores(df_scores: List[float], ta_scores: List[float], mf_score: float) -> float:
    """
    Computes final score using weighted formula.
    """
    mean_df = statistics.mean(df_scores) if df_scores else 0.0
    mean_ta = statistics.mean(ta_scores) if ta_scores else 0.0
    final_score = (0.50 * mean_df) + (0.30 * mean_ta) + (0.20 * mf_score)
    return float(final_score)

def get_verdict(final_score: float) -> str:
    """
    Maps final score to verdict category.
    """
    if final_score <= 0.30:
        return "Real"
    elif final_score <= 0.65:
        return "Suspicious"
    else:
        return "Fake"

def save_result(analysis_id: str, video_name: str, scores: dict, verdict: str, flags: List[str] = None, splice_indices: List[int] = None) -> None:
    """
    Persists complete analysis results to SQLite database.
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    timestamp = datetime.now().isoformat()
    flags_str = json.dumps(flags) if flags else "[]"
    splice_str = json.dumps(splice_indices) if splice_indices else "[]"
    
    cursor.execute('''
        INSERT INTO analyses (id, video_name, timestamp, deepfake_score, tampering_score, metadata_score, final_score, verdict, flags, splice_indices)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        analysis_id, video_name, timestamp,
        scores.get('mean_deepfake', 0.0),
        scores.get('mean_tampering', 0.0),
        scores.get('metadata_score', 0.0),
        scores.get('final_score', 0.0),
        verdict, flags_str, splice_str
    ))
    
    frame_data = scores.get('frame_data', [])
    if frame_data:
        # frame_data: list of dicts {'frame_index': i, 'deepfake': df, 'tampering': ta}
        cursor.executemany('''
            INSERT INTO frame_scores (analysis_id, frame_index, deepfake, tampering)
            VALUES (?, ?, ?, ?)
        ''', [(analysis_id, f['frame_index'], f['deepfake'], f['tampering']) for f in frame_data])
        
    conn.commit()
    conn.close()

def generate_report(analysis_id: str, format: str = 'json') -> bytes:
    """
    Generates JSON or PDF report from database.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM analyses WHERE id = ?", (analysis_id,))
    analysis = cursor.fetchone()
    
    if not analysis:
        conn.close()
        raise ValueError(f"Analysis {analysis_id} not found.")
        
    cursor.execute("SELECT * FROM frame_scores WHERE analysis_id = ? ORDER BY frame_index", (analysis_id,))
    frames = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    data = dict(analysis)
    data['flags'] = json.loads(data['flags'])
    data['splice_indices'] = json.loads(data['splice_indices'])
    data['per_frame_timeline'] = frames
    
    if format.lower() == 'json':
        return json.dumps(data, indent=2).encode('utf-8')
    elif format.lower() == 'pdf':
        return _generate_pdf_report(data)
    else:
        raise ValueError("Unsupported format")

def _generate_pdf_report(data: dict) -> bytes:
    """
    Generates downloadable PDF report using ReportLab.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []
    
    # Title
    story.append(Paragraph(f"Forensic Fake Video Analysis Report", styles['Title']))
    story.append(Spacer(1, 12))
    
    # Verdict Badge
    verdict_style = ParagraphStyle('Verdict')
    verdict_style.fontSize = 18
    verdict_style.alignment = 1 # Center
    
    if data['verdict'] == "Real":
        verdict_style.textColor = colors.green
    elif data['verdict'] == "Suspicious":
        verdict_style.textColor = colors.orange
    else:
        verdict_style.textColor = colors.red
        
    story.append(Paragraph(f"Verdict: {data['verdict']}", verdict_style))
    story.append(Spacer(1, 24))
    
    # Video Info
    story.append(Paragraph(f"<b>Video Name:</b> {data['video_name']}", styles['Normal']))
    story.append(Paragraph(f"<b>Timestamp:</b> {data['timestamp']}", styles['Normal']))
    story.append(Spacer(1, 12))
    
    # Scores breakdown bar chart (represented as a table)
    score_data = [
        ['Metric', 'Score (0.0 to 1.0)'],
        ['Deepfake (Mean)', f"{data['deepfake_score']:.2f}"],
        ['Tampering (Mean)', f"{data['tampering_score']:.2f}"],
        ['Metadata', f"{data['metadata_score']:.2f}"],
        ['Final Score', f"{data['final_score']:.2f}"]
    ]
    t = Table(score_data, colWidths=[200, 150])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#2C3E50")),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0,0), (-1,0), 12),
        ('BACKGROUND', (0,1), (-1,-1), colors.HexColor("#ECF0F1")),
        ('GRID', (0,0), (-1,-1), 1, colors.black),
    ]))
    story.append(t)
    story.append(Spacer(1, 24))
    
    # Metadata Anomalies
    story.append(Paragraph("<b>Metadata Anomalies Detected:</b>", styles['Heading3']))
    if data['flags']:
        for flag in data['flags']:
            story.append(Paragraph(f"• {flag}", styles['Normal']))
    else:
        story.append(Paragraph("None detected. (Score 0.0)", styles['Normal']))
        
    story.append(Spacer(1, 12))
    
    # Splice Points
    story.append(Paragraph("<b>Splice Point Frames (Tampering):</b>", styles['Heading3']))
    if data['splice_indices']:
        story.append(Paragraph(f"Frames flagged: {data['splice_indices']}", styles['Normal']))
    else:
        story.append(Paragraph("No splices detected.", styles['Normal']))
        
    doc.build(story)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
