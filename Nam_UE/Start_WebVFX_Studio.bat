@echo off
setlocal
echo Starting SearchBE (0.0.0.0:8008) with VFX_DATA_DIR=G:\VFX_Search_UE5_Data ...
set "VFX_DATA_DIR=G:\VFX_Search_UE5_Data"
start "VFX SearchBE (:8008)" /D "F:\Docs\VFX_Search_UE5\SearchBE" cmd /k ""F:\Docs\VFX_Search_UE5\.venv\Scripts\python.exe" "F:\Docs\VFX_Search_UE5\SearchBE\main.py" serve --host 0.0.0.0 --port 8008"

echo Starting UE5.8 Headless Live Studio (PixelStreaming2 :8089 / Control :8009) ...
start "UE5 Live Studio (:8089/:8009)" "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" "F:\Docs\VFX_Search_UE5\VFXSearchHost\VFXSearchHost.uproject" -game -RenderOffscreen -ForceRes -ResX=1280 -ResY=720 -PixelStreamingEncoderCodec=H264 -PixelStreamingEncoderTargetBitrate=20000000 -PixelStreamingEncoderMinQuality=65 -PixelStreamingWebRTCDisableTransmitAudio=true -PixelStreamingWebRTCDisableReceiveAudio=true -PixelStreamingWebRTCDisableFrameDropper=true -PixelStreamingConnectionURL=ws://127.0.0.1:8888 -VFXLiveStudio -ExecCmds="Slate.bAllowThrottling 0, r.TextureStreaming 0" -NoSplash -Unattended

echo Starting WebFE Preview (0.0.0.0:4173) ...
start "VFX WebFE (:4173)" /D "F:\Docs\VFX_Search_UE5\WebFE" cmd /k "npx vite preview --host 0.0.0.0 --port 4173"

timeout /t 5 /nobreak >nul
start "" "http://localhost:4173/"
echo Opened http://localhost:4173/ (Wait ~5-10s for UE5 PixelStreaming2 warmup)
