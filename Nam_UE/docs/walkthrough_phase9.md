# Giai đoạn 9 Walkthrough: UE 5.8 Live `PixelStreaming2` WebRTC & Niagara User Parameters

Giai đoạn 9 thay thế hoàn toàn Three.js trong `WebFE` bằng **luồng render thời gian thực trực tiếp từ Unreal Engine 5.8.4 (`PixelStreaming2` WebRTC `1280×720 @ 60fps`)**, giúp hiệu ứng hiển thị trên trình duyệt **khớp 100% từng pixel với Unreal Engine** (vật liệu HLSL, ACES Bloom, Refraction, Nanite, ánh sáng động & bóng đổ PBR), đồng thời giữ nguyên toàn bộ công cụ Search S+K, Multi-VFX Studio và mở khóa **Niagara User Parameters trực tiếp**.

---

## 1. Kiến trúc & Các thành phần đã triển khai

### 1.1 UE 5.8 Runtime Studio (`VFXSearchHost`)
- [VFXSearchHost.uproject](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/VFXSearchHost.uproject): bật plugin `"PixelStreaming2"`.
- [VFXSearchHost.Build.cs](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Source/VFXSearchHost/VFXSearchHost.Build.cs): thêm module `"NiagaraCore"`, `"PixelStreaming2"`, `"PixelStreaming2Core"`, `"PixelStreaming2Servers"`, `"PixelStreaming2Input"`, `"HTTPServer"`, `"Json"`, `"JsonUtilities"`.
- [DefaultEngine.ini](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Config/DefaultEngine.ini): cấu hình `GameDefaultMap=/Engine/Maps/Entry.Entry` và `GlobalDefaultGameMode=/Script/VFXSearchHost.VFXLiveStudioGameMode`.
- [VFXStudioCameraPawn.h](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Source/VFXSearchHost/VFXStudioCameraPawn.h) & [VFXStudioCameraPawn.cpp](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Source/VFXSearchHost/VFXStudioCameraPawn.cpp): điều khiển Orbit / Pan / Zoom, Camera Presets (`persp/front/top/side/reset`), `AutoOrbit`, `ScreenUVToWorldRay`, và tích hợp `USceneCaptureComponent2D` + `UTextureRenderTarget2D` (`1280×720`, `RTF_RGBA8_SRGB`, `bAlwaysPersistRenderingState=true`, Bloom + Tonemapper + TAA).
- [VFXLiveStudioManager.h](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Source/VFXSearchHost/VFXLiveStudioManager.h) & [VFXLiveStudioManager.cpp](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Source/VFXSearchHost/VFXLiveStudioManager.cpp): quản lý multi-VFX `ANiagaraActor`, đọc & chỉnh live `Niagara User Parameters` (`float`, `int`, `bool`, `vec3`/`position`, `color`), chuyển đổi `Stage` (`off/pbr/checker`), lưới 1m, Gizmo 3D raycast (`W/E/R`), Dual Compare side-by-side (`__compare_slot__` tại `X = 1.8m`), đồng bộ playback (`Play/Pause/Speed/Seek`).
- [VFXLiveStudioSubsystem.h](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Source/VFXSearchHost/VFXLiveStudioSubsystem.h) & [VFXLiveStudioSubsystem.cpp](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Source/VFXSearchHost/VFXLiveStudioSubsystem.cpp): khởi chạy embedded C++ Signalling Server (`ws://127.0.0.1:8089` / streamer `:8888`), gắn `UE::PixelStreaming2::CreateVideoProducerRenderTarget` (`60fps`, `SetCoupleFramerate(false)`), xử lý DataChannel `UIInteraction`/`Response`, và phục vụ HTTP Control API tại `http://127.0.0.1:8009` (`/live/health`, `/live/state`, `/live/command` kèm CORS `*`).

### 1.2 WebFE (`React` + `PixelStreaming2` WebRTC)
- Xóa `ThreeVfxViewport.tsx`, thư mục `WebFE/src/three/` và loại bỏ `three` / `@types/three` khỏi [package.json](file:///f:/Docs/VFX_Search_UE5/WebFE/package.json).
- [ue5LiveApi.ts](file:///f:/Docs/VFX_Search_UE5/WebFE/src/api/ue5LiveApi.ts): HTTP client cho `/ue5/live/*`.
- [usePixelStreaming.ts](file:///f:/Docs/VFX_Search_UE5/WebFE/src/hooks/usePixelStreaming.ts): kết nối WebSocket `/ps-ws` (`binaryType = 'arraybuffer'`), WebRTC `RTCPeerConnection` với hàng đợi `iceCandidate`, lọc `evt.track.kind === 'video'` (tránh stream audio ghi đè `video.srcObject`), cập nhật độ phân giải & DataChannel `UIInteraction` (ID `50`) + `Response` (ID `1`).
- [Ue5LiveViewport.tsx](file:///f:/Docs/VFX_Search_UE5/WebFE/src/components/Ue5LiveViewport.tsx): `<video id="ue5-live-video">` kèm HUD 1 hàng flex-wrap gọn trên cả Desktop Dual Compare lẫn Mobile `390×844`, Drag & Drop, Orbit/Pan/Zoom, Camera Presets, Gizmo `W/E/R`, và `K-Overlay` HUD.
- [SceneInspectorTab.tsx](file:///f:/Docs/VFX_Search_UE5/WebFE/src/components/SceneInspectorTab.tsx), [ReferencePreviewPanel.tsx](file:///f:/Docs/VFX_Search_UE5/WebFE/src/components/ReferencePreviewPanel.tsx), [App.tsx](file:///f:/Docs/VFX_Search_UE5/WebFE/src/App.tsx): thêm bảng **Niagara User Parameters** kèm nút **Reset Params**, giữ nguyên `UE5 Ref` & `Phân tích K`.
- [vite.config.ts](file:///f:/Docs/VFX_Search_UE5/WebFE/vite.config.ts) & [Start_WebVFX_Studio.bat](file:///f:/Docs/VFX_Search_UE5/Start_WebVFX_Studio.bat): thêm proxy `/ue5` → `:8009`, `/ps-ws` → `:8089`, `selfDestroying: true` cho PWA, và tự động chạy `SearchBE (:8008)` + UE5 Headless (`-game -RenderOffscreen`) + `WebFE (:4173)`.

---

## 2. Những lỗi kỹ thuật đã xử lý trong quá trình tích hợp

1. **`StopStreaming()` đồng bộ ngắt kết nối `EpicRtcSession`**: bỏ `StopStreaming()` và chỉ đăng ký `UIInteraction` 1 lần để `DefaultStreamer` kết nối Signalling sạch sẽ.
2. **Signalling gửi Binary WebSocket frames (`0x82`)**: trình duyệt mặc định nhận `Blob`, nên đã đặt `ws.binaryType = 'arraybuffer'` và decode UTF-8 trong `usePixelStreaming.ts`.
3. **Slate BackBuffer không đẩy frame ở chế độ `-RenderOffscreen`**: gắn `USceneCaptureComponent2D` + `UTextureRenderTarget2D` (`1280×720`) với `CreateVideoProducerRenderTarget()` móc `OnEndFrameRT`.
4. **Deadlock `SetCoupleFramerate(true)`**: chế độ coupled chờ `OnCaptureComplete` trước khi `FFrameRunnable` đẩy frame đầu tiên, trong khi capturer chỉ được tạo sau frame đầu tiên → đổi sang `Streamer->SetCoupleFramerate(false)`.
5. **Track Audio ghi đè `video.srcObject`**: UE5 gửi 2 `MediaStream` riêng biệt cho Video và Audio → thêm guard `if (evt.track.kind !== 'video') return;`.

6. **Lỗi tối kép (`^2.2` double-darkening) trên `RenderTarget`**: `PixelStreaming2` đọc `RTF_RGBA8_SRGB` với `bIsSRGB=false` nên ảnh bị tối kép; đổi `LiveRenderTarget` sang `RTF_RGBA8` + `TargetGamma = 2.2f` giúp màu sắc/kim loại khớp chuẩn UE5.
7. **Exposure, Texture Streaming & Skylight lệch so với `UE5 Ref` ở `-game -RenderOffscreen`**:
   - `ShowFlags.SetEyeAdaptation(false)` trong UE 5.8 khóa cứng `ExposureCompensationSettings = 1.0f` và bỏ qua hoàn toàn `AutoExposureBias` → chuyển sang `ShowFlags.SetEyeAdaptation(true)` + `AEM_Manual` + `AutoExposureApplyPhysicalCameraExposure = false` + `AutoExposureBias = 1.0f` (+1 EV khớp mặc định `FPreviewScene` / `CVarDefaultAutoExposureBias`), đồng thời giúp slider `Emissive Boost` (`0.30x`–`2.50x`) tác động rõ rệt (kết hợp `BloomThreshold = 0.85f` khi boost `> 1.05x` để sàn caro không bị cháy sáng).
   - Bổ sung `r.TextureStreaming=0`, `r.Streaming.FullyLoadUsedTextures=1` trong [DefaultEngine.ini](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Config/DefaultEngine.ini) & [Start_WebVFX_Studio.bat](file:///f:/Docs/VFX_Search_UE5/Start_WebVFX_Studio.bat) để texture VFX luôn giữ Mip 0 sắc nét khi chạy offscreen `SceneCapture2D`.
   - Thay `DefaultCubemap` ngả rêu-nâu bằng `/Engine/EngineResources/GrayLightTextureCube.GrayLightTextureCube` + `bLowerHemisphereIsBlack = false`, căn chỉnh `KeyLight` (`2.0f`) / `FillLight` (`0.45f`) / `AmbientSky` (`0.65f`), tách riêng `FloorMat` (`Stage: Sàn + Cầu`) vs `WorldGridMaterial` (`Stage: Caro`), nâng `OrbitTarget.Z` khi auto-frame để hiệu ứng mặt đất đứng giữa khung hình.
   - Chặn rò rỉ Commit/NVENC và throttling nền theo [ue5_pixel_streaming2_reference.md](file:///f:/Docs/VFX_Search_UE5/docs/ue5_pixel_streaming2_reference.md): `Slate.bAllowThrottling=0`, `-PixelStreamingEncoderTargetBitrate=20000000`, `-PixelStreamingEncoderMinQuality=65`, `-PixelStreamingWebRTCDisableTransmitAudio=true`, `-PixelStreamingWebRTCDisableReceiveAudio=true`, `-PixelStreamingWebRTCDisableFrameDropper=true`.
   - Lưu ý xác minh `NS_ethereal_blossoms_gildedbloom`: kết cấu gốc `T_EtherealBlossoms_BaseColor` tại `(0.5, 0.5)` là màu xanh rêu `(37, 47, 31)` nên `UE5 Live` render đúng asset thật khi texture đã stream Mip 0 (ảnh `UE5 Ref` offline trước đó chỉ ra xám `(146/165/181)` do placeholder texture chưa stream).

---

## 3. Kết quả kiểm thử đã xác minh (Pass cuối sau chỉnh sửa parity)

- **Build UE 5.8.4 (`Build.bat VFXSearchHostEditor Win64 Development ... -NoUBA`)**: thành công, **0 lỗi** (`5.81s`).
- **Build WebFE (`npm run build` / `tsc -b && vite build`)**: thành công, **0 lỗi TypeScript**, bundle JS `236.36 kB`.
- **SearchBE Pipeline Tests (`tests/test_niagara_pipeline.py`)**: **4/4 PASS** (`OK` trong `1.060s`).
- **HTTP Health & Control API (`:8009`, `:8008`, `:4173`)**: `live/health` báo `liveMode: true`, `signallingReady: true`, `streamerStreaming: true`, `connectedPlayers: 1`; `SearchBE` phục vụ đủ `371` records; `WebFE` trả `200`.
- **Chrome DevTools E2E (`http://localhost:4173/`, `1280×800`, `ignoreCache: true`)**:
  - **Stream WebRTC**: `<video id="ue5-live-video">` kết nối sạch và hiển thị **`UE5 Live • 1280×720 • 60fps`**.
  - **Console & Network**: **0 console errors / 0 warnings**, **0 failed HTTP requests** (`245` requests trả HTTP `200`/`304`).
  - **`NS_FireEffect` + `Stage: Caro` & `Emissive Boost`**: sàn caro trung tính khớp `UE5 Ref`, ngọn lửa cân giữa khung hình; kéo `Emissive Boost` lên `2.50x` làm lửa và ánh sáng phản chiếu sàn rực ấm mà **không cháy trắng sàn caro**, reset `1.00x` sạch sẽ.
  - **Các hiệu ứng đã kiểm chứng**: `NS_Laser_01` (lõi trắng nóng + plasma tím hồng rực), `NS_FireworkBurst` (góc rộng thấy tia dẫn vàng & chùm pháo hoa), `NS_Linear_Wipe_Money_Coins_Float_01` (kim loại vàng bóng trên `Stage: Sàn + Cầu`), `NS_Rainbow_Lens_Flare_09_Infinite`, `NS_Anime_Star_01_Bunch_Loop`, `NS_Dirt_Explosion`, `Instance Speed`, `Start Delay`, `Emitter Eye Toggles`, và Dual Compare side-by-side. (*Lưu ý: `Tint Color` dùng `<input type="color">` gốc trình duyệt nên không tự động set qua CDP `fill()`, hoạt động bình thường với click người dùng.*)
