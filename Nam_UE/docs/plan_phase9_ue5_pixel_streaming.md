# Kế hoạch Giai đoạn 9: UE 5.8 Pixel Streaming 2 Live Studio (Khớp 100% UE5 trên Web + Chỉnh User Parameters thực)

> **Mục tiêu**: Thay thế hoàn toàn renderer Three.js bằng luồng render trực tiếp **Unreal Engine 5.8 `PixelStreaming2` (WebRTC 60fps)** chạy ngầm (`-game -RenderOffscreen`), để mọi hiệu ứng trên Web **khớp 100% từng pixel với Unreal Engine** (bao gồm full HLSL Material, ACES Tonemapper, Bloom, Refraction/Distortion, Nanite Mesh như `FlowerVFXFree`, Ribbon, Lights), đồng thời mở khóa chỉnh sửa trực tiếp toàn bộ **Niagara User Parameters thật** (`Float`, `Int`, `Bool`, `Vec3`, `LinearColor`) cùng Scene Builder, Gizmo `W/E/R` và Dual Compare.

---

## 1. Tại sao phải chuyển sang Pixel Streaming 2?

- **Giới hạn vật lý của WebGL/Three.js**: Các gói VFX của Epic, Vefects, MagicSampler hay FlowerVFXFree sử dụng **HLSL Material Node Graph**, `DynamicParameter`, `SceneColor` Refraction, Vertex Collapse WPO, Nanite mesh >1–2M triangles, `EOO` channel-packed flipbook và UE5 Bloom/ToneCurve. Việc chuyển đổi tĩnh qua `SimCache3D` + PNG chỉ xấp xỉ được ~60–80%, không thể giống 100% bản gốc trong Editor.
- **Sức mạnh có sẵn trong UE 5.8.4**: Qua khảo sát thư mục cài đặt `UE_5.8\Engine\Plugins\Media\PixelStreaming2`, UE 5.8 **đã tích hợp sẵn `PixelStreaming2Servers::MakeSignallingServer()` thuần C++** (không cần cài thêm Node.js Signalling Server ngoài) kèm bộ mã hóa phần cứng GPU **NVENC WebRTC 60fps** (`IPixelStreaming2Module`) và kênh dữ liệu 2 chiều (`SendAllPlayersMessage` + DataChannel input).

---

## 2. Quyết định Thiết kế đã chốt (từ `/grill-me`)

1. **Thay thế hoàn toàn Three.js trên WebFE**: Viewport 3D của `WebFE` chỉ dùng **UE5 Live (`PixelStreaming2` WebRTC)**; `SearchBE` (`:8008`) vẫn giữ vai trò tìm kiếm S+K, lọc 24 packs, cung cấp dữ liệu `NiagaraK`, `Phân tích K` và `UE5 Ref`.
2. **Cách chạy tiến trình UE5 (`-game -RenderOffscreen`)**: `Start_WebVFX_Studio.bat` tự động khởi chạy `UnrealEditor.exe VFXSearchHost.uproject -game -RenderOffscreen` tải một map siêu nhẹ (chỉ có Light, Backdrop/Grid, Demo Stage, Orbit Camera & `AVFXLiveStudioManager`), giảm tối đa RAM/VRAM so với mở Full Editor.
3. **Đầy đủ công cụ Multi-VFX Studio + Niagara User Parameters thật**:
   - Giữ nguyên Scene Outliner, Undo/Redo, Export/Import `.vfxscene.json`, Playback (`Play/Pause/Restart/Speed/Seek`), Stage (`Tắt / Sàn + Cầu / Tường Caro`), Theme (`Tối/Xám/Sáng`), Camera Presets (`Persp/Front/Top/Side`, `Orbit`, `Focus`).
   - Hỗ trợ **Gizmo `W/E/R` trực tiếp trên khung stream UE5** (Web gửi NDC click/drag qua cầu điều khiển -> UE5 raycast, vẽ Gizmo 3D & kéo Transform, trả ngược tọa độ về Panel phải).
   - Hỗ trợ **Dual Compare trong cùng 1 Viewport UE5** (tự động đặt 2 VFX cạnh nhau tại `X = -1.6m` và `X = +1.6m`, đồng bộ timeline).
   - Mở khóa bảng **Niagara User Parameters thật** (đọc động từ `UNiagaraComponent->GetOverrideParameters()`) để đổi màu sắc, bán kính, tốc độ spawn, v.v. ngay trên Web!

---

## 3. Kiến trúc Hệ thống

```mermaid
flowchart LR
    BAT["Start_WebVFX_Studio.bat"] --> BE["SearchBE (:8008) S+K Search & K-Analytics"]
    BAT --> UE["UE 5.8 -game -RenderOffscreen (VFXLiveStudio)"]
    BAT --> FE["WebFE (:4173) React Studio UI"]
    UE -->|"Embedded PixelStreaming2Servers (:8089/:8888) WebRTC H264 60fps"| FE
    FE -->|"WebRTC DataChannel / HTTP :8009 (Spawn, Gizmo, UserParams, Orbit)"| UE
    UE -->|"Sync Transform + Real UserParameters JSON"| FE
    BE -->|"Search 371 VFX, Packs, K, UE5 Ref"| FE
```

---

## 4. Thay đổi chi tiết theo từng thành phần

### Phần A — Cấu hình UE 5.8 Project & Plugin (`VFXSearchHost/`)

#### [MODIFY] [VFXSearchHost.uproject](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/VFXSearchHost.uproject)
- Bật plugin `PixelStreaming2`:
  ```json
  { "Name": "PixelStreaming2", "Enabled": true }
  ```

#### [MODIFY] [VFXSearchHost.Build.cs](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Source/VFXSearchHost/VFXSearchHost.Build.cs)
- Bổ sung module runtime cho phép điều khiển Pixel Streaming 2, HTTP Control API và Niagara ngay khi chạy `-game`:
  ```csharp
  PublicDependencyModuleNames.AddRange(new string[]
  {
      "Core", "CoreUObject", "Engine", "InputCore", "Niagara",
      "PixelStreaming2", "PixelStreaming2Core", "PixelStreaming2Servers", "PixelStreaming2Input",
      "HTTPServer", "Json", "JsonUtilities"
  });
  ```

#### [MODIFY] [DefaultEngine.ini](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Config/DefaultEngine.ini)
- Thiết lập `GameDefaultMap` trỏ tới map nhẹ `/Engine/Maps/Templates/OpenWorld` hoặc map trống tạo sẵn `/Game/VFXLiveStudio/L_VFXLiveStudio` (hoặc tạo scene runtime hoàn toàn bằng C++ trên một Empty Level), bật `r.BloomQuality=5`, khóa AutoExposure để ánh sáng ổn định.

---

### Phần B — UE 5.8 C++ Live Studio Runtime (`VFXSearchHost/Source/VFXSearchHost/`)

#### [NEW] `VFXLiveStudioSubsystem.h` & `.cpp` (`UGameInstanceSubsystem`)
- Khởi tạo ngay khi tiến trình `-game -RenderOffscreen` chạy:
  1. Gọi `UE::PixelStreaming2Servers::MakeSignallingServer()` khởi chạy embedded C++ signalling server (`--HttpPort=8089 --StreamerPort=8888 --ServeHttps=false`).
  2. Tạo/lấy streamer qua `IPixelStreaming2Module::Get().CreateStreamer("VFXLiveStudio")`, trỏ `ws://127.0.0.1:8888`, đặt `SetStreamFPS(60)`, đăng ký nhận sự kiện input/UI interaction từ Web.
  3. Mở router `FHttpServerModule::Get().GetHttpRouter(8009)` (CORS `*`) cung cấp fallback REST endpoints song song DataChannel:
     - `GET /live/health` (FPS, trạng thái streamer, số `ANiagaraActor` đang sống)
     - `GET /live/state` (danh sách instance, transform, timeline, User Parameters thật của mỗi instance)
     - `POST /live/command` (nhận JSON action: `spawn`, `remove`, `duplicate`, `clear`, `setTransform`, `setUserParam`, `resetUserParams`, `setPlayback`, `setCameraPreset`, `orbitDrag`, `gizmoPointer`, `setStageMode`, `setCompare`)

#### [NEW] `AVFXStudioCameraPawn.h` & `.cpp`
- Camera Pawn chuẩn OrbitControls trong UE5 (`SpringArm` hoặc tính toán `Yaw`, `Pitch`, `Distance`, `Target` theo tọa độ UE5 Z-up cm):
  - Hỗ trợ `Orbit(dYaw, dPitch)`, `Pan(dx, dy)`, `Zoom(dDist)`, `AutoOrbit`, `FocusOn(FVector Center, float Radius)`, và 4 preset `Persp / Front / Top / Side`.

#### [NEW] `AVFXLiveStudioManager.h` & `.cpp`
- **`Manage Instances`**: Dùng `StaticLoadObject(UNiagaraSystem::StaticClass(), nullptr, *AssetPath)` nạp trực tiếp bất kỳ asset nào trong 371 hiệu ứng `/Game/*`, gắn vào `ANiagaraActor`, hỗ trợ `StartDelay`, `Speed` (`SetCustomTimeDilation`), `Pause/Play/Seek` (`SetAgeUpdateMode(DesiredAge)` + `SeekToDesiredAge` khi scrub timeline), bật/tắt `Solo`/visibility từng Emitter hoặc toàn Actor.
- **`Real Niagara User Parameters`**: Đọc động `Comp->GetOverrideParameters().GetParameters(Vars)` (tương tự `SVFXSceneInspector` ở GĐ3) cho `float`, `int32`, `bool`, `Vec3`, `Position`, `LinearColor`; serialize JSON schema `{ name, type, value, defaultValue }` trả về WebFE để sinh UI slider/color-picker và ghi ngược bằng `Comp->SetVariable*`.
- **`3D Gizmo W/E/R` & Raycast**:
  - Khi Web gửi tọa độ chuột `NDC (x, y)`: thực hiện `DeprojectScreenPositionToWorld` từ Camera Pawn:
    - Click chọn instance gần tia nhất (`HitSphere` / `Actor->GetComponentsBoundingBox`).
    - Vẽ Gizmo 3 trục `X/Y/Z` (`DrawDebugLine` / runtime axis meshes không bị Bloom làm chói) theo chế độ `translate / rotate / scale`; khi đang kéo trục, chiếu tia chuột lên mặt phẳng trục và cập nhật Transform trực tiếp, đồng thời bắn JSON `transformUpdated` về WebFE (`SendAllPlayersMessage`) để thanh trượt Panel phải nhảy đồng bộ!
- **`Demo Stage & Environment`**:
  - Tạo sẵn Actor/Component cho `Grid 1m` (vẽ lưới 1m chuẩn xác), `Stage: Tắt | Sàn + Cầu PBR | Tường Caro`, Sky/Directional light điều chỉnh theo `Dark / Slate / Light`.
- **`Side-by-Side Dual Compare`**:
  - Khi `compareEffectId` khác null: đặt nhóm/hiệu ứng chính ở `X = -160cm` và bản so sánh ở `X = +160cm` trong cùng Viewport UE5 kèm tự động Focus camera bao trọn 2 hiệu ứng.

---

### Phần C — `WebFE` Pixel Streaming Client & Studio UI (`WebFE/src/`)

#### [MODIFY] [vite.config.ts](file:///f:/Docs/VFX_Search_UE5/WebFE/vite.config.ts) & [package.json](file:///f:/Docs/VFX_Search_UE5/WebFE/package.json)
- Bổ sung proxy trong `server.proxy` & `preview.proxy`:
  - `/ue5`: trỏ `http://127.0.0.1:8009` (Control REST API)
  - `/ps-ws`: WebSocket proxy (`ws: true`) trỏ `ws://127.0.0.1:8089` (Pixel Streaming 2 Signalling)
- Gỡ `three` và `@types/three` khỏi `dependencies` / `manualChunks` sau khi hoàn tất chuyển đổi để bundle gọn nhẹ.

#### [NEW] `WebFE/src/api/ue5LiveApi.ts` & `WebFE/src/hooks/usePixelStreaming.ts`
- Client WebRTC chuẩn HTML5 thuần (~180 dòng TypeScript, hoặc gói chính chủ Epic `@epicgames-ps/lib-pixelstreamingfrontend-ue5.5`) kết nối `ws://<host>/ps-ws`:
  - Bắt tay SDP/ICE WebRTC với `VFXLiveStudio` trong UE5 -> gắn `MediaStream` 60fps vào `<video playsInline autoPlay muted>`.
  - Kênh gửi/nhận JSON command qua **WebRTC DataChannel** (độ trễ < 2ms cho kéo chuột Orbit/Gizmo) kèm REST fallback `/ue5/live/command`.

#### [NEW] `WebFE/src/components/Ue5LiveViewport.tsx` (thay thế `ThreeVfxViewport.tsx`)
- Hiển thị thẻ `<video>` WebRTC full container cùng badge trạng thái (`UE5 Live • 60fps • WebRTC Connected` / `Đang khởi động UE5 Runtime...`).
- Bắt sự kiện pointer trên vùng `<video>`:
  - Kéo chuột phải / Alt+trái hoặc kéo trái khi chọn Orbit -> gửi delta Orbit/Pan/Zoom sang UE5.
  - Click / kéo trái khi chọn Gizmo `W/E/R` -> gửi NDC `[x, y]` & trạng thái `pointerdown / pointermove / pointerup` cho UE5 xử lý Gizmo 3D thật.
  - Kéo thả thẻ VFX từ `SearchSidebar` thả vào viewport (`onDrop`) -> gửi vị trí sàn 3D cho UE5 spawn ngay tại chỗ thả.

#### [MODIFY] [SceneInspectorTab.tsx](file:///f:/Docs/VFX_Search_UE5/WebFE/src/components/SceneInspectorTab.tsx), [App.tsx](file:///f:/Docs/VFX_Search_UE5/WebFE/src/App.tsx), [types/vfx.ts](file:///f:/Docs/VFX_Search_UE5/WebFE/src/types/vfx.ts)
- Mở rộng `SceneVfxInstance` lưu thêm `userParams: NiagaraUserParamValue[]`.
- Thêm khối **Niagara User Parameters (Live UE5)** vào `SceneInspectorTab`: tự render slider (`Float`/`Int`), checkbox (`Bool`), 3 ô số (`Vector`/`Position`), bộ chọn màu (`LinearColor`) và nút `Reset Params` — thay đổi phản ánh tức thì trên luồng UE5!
- Giữ nguyên nút **Dual Compare** (gọi `setCompare`), **Playback Bar** (`Play/Pause/Restart/Seek/Speed/Stage/Grid/Theme/ResetCam`), **UE5 Ref**, và **Phân tích K**.

---

### Phần D — Script Khởi chạy `Start_WebVFX_Studio.bat`

#### [MODIFY] [Start_WebVFX_Studio.bat](file:///f:/Docs/VFX_Search_UE5/Start_WebVFX_Studio.bat)
- Tự động khởi chạy đủ 3 tiến trình:
  1. `SearchBE` (`0.0.0.0:8008` với `VFX_DATA_DIR=G:\VFX_Search_UE5_Data`)
  2. `UE5 VFXLiveStudio` (`"C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" "F:\Docs\VFX_Search_UE5\VFXSearchHost\VFXSearchHost.uproject" -game -RenderOffscreen -ResX=1280 -ResY=720 -AudioMixer -PixelStreamingEncoderCodec=H264 -AllowStdOutLogVerbosity -NoSplash -Unattended`)
  3. `WebFE Preview` (`0.0.0.0:4173`) và mở trình duyệt `http://localhost:4173/`.

---

## 5. Rủi ro & Yêu cầu Phần cứng cần lưu ý

> [!IMPORTANT]
> - **VRAM khi chạy đồng thời UE5 Live + SearchBE**: `UnrealEditor.exe -game -RenderOffscreen` tốn khoảng ~1.5–3 GB VRAM để render VFX real-time, cộng thêm `qwen3-embedding:4b` trong Ollama (~2.5 GB khi tìm kiếm text). Khi không chạy capture batch/Gemma4 12B, card RTX 8–12GB chạy cả hai rất thoải mái; nếu máy yếu có thể bật flag giới hạn độ phân giải stream `-ResX=960 -ResY=540` hoặc `-PixelStreamingWebRTCMaxFps=30`.
> - **Bảo lưu dữ liệu GĐ7–8**: Toàn bộ `371` VFX trên `G:\VFX_Search_UE5_Data` (`database.niagara.json`, `NiagaraK/`, `Previews/`, `Frames/`) vẫn được giữ nguyên vẹn cho tìm kiếm S+K, `UE5 Ref` và `Phân tích K`.

---

## 6. Kế hoạch Kiểm chứng (Verification Plan)

### Kiểm thử Tự động (Automated)
1. **Build UE 5.8 (`-NoUBA`)**:
   ```powershell
   & "C:\Program Files\Epic Games\UE_5.8\Engine\Build\BatchFiles\Build.bat" VFXSearchHostEditor Win64 Development -Project="f:\Docs\VFX_Search_UE5\VFXSearchHost\VFXSearchHost.uproject" -NoUBA -WaitMutex -FromMsBuild
   ```
   Yêu cầu: `exit code 0`, 0 lỗi compile module `VFXSearchHost` & `PixelStreaming2`.
2. **Smoke Test Headless UE5 Live Process**:
   Chạy `UnrealEditor.exe VFXSearchHost.uproject -game -RenderOffscreen ...` và kiểm tra:
   - `http://127.0.0.1:8009/live/health` trả `200 OK`.
   - `ws://127.0.0.1:8089` (Signalling) chấp nhận kết nối WebSocket.
   - `POST /live/command` spawn `NS_Fire` & `NS_Linear_Wipe_Money_Coins_Static_01_Random` thành công và trả về danh sách `userParams`.
3. **SearchBE Unit Tests & WebFE Build**:
   ```powershell
   Set-Location "f:\Docs\VFX_Search_UE5\SearchBE"; & "f:\Docs\VFX_Search_UE5\.venv\Scripts\python.exe" -m unittest discover -s tests -v
   Set-Location "f:\Docs\VFX_Search_UE5\WebFE"; npm run build
   ```

### Kiểm thử E2E bằng Chrome DevTools (`http://localhost:4173/`)
1. Xác nhận `<video>` WebRTC kết nối thành công (`video.readyState >= 2`, `videoWidth > 0`, `0` console error, `0` failed network request).
2. Kiểm tra trực quan từng nhóm trước đây không thể giống 100% ở Three.js:
   - **`FlowerVFXFree` (`NS_ethereal_blossoms_gildedbloom`)**: hiển thị đầy đủ bông hoa Nanite >2 triệu poly + cánh hoa phát sáng y hệt UE5.
   - **`Vefects` Distortion/Wipe (`NS_Linear_Wipe_Money_Coins_Static_01_Random`, `NS_Blood_Splat_01_Floor`, `NS_Rainbow_Lens_Flare_09_Infinite`, `NS_Bubbles_Sphere_Surface_01`)**: khớp **100%** với `UE5 Ref` (kể cả refraction & material graph!).
   - **`NS_Laser_01` (`Ribbon`) & `NS_Fire` (`Fluid/Smoke/Light`)**: đầy đủ ACES Bloom, EOO smoke & dynamic lights trên `Demo Stage`.
3. Kiểm thử tương tác live:
   - Xoay Orbit Camera, đổi Presets (`Persp/Front/Top/Side`), kéo Gizmo `W/E/R` trực tiếp trên `<video>` -> số liệu `Location/Rotation/Scale` ở Inspector đồng bộ theo.
   - Chỉnh **Niagara User Parameters thật** (đổi `Color`, `Radius`, `SpawnRate` ở effect hỗ trợ như `NS_Marker_Location` hoặc `ToonAbilityVFX`) -> hình ảnh trong `<video>` đổi ngay lập tức.
   - Bật **Dual Compare**, Undo/Redo, Export/Import JSON, và kiểm tra Responsive trên Mobile (`390x844`).
