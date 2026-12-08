# Walkthrough — Giai đoạn 3 & 4: UE5 `SVFXSceneInspector` + Web 3D VFX Studio

## 1. Giai đoạn 3: UE 5.8.4 MCP & `SVFXSceneInspector`

### Thay đổi đã thực hiện
- **[VFXSearchHost.uproject](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/VFXSearchHost.uproject)** & **[Open_VFXSearchHost.bat](file:///f:/Docs/VFX_Search_UE5/Open_VFXSearchHost.bat)**: Chuẩn hóa `EngineAssociation` UE 5.8.4, bật Official Unreal MCP (`http://127.0.0.1:8000/mcp`).
- **[SVFXSceneInspector.h](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/UI/SVFXSceneInspector.h)** & **[SVFXSceneInspector.cpp](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/UI/SVFXSceneInspector.cpp)**:
  - **Active VFX in Level**: tự đồng bộ với World & selection (`Select`, `Hide`/`Show`, `Focus`, `X` Delete kèm Undo `Ctrl+Z`).
  - **Playback Transport**: `Play/Pause`, `Restart`, `Stop`, `Solo: ON/OFF`, `Speed (0.1x–3x)` + `1x`, đọc `State` & `Age`, và nút `Edit Asset`.
  - **Quick Transform**: `Bring to Camera`, `Reset Rot & Scale`, `Size`, `Location/Rotation/Scale` (Undo-safe).
  - **Niagara User Parameters**: tự dựng UI cho `float`, `int32`, `bool`, `Vec3`, `Position`, `LinearColor` per-instance.
- **[SVFXSearchPanel.h](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/UI/SVFXSearchPanel.h)** & **[SVFXSearchPanel.cpp](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/UI/SVFXSearchPanel.cpp)**: Thêm `SSplitter` ngang chia 62% Search trái / 38% Scene Controls phải.

### Kết quả kiểm thử Giai đoạn 3
- Biên dịch `VFXSearchHostEditor Win64 Development -NoUBA` thành công (`exit code 0`, `78.57s`).
- Kiểm tra live qua `unreal-mcp` (`SlateInspectorToolset`, `NiagaraToolset_Component`, `EditorAppToolset`) trên `NS_Marker_Location`: hiển thị đầy đủ Playback, Transform và 6 User Parameters (`Color`, `Decal`, `Height`, `Mesh`, `Pillar`, `Radius`), `0` lỗi log plugin.

---

## 2. Giai đoạn 4: Web 3D VFX Search & Learning Studio (`WebFE` + `SimCache3D`)

### Thay đổi đã thực hiện
- **UE5 Exporter**: Cập nhật [VFXSearchTypes.h](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Public/VFXSearchTypes.h), [VFXCaptureCommandlet.cpp](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/Capture/VFXCaptureCommandlet.cpp), [VFXBatchCaptureSubsystem.cpp](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/Capture/VFXBatchCaptureSubsystem.cpp), [NiagaraTelemetryExtractor.h](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/Extraction/NiagaraTelemetryExtractor.h), [NiagaraTelemetryExtractor.cpp](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/Extraction/NiagaraTelemetryExtractor.cpp) để xuất `VFXData/SimCache3D/*.sim3d.json` (có chế độ `-SimCache3DOnly -AllowCommandletRendering`).
- **SearchBE**: Cập nhật [search_server.py](file:///f:/Docs/VFX_Search_UE5/SearchBE/search_server.py) thêm CORS (`*`), `OPTIONS`, route tĩnh `/vfxdata/`, và `GET /effect/<id>`.
- **WebFE**: Xây dựng ứng dụng React + TypeScript + Three.js + Tailwind + Vite PWA tại `WebFE/` ([App.tsx](file:///f:/Docs/VFX_Search_UE5/WebFE/src/App.tsx), [ThreeVfxViewport.tsx](file:///f:/Docs/VFX_Search_UE5/WebFE/src/components/ThreeVfxViewport.tsx), [SearchSidebar.tsx](file:///f:/Docs/VFX_Search_UE5/WebFE/src/components/SearchSidebar.tsx), [PlaybackControlsBar.tsx](file:///f:/Docs/VFX_Search_UE5/WebFE/src/components/PlaybackControlsBar.tsx), [ReferencePreviewPanel.tsx](file:///f:/Docs/VFX_Search_UE5/WebFE/src/components/ReferencePreviewPanel.tsx)).

### Kết quả kiểm thử Giai đoạn 4
| Hạng mục | Kết quả | Chi tiết đo được |
| :--- | :--- | :--- |
| **UE5 C++ Build (`-NoUBA`)** | **PASS** | `11/11` actions, `exit code 0` (`133.45s`). |
| **`SimCache3D` Export** | **PASS** | `45` file `.sim3d.json` xuất trong `18.15s`; `34/45` hệ thống có dữ liệu hạt 3D (`NS_Fire`: 1.36 MB, `NS_FireworkBurst`: 819 KB). |
| **SearchBE Unit Tests & API** | **PASS** | `4/4` unit tests (`1.240s OK`); CORS, `/search`, `/effect/<id>`, `/vfxdata/...` đều trả `200 OK`. |
| **WebFE Production Build** | **PASS** | `tsc -b && vite build` thành công (`3.47s`, sinh `dist/sw.js` PWA). |
| **Chrome E2E (`http://localhost:4173/`)** | **PASS** | Desktop (`1280x800`) + Mobile (`390x844`) đều hoạt động sạch (`0` console errors, `775` HTTP requests đều `200`/`304`, test Search `"firework"` → `NS_FireworkBurst`, Timeline, Speed, Grid, Theme, `V0–V7`, Emitter Eye toggle). |
