# Walkthrough Giai đoạn 6: Multi-VFX 3D Scene Studio (`WebFE`)

Giai đoạn 6 nâng cấp `WebFE` từ trình xem đơn lẻ thành **Multi-VFX 3D Scene Studio**, cho phép ghép nhiều hiệu ứng Niagara vào chung một không gian 3D Three.js, chỉnh sửa vị trí/xoay/scale trực tiếp bằng Gizmo hoặc số liệu, tùy biến màu/độ sáng/tốc độ/delay riêng cho từng instance, hoàn tác nhiều bước và lưu/nạp lại toàn bộ Scene.

## Các thay đổi chính

1. **Quản lý Scene State, Lịch sử & Lưu trữ (`WebFE/src/types/vfx.ts`, `WebFE/src/hooks/useSceneHistory.ts`)**
   - Định nghĩa kiểu dữ liệu Scene mới: `SceneVfxInstance`, `ScenePresetFile`, `EffectBundle`, `GizmoMode` (`translate | rotate | scale | off`), `CameraPreset` (`persp | front | top | side`).
   - Hook `useSceneHistory`:
     - Hỗ trợ **Undo / Redo** (`Ctrl+Z` / `Ctrl+Y`, lưu tối đa `MAX_HISTORY = 40` trạng thái).
     - Tách luồng `beginDragCheckpoint` / `endDragCheckpoint` để kéo slider hoặc kéo Gizmo mượt mà nhưng gom thành 1 bước Undo duy nhất.
     - Tự động lưu Scene vào `localStorage` (`vfx_studio_scene_v1`) và hỗ trợ `parseScenePresetJson` cho Export/Import file `.json`.

2. **Three.js Multi-VFX Viewport (`WebFE/src/components/ThreeVfxViewport.tsx`)**
   - Quản lý đồng thời nhiều `THREE.Group` trong cùng một `THREE.Scene`, tái sử dụng bundle cache để tránh fetch/parse lặp lại khi nhân bản hoặc spawn nhiều bản sao.
   - Tích hợp `TransformControls` (`scene.add(tControls.getHelper())`) với các phím tắt **`W`** (Move), **`E`** (Rotate), **`R`** (Scale), và nút **Tắt Gizmo**; khi kéo Gizmo sẽ tự tạm khóa `OrbitControls` và cập nhật đồng bộ ngược về Inspector.
   - Hỗ trợ chọn instance trực tiếp bằng raycast click trên viewport và **kéo-thả** card hiệu ứng từ Sidebar vào sàn `y = 0` (`application/x-vfx-effect-id`).
   - Shader hạt hỗ trợ `uTint` (`colorHex`) và `uEmissiveBoost` (`emissiveBoost`) riêng từng instance, kèm tính toán thời gian cục bộ theo `speed` và `delaySeconds`.
   - Bổ sung thanh **Camera Presets** (`persp`, `front`, `top`, `side`), **Focus** tự động căn góc vào instance đang chọn, và nút **Auto-Orbit** (`Orbit`).

3. **Scene Inspector & 3-Tab Right Panel (`WebFE/src/components/SceneInspectorTab.tsx`, `ReferencePreviewPanel.tsx`, `SearchSidebar.tsx`, `App.tsx`)**
   - Thanh bên trái (`SearchSidebar`): mỗi card hiệu ứng có thể kéo thả trực tiếp vào sàn 3D và có nút `+ Spawn` + `So sánh` gọn ở hàng dưới để không cắt ngắn tên hiệu ứng.
   - Panel bên phải chuyển thành **3 tab**:
     - `Scene & Controls`: Thanh công cụ 1 dòng (`Undo`, `Redo`, `Export`, `Import`, `Clear`), danh sách `SCENE OUTLINER` (ẩn/hiện, Focus, Duplicate, Delete), chỉnh số/slider **Location / Rotation / Scale / Uniform Size**, **Tint Color**, **Emissive Boost**, **Instance Speed**, **Start Delay**, và ẩn/hiện từng Emitter bên trong hiệu ứng.
     - `UE5 Ref`: Ảnh render đa góc `V0`–`V7`, danh sách emitters & mô tả VLM.
     - `Phân tích K`: Biểu đồ chuỗi hành vi `K`, vận tốc trụ `[r, z, θ]` và gợi ý tái dựng trong UE5 Niagara.
   - Tương thích đầy đủ với chế độ **Dual Compare** (so sánh song song hai hiệu ứng, thanh công cụ 3D Viewport tự dàn hàng không đè chữ) và giao diện **Mobile** (`Tìm kiếm`, `3D Scene`, `Scene & K`).

## Kết quả kiểm thử

- **Build Production (`WebFE`)**: `tsc -b && vite build` PASS (0 lỗi TypeScript, build hoàn tất trong `2.81s`).
- **Backend Unit Tests (`SearchBE/tests`)**: `unittest discover` PASS **4/4** test cases trong `0.991s`.
- **Kiểm thử E2E bằng Chrome DevTools (`http://localhost:4173/`)**:
  - Desktop (`1280x800`) & Mobile (`390x844`) đều PASS toàn bộ luồng: tải 45 hiệu ứng mặc định, `+ Spawn` 3 VFX cùng lúc (`NS_FireworkBurst #1`, `NS_Fire #1`, `NS_Explosion #1`), Gizmo `W/E/R/Off`, Camera Presets `persp/front/top/side`, `Orbit`, chỉnh `Location`/`Uniform Size`/`Emissive Boost`/`Speed`/`Start Delay`/ẩn emitter, `Undo`/`Redo`, `Export` JSON, reload trang khôi phục nguyên trạng thái từ `localStorage`, chuyển tab `UE5 Ref` & `Phân tích K`, và bật/tắt `Dual Compare`.
  - **0** console errors, **0** console warnings, **0** HTTP 4xx/5xx errors.
