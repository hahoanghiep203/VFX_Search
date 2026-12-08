# Báo cáo Tổng kết: Di trú & Nâng cấp VFX Search sang Unreal Engine 5.8.4 (`UNiagaraSystem`)

- **Thư mục dự án mới**: `F:\Docs\VFX_Search_UE5\` *(repo Unity gốc tại `F:\Docs\Unity projects\VFX_Search\` được giữ nguyên vẹn)*
- **Engine mục tiêu**: Unreal Engine **5.8.4** (100% `UNiagaraSystem`, hỗ trợ đồng nhất cả `Standard` CPU/GPU và `Stateless` Lightweight emitters)
- **Schema telemetry**: `NiagaraK v2` (`schemaVersion: "2.0-niagara"`, `coordinateConvention: "cylindrical-meters-z-axial"`)

---

## 1. Tổng quan Kiến trúc & Những gì đã Xây dựng

### 1.1. Host Project & Plugin UE 5.8.4 (`VFXSearch`)
- **Host project**:
  - [VFXSearchHost.uproject](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/VFXSearchHost.uproject) (`EngineAssociation: "5.8"`)
  - [VFXSearchHost.Target.cs](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Source/VFXSearchHost.Target.cs) & [VFXSearchHostEditor.Target.cs](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Source/VFXSearchHostEditor.Target.cs) (`BuildSettingsVersion.V7`, `EngineIncludeOrderVersion.Unreal5_8`)
- **Plugin `VFXSearch`**:
  - Descriptor & Build: [VFXSearch.uplugin](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/VFXSearch.uplugin) (`LoadingPhase: "Default"`), [VFXSearchEditor.Build.cs](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/VFXSearchEditor.Build.cs)
  - Cấu hình & Core Types: [VFXSearchSettings.h](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Public/VFXSearchSettings.h), [VFXSearchSettings.cpp](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/VFXSearchSettings.cpp), [VFXSearchTypes.h](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Public/VFXSearchTypes.h), [VFXSearchEditorModule.h](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Public/VFXSearchEditorModule.h), [VFXSearchEditorModule.cpp](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/VFXSearchEditorModule.cpp)
  - Trích xuất Telemetry (`NiagaraK v2`): [NiagaraTelemetryExtractor.h](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/Extraction/NiagaraTelemetryExtractor.h), [NiagaraTelemetryExtractor.cpp](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/Extraction/NiagaraTelemetryExtractor.cpp) — đọc dữ liệu qua `UNiagaraSimCache` và duyệt renderer đồng nhất qua `ForEachEnabledRendererWithIndex(...)`, xuất vận tốc trụ `[v_radial, v_axial, v_angular]` (m/s, trục Z), `meanSpeed`, `avgScale`, `aabb`, `emissive`, `alpha`, `count`, `simTarget`, `role`.
  - Render & Batch Capture: [NiagaraMultiViewCapture.h](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/Capture/NiagaraMultiViewCapture.h), [NiagaraMultiViewCapture.cpp](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/Capture/NiagaraMultiViewCapture.cpp), [VFXBatchCaptureSubsystem.h](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Public/VFXBatchCaptureSubsystem.h), [VFXBatchCaptureSubsystem.cpp](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/Capture/VFXBatchCaptureSubsystem.cpp), [VFXCaptureCommandlet.h](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Public/VFXCaptureCommandlet.h), [VFXCaptureCommandlet.cpp](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/Capture/VFXCaptureCommandlet.cpp) — chụp đa góc nhìn trên `FPreviewScene` cô lập và ghép contact sheet 4×4 `Previews\*_strip.jpg`.
  - Quản lý Backend & Giao diện Slate: [VFXBackendSubsystem.h](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Public/VFXBackendSubsystem.h), [VFXBackendSubsystem.cpp](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/Backend/VFXBackendSubsystem.cpp), [SVFXSearchPanel.h](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/UI/SVFXSearchPanel.h), [SVFXSearchPanel.cpp](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/UI/SVFXSearchPanel.cpp), [SVFXResultCard.h](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/UI/SVFXResultCard.h), [SVFXResultCard.cpp](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/UI/SVFXResultCard.cpp) (`Tools -> VFX Search (Niagara)`).

### 1.2. Backend Tìm kiếm `SearchBE` (`2.0-niagara`) & Môi trường Python
- Môi trường độc lập: `.venv` (Python 3.13.3 với `numpy`, `requests`, `pillow`) và cấu hình tại [SearchBE/.env](file:///F:/Docs/VFX_Search_UE5/SearchBE/.env) (copy từ repo gốc, mẫu tại [SearchBE/.env_example](file:///F:/Docs/VFX_Search_UE5/SearchBE/.env_example)).
- Các module chính đã nâng cấp cho `2.0-niagara`:
  - [main.py](file:///F:/Docs/VFX_Search_UE5/SearchBE/main.py), [convert_be.py](file:///F:/Docs/VFX_Search_UE5/SearchBE/convert_be.py), [engine.py](file:///F:/Docs/VFX_Search_UE5/SearchBE/engine.py), [k_menu.py](file:///F:/Docs/VFX_Search_UE5/SearchBE/k_menu.py), [embedder.py](file:///F:/Docs/VFX_Search_UE5/SearchBE/embedder.py), [translator.py](file:///F:/Docs/VFX_Search_UE5/SearchBE/translator.py), [search_server.py](file:///F:/Docs/VFX_Search_UE5/SearchBE/search_server.py)
  - Bộ test tự động: [test_niagara_pipeline.py](file:///F:/Docs/VFX_Search_UE5/SearchBE/tests/test_niagara_pipeline.py)

### 1.3. Bộ Kỹ năng & Quy tắc Chuyên sâu (`.agents/`)
- Workspace rule (`always_on`): [ue5-vfx-search.md](file:///F:/Docs/VFX_Search_UE5/.agents/rules/ue5-vfx-search.md)
- Kỹ năng phát triển & build C++ UE 5.8.4: [ue5-niagara-cpp-dev/SKILL.md](file:///F:/Docs/VFX_Search_UE5/.agents/skills/ue5-niagara-cpp-dev/SKILL.md), [build_ue58.ps1](file:///F:/Docs/VFX_Search_UE5/.agents/skills/ue5-niagara-cpp-dev/scripts/build_ue58.ps1), [ue58_niagara_api.md](file:///F:/Docs/VFX_Search_UE5/.agents/skills/ue5-niagara-cpp-dev/references/ue58_niagara_api.md)
- Kỹ năng vận hành pipeline `NiagaraK v2`: [niagarak-pipeline-ops/SKILL.md](file:///F:/Docs/VFX_Search_UE5/.agents/skills/niagarak-pipeline-ops/SKILL.md), [run_pipeline.ps1](file:///F:/Docs/VFX_Search_UE5/.agents/skills/niagarak-pipeline-ops/scripts/run_pipeline.ps1)
- Kỹ năng benchmark truy hồi: [vfx-retrieval-benchmark/SKILL.md](file:///F:/Docs/VFX_Search_UE5/.agents/skills/vfx-retrieval-benchmark/SKILL.md)

---

## 2. Các Lỗi Kỹ thuật Đã Khắc phục trong Headless Commandlet

1. **Lỗi `SimCache Error: No valid simulation data` (`components: []`)**:
   - *Nguyên nhân 1*: `Comp->Activate(true)` được gọi trước `PreviewScene->AddComponent(Comp, ...)` khiến `UNiagaraComponent::ActivateInternal` thoát sớm vì `!IsRegistered()`. Đã sửa thứ tự đăng ký vào `FPreviewScene` trước khi kích hoạt, kèm stepping xác định (`SetSeekDelta`, `SeekToDesiredAge`, `TickComponent`, `SendAllEndOfFrameUpdates`, `FlushComputeAndDeferredQueues(false)`) trước `UNiagaraSimCache::BeginWrite`.
   - *Nguyên nhân 2*: Trong commandlet, `UWorld::CreateFXSystem()` kiểm tra `!IsRunningCommandlet()` nên `PreviewWorld` không có `FXSystem` (`FNiagaraGpuComputeDispatchInterface::Get(World) == nullptr`). Đã bổ sung khởi tạo `World->FXSystem = FFXSystemInterface::Create(...)` và gán vào `World->Scene->SetFXSystem(...)` trong `EnsurePreviewSceneInitialized()`.
2. **Lỗi `SceneCaptureComponent2D` không render hạt (ảnh đồng màu nền `[63, 63, 75]`) & crash RenderThread**:
   - *Nguyên nhân 1*: `UVFXCaptureCommandlet` đặt `IsClient = false`, khiến `GIsClient == false` làm bỏ qua tài nguyên render client. Đã đổi sang `IsClient = true;` trong [VFXCaptureCommandlet.cpp](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/Capture/VFXCaptureCommandlet.cpp).
   - *Nguyên nhân 2*: Trong headless commandlet không có Editor tick loop để gán async shadermap, vật liệu hạt (`DefaultSpriteMaterial`, `DefaultRibbonMaterial`, v.v.) vẫn ở trạng thái `compiling`. Đã bổ sung `GShaderCompilingManager->ProcessAsyncResults(...)` và `EnsureIsComplete()` cho vật liệu mặc định + vật liệu Niagara đang dùng trước khi `CaptureScene()`.

---

## 3. Kết quả Kiểm thử Đã Xác minh

| Hạng mục | Kết quả | Chi tiết đo được |
| :--- | :--- | :--- |
| **Biên dịch C++ (`VFXSearchHostEditor`)** | **PASS** | Chạy `build_ue58.ps1` với MSVC `14.44.35207` / VS `14.44.35230` & Windows SDK `10.0.22621.0` -> `Result: Succeeded` (exit code `0`, `25.48s`). |
| **Headless Capture (`-run=VFXCapture`)** | **PASS (7/7)** | Chạy trên `/Niagara/DefaultAssets/Templates/Systems -Force -AllowCommandletRendering` -> `Success - 0 error(s), 93 warning(s)`, `Completed batch extraction for 7 Niagara systems.` |
| **Telemetry `NiagaraK v2`** | **PASS (7/7)** | Đã tạo đầy đủ 7 JSON: `AttributeReaderTrails.json` (`55259 B`), `DirectionalBurst.json` (`19799 B`), `DirectionalBurstLightweight.json` (`5974 B`), `FountainLightweight.json` (`14326 B`), `MinimalLightweight.json` (`14320 B`), `RadialBurst.json` (`40509 B`), `SimpleExplosion.json` (`38387 B`). |
| **Render Frame & Strip 4×4** | **PASS (7/7)** | 320 frame/hệ thống (`MaxRGB` 174–255 ở step 2 view 0) và 7 contact-sheet `Previews\*_strip.jpg` (`31859`–`53896 B`). |
| **Python Unit Tests** | **PASS (2/2)** | `unittest discover -s "F:\Docs\VFX_Search_UE5\SearchBE\tests" -v` -> `Ran 2 tests in 0.660s OK`. |
| **Convert → `database.niagara.json`** | **PASS (7/7)** | Chạy `main.py convert --frame-input-mode contact-sheet --max-frames 0 --provider mock` -> xuất [database.niagara.json](file:///F:/Docs/VFX_Search_UE5/VFXData/Database/database.niagara.json) (`7` effects). *(Dùng `--provider mock` vì Ollama local `localhost:11434` chưa bật lúc test.)* |
| **CLI Search & HTTP Server** | **PASS** | Truy vấn `"radial burst explosion"` (`--llm-provider heuristic`, `w_s=0.3, w_k=0.7`) -> top 3: `AttributeReaderTrails` (`0.4078`), `SimpleExplosion` (`0.4260`), `DirectionalBurst` (`0.4531`); `"upward fountain stream"` -> #1 `FountainLightweight` (`0.3913`). HTTP `/health`, `/infer-k`, `/search` phản hồi đúng (`engine: "UE5-Niagara", records: 7`). |

---

## 4. Việc cần kiểm tra thủ công
1. Mở [VFXSearchHost.uproject](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/VFXSearchHost.uproject) trong **Unreal Editor 5.8.4**, vào **`Tools -> VFX Search (Niagara)`** để kiểm tra trực tiếp Slate UI (`SVFXSearchPanel`), hover flipbook preview, K-Menu filter, Spawn/Locate và Drag & Drop.
2. Khi chạy với VLM thật (thay `--provider mock`), bật Ollama (`gemma4:31b-it-q4_K_M`) hoặc cấu hình API key trong [SearchBE/.env](file:///F:/Docs/VFX_Search_UE5/SearchBE/.env) rồi chạy lại `SearchBE\main.py convert`.
