# Kế hoạch Giai đoạn 3–4 & Lộ trình Các Phần Còn Lại (`VFX_Search_UE5`)

Tài liệu này lưu lại kế hoạch đã triển khai cho **Giai đoạn 3 (UE5 Editor Studio Plugin & MCP)**, **Giai đoạn 4 (Web 3D VFX Search & Learning Studio)**, và tổng hợp rõ **những phần còn bỏ sót / lộ trình Giai đoạn 5** để dễ theo dõi tiến độ toàn dự án.

```mermaid
flowchart TB
    P0["Giai đoạn 0–2B (Hoàn tất)<br/>Plugin UE 5.8.4 + NiagaraExamples (45 VFX)<br/>VLM Gemma 4 + Qwen3 + Benchmark 95.6% Top-1"]
    P3["Giai đoạn 3 (Hoàn tất)<br/>Unreal MCP + Fix mở thẳng Project<br/>SVFXSceneInspector (Playback, Transform, User Params)"]
    P4["Giai đoạn 4 (Hoàn tất)<br/>UE5 SimCache3D Exporter (45 files / 34 particle 3D)<br/>SearchBE CORS & Static API + WebFE React/Three.js PWA"]
    P5["Giai đoạn 5 (Chưa làm / Backlog)<br/>1. Stateless/Ribbon/Mesh 3D Fallback & Pick Default 3D<br/>2. Biểu đồ K, Overlay vận tốc, Compare 2 VFX<br/>3. Deploy Web Public (CDN/Cloud API) & nạp thêm Pack VFX"]

    P0 --> P3 --> P4 --> P5
```

---

## 1. Giai đoạn 3 — UE5 Editor Workflow, `unreal-mcp` & `SVFXSceneInspector` *(Hoàn tất)*

1. **Khắc phục mở thẳng Project & kết nối MCP**:
   - Đồng bộ `EngineAssociation` trong [VFXSearchHost.uproject](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/VFXSearchHost.uproject) theo Unreal Engine 5.8.4 và tạo [Open_VFXSearchHost.bat](file:///f:/Docs/VFX_Search_UE5/Open_VFXSearchHost.bat).
   - Bật Official Unreal MCP (`ModelContextProtocol`, `SlateInspectorToolset`, `NiagaraToolsets`, `EditorToolset`, `LiveCodingToolset`) và cấu hình [DefaultEditorPerProjectUserSettings.ini](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Config/DefaultEditorPerProjectUserSettings.ini).
2. **Nâng cấp Tab `Tools -> VFX Search (Niagara)` thành Workspace 2 cột (`SSplitter`)**:
   - Tạo [SVFXSceneInspector.h](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/UI/SVFXSceneInspector.h) và [SVFXSceneInspector.cpp](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/UI/SVFXSceneInspector.cpp), gắn vào cột phải trong [SVFXSearchPanel.cpp](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/UI/SVFXSearchPanel.cpp).
   - **Scene VFX Outliner**: liệt kê `ANiagaraActor` trong Level, đồng bộ 2 chiều với Viewport Selection, kèm `Hide/Show`, `Focus`, `X` Delete (hỗ trợ `Ctrl+Z` Undo).
   - **Playback & Transform**: `Play / Pause`, `Restart`, `Stop`, `Solo`, `Speed (0.1x–3x)`, `Edit Asset`, `Bring to Camera`, `Size`, `Location/Rotation/Scale`.
   - **Dynamic Niagara User Parameters**: tự nhận diện `float`, `int32`, `bool`, `Vec3`, `Position`, `LinearColor` (`OpenColorPicker`) sửa per-instance không làm bẩn `.uasset` gốc.

---

## 2. Giai đoạn 4 — Web 3D VFX Search & Learning Studio *(Hoàn tất MVP)*

1. **UE5 Lightweight `SimCache3D` Exporter**:
   - Bổ sung `bSimCache3DOnly` trong [VFXSearchTypes.h](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Public/VFXSearchTypes.h) / [VFXCaptureCommandlet.cpp](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/Capture/VFXCaptureCommandlet.cpp) / [VFXBatchCaptureSubsystem.cpp](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/Capture/VFXBatchCaptureSubsystem.cpp).
   - Trích xuất mẫu hạt rút gọn (tối đa 512 hạt/emitter/frame, mét Z-up) trong [NiagaraTelemetryExtractor.cpp](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/Extraction/NiagaraTelemetryExtractor.cpp) ra `VFXData/SimCache3D/*.sim3d.json`.
2. **`SearchBE` Web API & Static Media Server**:
   - Mở rộng [search_server.py](file:///f:/Docs/VFX_Search_UE5/SearchBE/search_server.py) với CORS (`*`), `OPTIONS`, route tĩnh `/vfxdata/...`, và `GET /effect/<id>` trả kèm 8 góc ảnh Reference theo từng frame.
3. **`WebFE/` (React + TypeScript + Three.js + Vite PWA)**:
   - Giao diện 3 vùng Desktop + Tabbed Mobile: [SearchSidebar.tsx](file:///f:/Docs/VFX_Search_UE5/WebFE/src/components/SearchSidebar.tsx), [ThreeVfxViewport.tsx](file:///f:/Docs/VFX_Search_UE5/WebFE/src/components/ThreeVfxViewport.tsx), [PlaybackControlsBar.tsx](file:///f:/Docs/VFX_Search_UE5/WebFE/src/components/PlaybackControlsBar.tsx), [ReferencePreviewPanel.tsx](file:///f:/Docs/VFX_Search_UE5/WebFE/src/components/ReferencePreviewPanel.tsx), [App.tsx](file:///f:/Docs/VFX_Search_UE5/WebFE/src/App.tsx).

---

## 3. Các Phần Còn Bỏ Sót & Lộ Trình Nâng Cấp (Giai đoạn 5 — Backlog)

### A. Điểm hạn chế / cần cải thiện kỹ thuật từ Giai đoạn 4
1. **11/45 hệ thống `Stateless` hoặc chỉ dùng Decal/Mesh/Ribbon không có hạt CPU/GPU trong `SimCache3D`**:
   - Khi chạy xuất `SimCache3D`, **34/45** hệ thống có dữ liệu hạt 3D phong phú (`NS_FireworkBurst`, `NS_Fire`, `NS_Explosion`, ...), còn **11/45** hệ thống (ví dụ `NS_Boundary*`, `NS_HitDissolve`) dùng `Stateless` emitter hoặc chỉ có Ribbon/Mesh/Decal nên khung Three.js hiện ít/không có sprite particles (mới xem được qua 8 góc ảnh `UE5 Reference`).
   - *Cần làm*:
     - Cập nhật chọn mặc định khi mới mở `WebFE` (`App.tsx`) ưu tiên hiệu ứng có nhiều hạt (`NS_FireworkBurst` hoặc `NS_Fire`) thay vì `NS_Boundary` (hiện đang đứng đầu danh sách mặc định và ít hạt).
     - Với `Ribbon`/`Mesh` hoặc `Stateless`, bổ sung export dải ribbon / wireframe AABB từ `NiagaraK` sang Three.js để hiệu ứng nào cũng có hình khối 3D trực quan.
2. **Tối ưu nhỏ trên `WebFE`**:
   - Preload/cache đối tượng `Image` cho `ReferencePreviewPanel` để không gửi lại HTTP request khi animation lặp vòng; tách `manualChunks` cho `three` trong [vite.config.ts](file:///f:/Docs/VFX_Search_UE5/WebFE/vite.config.ts) để xử lý cảnh báo chunk `> 500 kB`; thêm `id`/`name` cho các `<input>` để hết thông báo accessibility trên DevTools.
3. **Tối ưu bố cục UE5 Plugin khi dock thấp**:
   - Trong Unreal Editor, nếu người dùng dock tab `VFX Search (Niagara)` ở ô dưới cạnh `Content Browser` (chiều cao ~206px cho vùng chia đôi), phần thanh cuộn cột phải hơi hẹp. Có thể thu gọn cụm `Niagara Folder / Capture & Update Index` phía trên thành `SExpandableArea` đóng mặc định để nhường thêm chỗ.

### B. Tính năng Học VFX & Sản phẩm Mở rộng (Chưa triển khai trong MVP)
1. **Biểu đồ hành vi `K` & Giải thích cấu trúc Niagara**: Vẽ biểu đồ `count`, `meanSpeed`, `avgScale`, `emissive` theo thời gian `t` (từ dữ liệu có sẵn trong `VFXData/NiagaraK/*.json`) kèm giải thích cách thiết lập module tương ứng trong Niagara.
2. **Overlay Toán học K trong không gian 3D**: Vẽ hộp bao AABB (mét) và vector vận tốc trụ `[v_radial, v_axial, v_angular]` ngay trong Three.js cho người mới học hình dung vector lực.
3. **Multi-VFX Scene & Compare Mode**: Đặt nhiều hiệu ứng cùng lúc trong cảnh 3D để thử combo hoặc chia đôi màn hình so sánh 2 VFX.
4. **Mở rộng dữ liệu & Đưa lên Web công khai (Production Hosting)**:
   - Nạp thêm các bộ pack VFX khác vào `/Game/VFX` để vượt quy mô `45` hiệu ứng hiện tại.
   - Đóng gói script khởi chạy 1-click cho người dùng cuối (`SearchBE` + `WebFE`), hoặc tách `WebFE/dist/` + `VFXData/` lên CDN/Cloud và dùng API cloud cho Search embedding/LLM khi deploy public ngoài mạng LAN.
