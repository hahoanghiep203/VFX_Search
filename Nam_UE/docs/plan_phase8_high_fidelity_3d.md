# Kế hoạch Giai đoạn 8: High-Fidelity Web 3D Renderer & Adaptive UE5 Demo Stage

> **Mục tiêu**: Nâng cấp đồng bộ **UE 5.8 C++ Exporter**, **SearchBE** và **WebFE (Three.js)** để tái tạo trung thực hình khối 3D (`Mesh`), dải tia (`Ribbon`), họa tiết/lật khung (`Material` & `SubUV`), ánh sáng thực (`PointLight`), hiệu ứng bóp méo/khúc xạ (`Distortion`), kèm **Demo Stage (vật thể mẫu + tường/sàn caro)** cả trên Web 3D Viewer lẫn khi UE5 capture nhóm hiệu ứng Vefects/Surface/Distortion.

---

## 1. Bối cảnh & Chẩn đoán kỹ thuật (Đã kiểm chứng qua Chrome DevTools & C++)

Trên tập **371 hiệu ứng (24 packs)** hiện tại, kết quả kiểm tra trực tiếp bằng Chrome DevTools (`http://localhost:4173/`) và thống kê `NiagaraK` / `SimCache3D` cho thấy **4 nguyên nhân** khiến nhiều hiệu ứng trong cảnh 3D khác xa ảnh `UE5 Ref`:

1. **Sprite thiếu Texture / Material / SubUV (`FRAGMENT_SHADER` chỉ vẽ chấm tròn)**:
   - `SimCache3D` (`1.0-sim3d`) hiện chỉ xuất `[x, y, z, r, g, b, a, size]` per-particle.
   - Hệ quả: `NS_Blood_Splat_01_Floor` biến thành `1` chấm tròn trắng `[255,255,255]` thay vì vũng máu đỏ; `NS_Rainbow_Lens_Flare_09_Infinite` biến thành `1` cục trắng phập phồng; `NS_Anime_Star_03_Bunch_Loop` mất hình ngôi sao.
2. **Thiếu 3D Mesh Geometry (`567` emitter có `rendererTypes: ["Mesh"]`)**:
   - C++ mới chỉ xuất nhãn `"Mesh"` trong metadata mà chưa export hình khối `UStaticMesh` hay quaternion xoay `MeshOrientation`.
   - Hệ quả: `FlowerVFXFree` (`NS_ethereal_blossoms_gildedbloom` — emitter `Anchor`) mất bông hoa 3D ở gốc, chỉ còn 1 chấm trắng; `NS_Linear_Wipe_Money_Coins_Static_01_Random` (`Money`) biến đồng xu 3D thành 1 quả cầu phát sáng trắng.
3. **Thiếu Ribbon Geometry (`54` emitter có `rendererTypes: ["Ribbon"]`)**:
   - Frontend vẽ điểm rời bằng `THREE.Points` thay vì nối các hạt thành dải băng.
   - Hệ quả: `NS_Laser_01` (`FreeStylizedLaserBeamVFX`) chỉ hiện 2 chấm hồng rời ở `[0,0,0]` và `[2,0,0]`, mất hẳn thân tia laser nối ở giữa.
4. **Hiệu ứng Bóp méo / Chiếu sáng / Bám bề mặt (`Vefects` & `190` emitter `Light`) thiếu Vật thể mẫu & Môi trường**:
   - Cả `FPreviewScene` khi capture UE5 lẫn Three.js viewport hiện đều là nền đen/tối trống trơn, không có `THREE.PointLight`, không có Distortion/Refraction pass, và không có vật thể mẫu (sàn caro / tượng / khối cầu PBR) để ánh sáng, bóng đổ hay biến dạng khúc xạ hiện lên (ví dụ `NS_Bubbles_Sphere_Surface_01` gần như tối đen ở cả UE5 Ref lẫn 3D View).

---

## 2. Quyết định Thiết kế đã chốt (từ `/grill-me`)

1. **Phạm vi "Hướng 2" đầy đủ**:
   - Export hình khối **`Mesh` 3D** (`UStaticMesh` LOD0 rút gọn theo hash dùng chung) + **`MeshOrientation` (Quaternion)** + **3D Scale**.
   - Bake **`Material` Texture** (BaseColor/Emissive/Alpha/OpacityMask & cờ Distortion/Refraction) + thông số **SubUV (`SubImageSize` + `SubImageIndex`)** + **`SpriteRotation`**.
   - Xuất dữ liệu **`Ribbon`** (`RibbonID`, `RibbonLinkOrder`, `RibbonWidth`) -> dựng dải băng `THREE.Mesh` nối liền.
   - Hỗ trợ **`THREE.PointLight` thực tế** cho 190 `Light` emitters + **Shader Distortion xấp xỉ** trên Three.js cho nhóm `Distortion`/`Refraction`.
2. **Adaptive Demo Stage (Vật thể mẫu thông minh)**:
   - **WebFE**: Có nút bật/tắt **Demo Stage** (Sàn PBR nhận sáng + Tường caro sau lưng + Khối cầu/Trụ/Tượng mẫu), tự động gợi ý bật khi chọn VFX thuộc nhóm `Distortion`, `Surface`, `Light-only`, hoặc `Bubbles`.
   - **UE5 Capture**: Giữ nền tối mặc định cho hiệu ứng phát sáng (`Additive` lửa/phép/tia sét); **tự động bật Sàn/Tường Caro & Vật cầu PBR mẫu** trong `FPreviewScene` khi system có material khúc xạ/distortion, sampler bề mặt (`Mesh_Surface`/`Sphere_Surface`), `Opaque`/`Masked` tối, hoặc chỉ có `Light`.
3. **Chiến lược cập nhật dữ liệu trên `G:\VFX_Search_UE5_Data`**:
   - Chạy pass nhanh **`-SimCache3DOnly`** (~vài phút cho cả 371 hiệu ứng) để nâng cấp `SimCache3D` lên `2.0-sim3d` + xuất `Meshes/` & `Materials/` dùng chung theo hash (không động vào `Frames/` hay `S.description`).
   - Chỉ **Re-capture có chọn lọc + Convert AI (`--resume-existing`)** cho nhóm cần Demo Stage (Distortion / Refraction / Surface / 14 mẫu thumbnail tối).

---

## 3. Kiến trúc tổng thể Schema & Pipeline

```mermaid
flowchart LR
    UE["UE 5.8 VFXSearchEditor C++"] -->|"SimCache3D v2 (.sim3d.json)"| DATA["G:\VFX_Search_UE5_Data"]
    UE -->|"Shared LOD0 Mesh (.mesh.json)"| MESH["G:\VFX_Search_UE5_Data\Meshes\hash.mesh.json"]
    UE -->|"Baked Material PNG + Meta"| MAT["G:\VFX_Search_UE5_Data\Materials\hash_*.png"]
    DATA --> BE["SearchBE (:8008) /vfxdata/*"]
    MESH --> BE
    MAT --> BE
    BE --> FE["WebFE Three.js Viewport"]
    FE --> M["InstancedMesh (Mesh + Quat + Scale3D)"]
    FE --> R["Dynamic Ribbon BufferGeometry Strip"]
    FE --> S["Textured SubUV Sprite Shader + Rot"]
    FE --> L["THREE.PointLight Pool + Demo Stage PBR"]
    FE --> D["Screen-space Refraction / Distortion Pass"]
```

### Quy ước `SimCache3D v2` (`schemaVersion: "2.0-sim3d"`) — Tương thích ngược hoàn toàn với `1.0-sim3d`
- Các trường cấp `emitter` bổ sung:
  - `meshAssetId`: `string | null` (trỏ tới `/vfxdata/Meshes/<hash>.mesh.json`, xuất 1 lần duy nhất cho mỗi `UStaticMesh`)
  - `materialAssetId`: `string | null` (trỏ tới `/vfxdata/Materials/<hash>.mat.json`, chứa URL ảnh PNG `albedo` / `emissive` / `alpha`, `blendMode`, `twoSided`, `isDistortion`, `subImageSize: [cols, rows]`)
  - `particleStride`: `int` (8 cho bản cũ v1 `[x,y,z,r,g,b,a,size]`; v2 dùng thêm các mảng phụ theo loại renderer để không phình dung lượng với Sprite thường!)
- Thay vì ép nhét 16 float vào mọi frame, dùng các trường tùy chọn theo `rendererTypes`:
  - **`particles`**: giữ nguyên format v1 `[x, y, z, r, g, b, a, sizeM, ...]` (`8 * count`) để fallback tức thì.
  - **`orientations`** *(chỉ có nếu `Mesh`)*: `[qx, qy, qz, qw, ...]` (`4 * count`) đọc từ `MeshOrientation` (đã chuyển đổi trục UE5 -> Three.js hoặc giữ UE5 Z-up chuẩn hóa như `PosMeters`).
  - **`scales3d`** *(chỉ có nếu `Mesh` có scale không đồng nhất)*: `[sx, sy, sz, ...]` (`3 * count`).
  - **`rotations`** *(chỉ có nếu `Sprite` có xoay)*: `[angleDeg, ...]` (`1 * count`).
  - **`subImages`** *(chỉ có nếu `SubImageSize > [1,1]`)*: `[subIndex, ...]` (`1 * count`).
  - **`ribbonOrder`** *(chỉ có nếu `Ribbon`)*: `[ribbonId, linkOrder, widthM, ...]` (`3 * count`).

---

## 4. Thay đổi chi tiết theo từng thành phần

### Phần A — UE 5.8 C++ Plugin (`VFXSearchEditor`)

#### [MODIFY] `VFXSearchEditor.Build.cs` & `Public/VFXSearchTypes.h`
- Kiểm tra giữ nguyên `RenderCore`, `RHI`, `ImageWrapper`, `Niagara`, `NiagaraEditor`; thêm `"MeshDescription"` hoặc đọc trực tiếp `StaticMesh->GetRenderData()->LODResources[0]` (`PositionVertexBuffer`, `StaticMeshVertexBuffer`, `IndexBuffer`) — rất nhẹ, không cần plugin `GLTFExporter` ngoài.
- Cập nhật `FVFXNiagaraRendererSummary` trong `Public/VFXSearchTypes.h` và `VFXSearchSettings.h`:
  - Thêm `MeshAssetId`, `MaterialAssetId`, `bUsesDistortion`, `bNeedsDemoStage` (dò tự động từ `BlendMode`, Refraction pin trong `UMaterial`, `UNiagaraDataInterfaceStaticMesh`/`SkeletalMesh`, hoặc `Light`-only).
  - Thêm cờ `-UpgradeV2` / `-StageDistortion` cho `FVFXCaptureConfig` & `VFXCaptureCommandlet.cpp`.

#### [NEW] `Private/Extraction/VFXAssetExporter.h` & `Private/Extraction/VFXAssetExporter.cpp`
- **`ExportStaticMeshLOD0(UStaticMesh* Mesh, const FString& MeshesDir)`**:
  - Tính `MeshHash` từ `Mesh->GetPathName()` (8–12 ký tự MD5). Nếu `<MeshHash>.mesh.json` đã tồn tại -> bỏ qua (deduplicate tuyệt đối giữa 371 hiệu ứng!).
  - Đọc `LODResources[0]`: nếu vertex quá lớn (> 15,000 tris), ưu tiên lấy LOD thấp hơn (`LOD1`/`LOD2` sao cho `<= 4,000` triangles cho WebGL mượt 60fps!).
  - Đổi tọa độ sang mét `(X*0.01, Y*0.01, Z*0.01)` và xuất JSON gọn `{ positions: [...], normals: [...], uvs: [...], indices: [...], boundsMin, boundsMax }`.
- **`BakeMaterialTexture(UMaterialInterface* Mat, UTextureRenderTarget2D* SharedRT, const FString& MaterialsDir)`**:
  - Tính `MatHash` từ `Mat->GetPathName()` + các static switch/scalar parameter chính (vì `MaterialInstanceConstant` dùng chung parent material nhưng khác màu/texture!).
  - Kiểm tra có sử dụng Refraction (`Mat->GetMaterial()->IsPropertyActive(MP_Refraction)` hoặc có pin opacity distortion) -> đặt `bIsDistortion = true`.
  - Lấy **BaseColor / Emissive texture trực tiếp** nếu tìm thấy `TextureParameter` (nhanh, sắc nét, giữ nguyên SubUV flipbook sheet!), hoặc **Bake Material** lên `256x256` RenderTarget (`UKismetRenderingLibrary::DrawMaterialToRenderTarget` hoặc canvas `FCanvasTileItem` UI/Unlit proxy) -> xuất `<MatHash>.mat.json` + `<MatHash>_color.png` (RGBA: RGB = Emissive/Color tone-mapped, A = Opacity/Mask).
  - *Lưu ý kỹ thuật*: Một số Unlit Particle Material dùng `ParticleColor` node * `Texture`: khi bake không có ParticleColor (=0 hoặc trắng), cần kiểm tra hoặc truyền vertex color trắng (`FLinearColor::White`) trong `CanvasTileItem`, hoặc trích thẳng `UTexture2D*` có kích thước/tầm ảnh hưởng chính từ `Mat->GetUsedTextures(...)` nếu material có ParticleColor làm đen render target! Kế hoạch ưu tiên **kết hợp**: thử đọc Texture parameter (`BaseTexture`, `MainTex`, `Sprite`, `Flipbook`, `Emissive`, `Alpha`, `Mask`) + lấy Tint parameter (`Color`, `EmissiveColor`) trước; nếu Material là procedural thuần (không có Texture2D) mới bake via RT.

#### [MODIFY] `Private/Extraction/NiagaraTelemetryExtractor.h` & `.cpp`
- Trong `DiscoverEmitters`:
  - `UNiagaraMeshRendererProperties`: lấy `MeshRenderer->Meshes[0].Mesh` và `OverrideMaterials[0].ExplicitMat` (fallback `StaticMesh->GetMaterial(0)`), trích `SubImageSize`.
  - `UNiagaraSpriteRendererProperties`: lấy `Sprite->Material`, `Sprite->SubImageSize`.
  - `UNiagaraRibbonRendererProperties`: lấy `Ribbon->Material`.
- Trong `ExtractFromSimCache`:
  - Đọc thêm `SimCache->ReadQuatAttribute(MeshOrientations, "MeshOrientation", EmitterFName, true, FrameIdx)`.
  - Đọc thêm `SimCache->ReadVectorAttribute(Scales3D, "Scale", ...)` / `"Particles.Scale"`.
  - Đọc thêm `SimCache->ReadFloatAttribute(SpriteRotations, "SpriteRotation", ...)` & `SubImageIndex`.
  - Đọc thêm `SimCache->ReadFloatAttribute(RibbonWidths, "RibbonWidth", ...)`, `RibbonLinkOrder`, `ReadIntAttribute(RibbonIDs, "RibbonID", ...)`.
- `WriteSimCache3DJson`: nâng `schemaVersion` lên `"2.0-sim3d"` và ghi thêm `meshAssetId`, `materialAssetId`, `subImageSize`, kèm các mảng optional (`orientations`, `scales3d`, `rotations`, `subImages`, `ribbonOrder`).

#### [MODIFY] `Private/Capture/NiagaraMultiViewCapture.h` & `.cpp`
- Bổ sung chế độ **`SetStageMode(bool bEnableDemoStage)`**:
  - Khi `bEnableDemoStage == true`: spawn thêm 1 **StaticMesh Floor** (chất liệu Checkerboard sáng/xám PBR) + **1 Demo Sphere (bán kính ~0.55m) / Backdrop Wall** phía sau VFX trong `PreviewScene` trước khi `SceneCapture2D` chụp ảnh `Frames/`.
  - Tự động kích hoạt `SetStageMode(true)` cho các asset thuộc nhóm cần đối tượng để hiện hiệu ứng (`bNeedsDemoStage`: có Distortion/Refraction, `Surface` sampler, `Opaque`/`Masked` tối, hoặc `Light`-only).
  - Giữ `bEnableDemoStage == false` (nền tối sạch) cho các hiệu ứng phát sáng tự thân (`Fire`, `Magic`, `Explosion`, `Sparks`).

---

### Phần B — `SearchBE` Backend (`SearchBE/search_server.py`)

#### [MODIFY] `SearchBE/search_server.py`
- Route `/vfxdata/<subpath>` hiện tại phục vụ mọi file an toàn trong `VFX_DATA_DIR` (cần kiểm tra `_send_vfxdata_file` cho phép `.mesh.json`, `.mat.json`, `.png` và gán đúng MIME types `application/json`, `image/png` + `Cache-Control: public, max-age=604800` cho `Meshes/` & `Materials/` bất biến theo hash!).
- Trong `get_effect_detail(effect_id)`: trả thêm cờ `has_mesh_renderers`, `has_ribbon_renderers`, `has_light_renderers`, `needs_demo_stage` đọc từ `NiagaraK` để `WebFE` biết lúc nào nên gợi ý/bật Demo Stage.

---

### Phần C — `WebFE` Three.js High-Fidelity Studio (`WebFE/src/`)

#### [MODIFY] `WebFE/src/types/vfx.ts` & `WebFE/src/api/vfxApi.ts`
- Mở rộng `SimCache3DEmitter` hỗ trợ trường tùy chọn `meshAssetId?`, `materialAssetId?`, `subImageSize?: [number, number]`, và các mảng trong `SimCache3DFrame` (`orientations?`, `scales3d?`, `rotations?`, `subImages?`, `ribbonOrder?`).
- Định nghĩa `MeshAssetData`, `MaterialAssetData`, `fetchMeshAsset(meshAssetId)`, `fetchMaterialAsset(materialAssetId)` kèm **in-memory LRU/Map cache** (tránh fetch lặp lại cho 567 Mesh emitters dùng chung vài chục `StaticMesh`).

#### [MODIFY] `WebFE/src/components/ThreeVfxViewport.tsx` (lõi nâng cấp đồ họa)
1. **Mesh Emitter Renderer (`THREE.InstancedMesh`)**:
   - Khi `emitter.meshAssetId` tồn tại: dựng `THREE.BufferGeometry` từ vertices/normals/uvs/indices của `.mesh.json` (chuyển trục UE5 `[x, y, z] -> [x, z, -y]`, xử lý đúng winding order hoặc `DoubleSide` khi cần).
   - Mỗi frame cập nhật ma trận từng instance (`Matrix4.compose(pos, quat_ueToThree, scale3d)`) và màu `setColorAt(i, col)`! Áp dụng Material Texture nếu có `materialAssetId`.
2. **Ribbon Emitter Renderer (`THREE.Mesh` dynamic ribbon strip)**:
   - Khi `emitter.rendererTypes.includes('Ribbon')`: gom hạt theo `ribbonId`, sắp xếp theo `ribbonLinkOrder`, sinh dải tam giác billboard hướng camera (hoặc cross-section 2 cạnh vuông góc) với bề rộng `ribbonWidth`, vertex color & UV `(u = t_along_ribbon, v = 0..1)` kết hợp Texture từ `MaterialAsset`.
3. **Textured & Rotated SubUV Sprite Shader**:
   - Nâng cấp `VERTEX_SHADER` & `FRAGMENT_SHADER` của `THREE.Points` (hoặc chuyển sang `THREE.InstancedBufferGeometry` quad 4 đỉnh cho phép **xoay `aRotation` + cắt ô `SubUV` chính xác theo từng hạt**!):
     - Nếu `materialAsset` có ảnh PNG: sample texture tại `(uv + tileOffset) / subImageSize` nhân `vColor * uTint * uEmissiveBoost`.
     - Nếu không có texture: fallback về soft radial glow như cũ.
4. **Real `THREE.PointLight` Pool (`Light` emitters)**:
   - Quản lý tối đa 4 `THREE.PointLight` tái sử dụng cho Scene; mỗi emitter có `rendererTypes.includes('Light')` lấy màu + intensity + vị trí từ `SimCache3D` (kích hoạt chiếu sáng lên sàn PBR và Demo Stage).
5. **Demo Stage / Sample Reference Objects (`SceneInspectorTab` / Toolbar)**:
   - Thêm nút **Stage** (Bật/Tắt Demo Stage) ngay cạnh `Grid` & `K-Overlay`:
     - Sàn `MeshStandardMaterial` (nhận bóng & ánh sáng `PointLight`) + Tường hậu cảnh họa tiết Caro tinh tế + Khối cầu PBR/Gương & Bệ trụ mẫu ở tâm (`y = 0.8m`) có thể chọn chế độ (`Không / Sàn + Cầu PBR / Tường Caro Khúc Xạ`).
6. **Approximate Distortion / Refraction Material Pass**:
   - Với emitter có `isDistortion: true`: gắn `MeshPhysicalMaterial` (`transmission` / `ior` / `thickness` + normal perturbation từ texture) hoặc screen-space grab pass lên hình học/hạt của emitter để làm méo hình tường caro / demo object phía sau!

---

## 5. Kế hoạch Thực thi & Kiểm chứng (Verification Plan)

### Bước 1 — Code UE 5.8 C++ & Build
- Chỉnh sửa C++ plugin, biên dịch bằng UnrealBuildTool:
  ```powershell
  & "C:\Program Files\Epic Games\UE_5.8\Engine\Build\BatchFiles\Build.bat" VFXSearchHostEditor Win64 Development -Project="f:\Docs\VFX_Search_UE5\VFXSearchHost\VFXSearchHost.uproject" -NoUBA -WaitMutex -FromMsBuild
  ```
- Yêu cầu: `exit code 0`, 0 lỗi compile.

### Bước 2 — Chạy Export `SimCache3D v2` & Selective Stage Capture
1. Chạy `-SimCache3DOnly -UpgradeV2` trên `/Game` cho toàn bộ 371 hiệu ứng (kiểm tra số file sinh ra trong `G:\VFX_Search_UE5_Data\Meshes\` và `Materials\`).
2. Chạy selective Stage Re-capture trên các pack/hiệu ứng có cờ `bNeedsDemoStage` (`Vefects/Bubbles_VFX`, `Vefects/VFX_Linear_Wipe`, `Distortion`, `Light`-only, và 14 mẫu thumbnail tối) -> kiểm tra `Frames/` mới không bị đen toàn bộ -> chạy `SearchBE/main.py convert --provider ollama --model gemma4:12b --exclude-name-hint --resume-existing` chỉ cho các hiệu ứng vừa re-capture.

### Bước 3 — Kiểm thử Backend (`SearchBE`) & Retrieval Benchmark Regression
- Chạy unit tests:
  ```powershell
  Set-Location "f:\Docs\VFX_Search_UE5\SearchBE"
  & "f:\Docs\VFX_Search_UE5\.venv\Scripts\python.exe" -m unittest discover -s tests -v
  ```
- Bổ sung unit test mới kiểm tra phục vụ `/vfxdata/Meshes/*`, `/vfxdata/Materials/*` với MIME type chuẩn và trường capability flags ở `/effect/<id>`.
- Chạy `benchmark-k-menu` xác nhận độ chính xác tìm kiếm không suy giảm (giữ `Strict@1 >= 0.99`, `Strict@3 = 1.000` ở `S30/K70`) hoặc cải thiện sau khi sửa 14 mẫu thumbnail tối.

### Bước 4 — Build Frontend & Kiểm thử Trực quan E2E trên Chrome DevTools
- Build production `WebFE`:
  ```powershell
  Set-Location "f:\Docs\VFX_Search_UE5\WebFE"
  npm run build
  ```
- Khởi chạy `Start_WebVFX_Studio.bat` và dùng `chrome_devtools` kiểm tra song song `UE5 Ref` vs `3D Scene` cho đủ 5 ca mẫu đại diện:
  1. **Mesh 3D**: `NS_ethereal_blossoms_gildedbloom` (`FlowerVFXFree` — hiện bông hoa 3D ở gốc + cánh hoa bay) & `NS_Linear_Wipe_Money_Coins_Static_01_Random` (`Vefects` — hiện đồng xu 3D thay vì chấm trắng).
  2. **Ribbon**: `NS_Laser_01` (`FreeStylizedLaserBeamVFX` — hiện dải tia laser nối liền 2 đầu mút).
  3. **Textured Sprite + Color**: `NS_Blood_Splat_01_Floor` & `NS_Rainbow_Lens_Flare_09_Infinite` (`Vefects` — hiện đúng vệt máu đỏ / tia flare cầu vồng thay vì chấm tròn trắng).
  4. **Distortion & Light + Demo Stage**: `NS_Bubbles_Sphere_Surface_01` (`Vefects`) + `NSMayanGlyphsFree` / `MagicSamplerVol1VFX` khi bật **Demo Stage** (thấy rõ ánh sáng hắt lên sàn/cầu mẫu và hiệu ứng khúc xạ).
  5. **Performance & Stability**: 0 console errors/warnings, 0 HTTP 4xx/5xx, FPS mượt khi spawn nhiều VFX cùng lúc (`Multi-VFX Scene`), Desktop `1280x800` & Mobile `390x844` PASS.
