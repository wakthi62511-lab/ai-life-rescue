from pathlib import Path
import pytest
from fastapi import HTTPException
ROOT=Path(__file__).resolve().parent.parent

def test_dockerfile_installs_ffmpeg_free():
    assert "apt-get install -y --no-install-recommends ffmpeg" in (ROOT/"Dockerfile").read_text()

def test_frontend_validation_history_preview():
    js=(ROOT/"frontend/app.js").read_text(); css=(ROOT/"frontend/app.css").read_text()
    assert "studioPromptOk" in js and "আগে ছবির বর্ণনা লিখুন" in js
    assert "refreshStudioHistory" in js and 'id=studioHistory' in js
    assert "max-height:420px" in css and "object-fit:contain" in css

def test_empty_local_prompt_rejected_bangla():
    from backend.phase3 import studio_image, ImageIn
    with pytest.raises(HTTPException) as e: studio_image(ImageIn(prompt="  "))
    assert e.value.status_code==400 and "বর্ণনা" in e.value.detail

def test_empty_video_rejected_bangla():
    from backend.phase3 import studio_video, VideoIn
    with pytest.raises(HTTPException) as e: studio_video(VideoIn(title="",scenes=[]))
    assert e.value.status_code==400

def test_v115_history_recording_wired():
    s=(ROOT/"backend/v115_tools.py").read_text()
    assert s.count("_record_generation(")>=8  # def + 7 success paths
