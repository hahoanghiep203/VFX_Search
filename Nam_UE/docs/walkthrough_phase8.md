# Walkthrough Giai đoạn 8: High-Fidelity Web 3D Renderer & Adaptive UE5 Demo Stage

Giai đoạn 8 hoàn thành toàn bộ kế hoạch trong [plan_phase8_high_fidelity_3d.md](./plan_phase8_high_fidelity_3d.md), nâng cấp đồng bộ **UE 5.8 C++ Plugin (`VFXSearchEditor`)**, **`SearchBE`** và **`WebFE` (Three.js)** để tái tạo trung thực hình khối `Mesh` 3D, dải tia `Ribbon`, `Material` Texture + `SubUV`, `PointLight` thực, xấp xỉ khúc xạ (`Distortion`), và **Demo Stage** (Sàn PBR + Khối cầu + Bệ trụ + Tường Caro) trên cả Web lẫn UE5 Capture.

## Các nâng cấp đã thực hiện

1. **UE 5.8 C++ Asset Exporter & `SimCache3D v2` (`VFXSearchEditor`)**
   - [VFXAssetExporter.h](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/Extraction/VFXAssetExporter.h) & [VFXAssetExporter.cpp](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/Extraction/VFXAssetExporter.cpp):
     - `ExportStaticMesh`: xuất LOD `UStaticMesh` (<= 4,000 tris) sang mét (UE Z-up), deduplicate theo hash 12 ký tự vào `G:\VFX_Search_UE5_Data\Meshes\<id>.mesh.json`. *(Các Nanite/high-poly mesh > 20,000 tris như hoa `SM_EtherealBlossoms` tự động skip an toàn để tránh phình payload).*
     - `ExportMaterial`: trích xuất `BlendMode`, `TwoSided`, cờ `IsDistortion` (`MP_Refraction`), `Tint`, `EmissiveScale` và representative texture (`<= 512px`) ra `G:\VFX_Search_UE5_Data\Materials\<id>.mat.json` + `<id>.png`.
   - [NiagaraTelemetryExtractor.h](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/Extraction/NiagaraTelemetryExtractor.h) & [NiagaraTelemetryExtractor.cpp](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/Extraction/NiagaraTelemetryExtractor.cpp):
     - Đọc thêm `MeshOrientation` (`ReadQuatAttribute`), `Scale` 3D, `SpriteRotation`, `SubImageIndex`, `RibbonWidth`, `RibbonLinkOrder`, `RibbonID`.
     - Nâng cấp xuất `SimCache3D` chuẩn **`2.0-sim3d`** (tương thích ngược với v1 `particles`) và thêm `NeedsDemoStage(UNiagaraSystem*)`.
   - [NiagaraMultiViewCapture.h](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/Capture/NiagaraMultiViewCapture.h), [NiagaraMultiViewCapture.cpp](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/Capture/NiagaraMultiViewCapture.cpp), [VFXBatchCaptureSubsystem.cpp](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/Capture/VFXBatchCaptureSubsystem.cpp), [VFXCaptureCommandlet.cpp](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/Capture/VFXCaptureCommandlet.cpp):
     - Thêm `SetStageMode(bool)` (Sàn `/Engine/BasicShapes/Plane` + Cầu `/Engine/BasicShapes/Sphere` với `WorldGridMaterial`) cho nhóm hiệu ứng Distortion/Surface/Light-only/Floor, cùng hai cờ commandlet `-UpgradeV2` và `-StageOnly`.

2. **Chuyển đổi Dữ liệu `G:\VFX_Search_UE5_Data` & Selective AI Re-Convert**
   - Chạy `-SimCache3DOnly -UpgradeV2`: nâng cấp **`371/371`** file `SimCache3D` sang `"2.0-sim3d"` (`205` hiệu ứng có `meshAssetId`, `371` có `materialAssetId`, `22` có `ribbonOrder`, `18` có `isDistortion`), xuất **`202` Mesh JSON**, **`840` Material JSON** và **`804` PNG texture** dùng chung.
   - Chạy `-StageOnly` (kèm lượt `/Game/Vefects -StageOnly`) + convert AI 2-Pass chọn lọc (`--resume-existing`): re-capture & tái sinh mô tả + vector `2560`-dim cho **`101`** hiệu ứng cần Demo Stage.

3. **`SearchBE` & `WebFE` Three.js High-Fidelity Renderer**
   - [search_server.py](file:///f:/Docs/VFX_Search_UE5/SearchBE/search_server.py): bổ sung `has_mesh_renderers`, `has_ribbon_renderers`, `has_light_renderers`, `needs_demo_stage` ở `/effect/<id>` và `Cache-Control: public, max-age=604800` cho `/vfxdata/Meshes/` & `/vfxdata/Materials/`.
   - [highFidelityEmitters.ts](file:///f:/Docs/VFX_Search_UE5/WebFE/src/three/highFidelityEmitters.ts), [ThreeVfxViewport.tsx](file:///f:/Docs/VFX_Search_UE5/WebFE/src/components/ThreeVfxViewport.tsx), [PlaybackControlsBar.tsx](file:///f:/Docs/VFX_Search_UE5/WebFE/src/components/PlaybackControlsBar.tsx), [App.tsx](file:///f:/Docs/VFX_Search_UE5/WebFE/src/App.tsx), [vfxApi.ts](file:///f:/Docs/VFX_Search_UE5/WebFE/src/api/vfxApi.ts), [vfx.ts](file:///f:/Docs/VFX_Search_UE5/WebFE/src/types/vfx.ts):
     - Dựng `THREE.InstancedMesh` cho emitter `Mesh` (hỗ trợ quaternion + scale 3D + `MeshPhysicalMaterial` transmission khi `isDistortion`).
     - Dựng `BufferGeometry` dải băng billboard động cho `Ribbon`.
     - Nâng cấp shader Sprite hỗ trợ `aRotation`, `aSubImage`, texture `uMap` và `uAlphaFromLuma`.
     - Bổ sung `THREE.PointLight` cho emitter `Light` và nút **`Stage`** (`Stage: Tắt` / `Stage: Sàn + Cầu` / `Stage: Caro`, tự động bật khi `needs_demo_stage === true`).

## Kết quả Kiểm thử & Benchmark

- **UE 5.8.4 C++ Build (`-NoUBA`)**: PASS (`13/13` actions, `exit code 0`, sinh `UnrealEditor-VFXSearchEditor.dll`).
- **SearchBE Unit Tests (`SearchBE/tests`)**: `unittest discover` PASS **4/4** (`1.842s`, bao gồm assertion mới cho `/effect/<id>` capability flags và `/vfxdata/Meshes/` + `/vfxdata/Materials/`).
- **WebFE Production Build**: `tsc -b && vite build` PASS (`dist/assets/three-*.js` + `dist/sw.js`).
- **Chrome DevTools E2E (`http://localhost:4173/`, Desktop `1280x800` & Mobile `390x844`) — PASS (`0` console errors/warnings, tất cả HTTP `200`)**:
  - `NS_Linear_Wipe_Money_Coins_Static_01_Random`: tải `mesh` (60 tris) + `mat` + PNG `200 OK`, render đúng đồng xu 3D vàng thay vì chấm trắng, tự bật `Stage: Caro`.
  - `NS_Blood_Splat_01_Floor`: tải `T_VFX_Splat_Radial_01` PNG `200 OK`, render đúng họa tiết vệt máu trên `Stage: Caro` + Sàn Caro ở `UE5 Ref`.
  - `NS_Rainbow_Lens_Flare_09_Infinite`: tải `T_VFX_Rainbow_Lens_Flare_09` PNG `200 OK`, render quầng tia cầu vồng thay vì đốm trắng.
  - `NS_Bubbles_Sphere_Surface_01`: tải `SM_VFX_Sphere_Low_01` (960 tris) + `Stage: Caro`, hiện rõ các khối cầu bọt nổi trên bề mặt mẫu.
  - `NS_Laser_01` (`Ribbon`): dựng liền dải tia laser hồng-có-họa-tiết nối từ `[0,0,0]` tới `[2,0,0]` thay vì 2 chấm rời.
  - Cycle nút `Stage` (`Tắt` -> `Sàn + Cầu` -> `Caro`) và giao diện Mobile `390x844` đều hoạt động sạch.
- **S+K Retrieval Benchmark Sau Nâng Cấp ([benchmark_k_menu_371_v2_report.md](file:///G:/VFX_Search_UE5_Data/Database/benchmark_k_menu_371_v2_report.md), `371` VFX × `5` chế độ = `1,855` truy vấn)**:

| Suite | Mode | wS | wK | Strict @1 | Strict @3 | MRR@5 | Avg search (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Full-371-By-SDescription | `s_only` | 1.0 | 0.0 | **0.965** (+0.030) | **0.981** | **0.972** | 0.0614 |
| Full-371-By-SDescription | `k_only` | 0.0 | 1.0 | **0.970** (+0.013) | **1.000** | **0.985** | 0.1819 |
| Full-371-By-SDescription | `s_plus_k` | 0.7 | 0.3 | 0.984 | 0.989 | 0.987 | 0.2497 |
| Full-371-By-SDescription | `s_plus_k` | 0.5 | 0.5 | 0.992 | 0.997 | 0.995 | 0.2459 |
| Full-371-By-SDescription | **`s_plus_k`** | **0.3** | **0.7** | **0.995** | **1.000** | **0.997** | **0.2296** |

## Bản vá tinh chỉnh (Camera Framing, Bỏ Cầu thừa & Khử Chói Translucent)

Sau lượt kiểm tra thực tế trên UI, đã triển khai thêm 4 cải tiến và re-capture sạch theo từng pack (`371/371` khớp `NiagaraK`/`SimCache3D`/`Previews`/`Frames`, `0` lỗi):
1. **Framing `UE5 Ref` chính xác hơn (`NiagaraMultiViewCapture.cpp`)**: Tính `EstimateMaxBounds` bằng khoảng phân vị **P3–P96** trực tiếp từ tọa độ hạt thật trong `UNiagaraSimCache` + bán kính sprite/mesh và đặt khoảng cách theo bán kính đường chéo (`FMath::Clamp(DiagRadius / sin(HalfFov), 150, 920)` cm) — khắc phục các ca bị cam quá xa (`NS_EmberFireball`, `NS_Dream_Starfall`) hoặc bị cắt góc.
2. **Loại bỏ khối cầu thừa (`NiagaraMultiViewCapture.cpp` & `NiagaraTelemetryExtractor.cpp`)**: Xóa hoàn toàn `StageSphereComp` khỏi scene capture UE5; thu hẹp `NeedsDemoStage` & `needs_demo_stage` chỉ bật sàn caro (scale động `6..24x`) cho đúng nhóm `Distortion`, `Light`-only, `Opaque`/`Masked` không emissive hoàn toàn, và hiệu ứng bề mặt/sàn (`NS_Fire`/`NS_Explosion`/`NS_EmberFireball` chuyển về `needs_demo_stage = false`).
3. **Khử chói `Additive` giả (`ThreeVfxViewport.tsx` & `highFidelityEmitters.ts`)**: Sửa lỗi ép **`1,048` emitter `Translucent` / `AlphaComposite` / `Masked`** thành `AdditiveBlending` — chuyển về `NormalBlending` chuẩn, đồng thời tắt white hot-spot core và giảm boost emissive cho hạt không phải `Additive`.
4. **Loại bỏ texture `Noise` / `Ramp` / `LUT` (`VFXAssetExporter.cpp`)**: Bỏ chọn các texture nhiễu tuần hoàn khi trích xuất `Materials/` (`0` material còn dùng texture Noise/Hermite/Ramp/LUT) và bo mềm viền cho texture luma để hết viền vuông trên Sprite.
