# Walkthrough — Giai đoạn 1: Vá Crash UI & Kích hoạt AI thật (`gemma4:12b` + `qwen3-embedding:4b`)

## 1. Các thay đổi đã thực hiện

### 1.1. Sửa lỗi Crash Slate K-Menu & Đồng bộ cấu hình C++ (UE 5.8.4)
- **[SVFXSearchPanel.h](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/UI/SVFXSearchPanel.h#L77)**: Đổi `DropdownOptionSources` từ `TMap<FString, TArray<TSharedPtr<FString>>>` sang `TMap<FString, TSharedPtr<TArray<TSharedPtr<FString>>>>` để các mảng option nằm cố định trên heap, không bị dịch chuyển con trỏ khi `TMap` rehash lúc dựng 8 dropdown (`Shape`, `Role`, `Motion`, `Color`, `Speed`, `Duration`, `CountCurve`, `Emitters`).
- **[SVFXSearchPanel.cpp](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/UI/SVFXSearchPanel.cpp#L68-L295)**:
  - Cập nhật `BuildDropdownRow` dùng `SourcePtr.Get()` và gọi `ClearChildren()` trước khi `DropdownOptionSources.Empty()` trong `RebuildKMenuWidgets`.
  - Chia thanh công cụ trên cùng thành 2 hàng gọn và đưa khối `K-Menu Structured Behavioral Filters` vào chung bên trong `SScrollBox` với `ResultsWrapBox` (đặt `.InitiallyCollapsed(true)`) để vùng kết quả luôn hiển thị và cuộn được bình thường ở mọi kích thước cửa sổ.
- **[VFXSearchSettings.h](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Public/VFXSearchSettings.h#L61)**: Đổi mặc định `VisionModel` từ `gemma4:12b-it-qat` sang `gemma4:12b` cho khớp model local và GPU RTX 4060 8GB.

### 1.2. Cấu hình Ollama & Tối ưu tốc độ Search realtime
- **[SearchBE/.env](file:///F:/Docs/VFX_Search_UE5/SearchBE/.env)**: Bật cấu hình `LLM_PROVIDER=ollama`, `LLM_MODEL=gemma4:12b`, `EMBED_PROVIDER=ollama`, `OLLAMA_EMBED_MODEL=qwen3-embedding:4b`, và đặt `SEARCH_LLM_PROVIDER=heuristic` để tránh việc vừa gọi `gemma4:12b` (7.55 GB) vừa gọi `qwen3-embedding:4b` (2.5 GB) gây tràn/hoán đổi 8GB VRAM và timeout 60s khi tìm kiếm trong Editor.
- **[search_server.py](file:///F:/Docs/VFX_Search_UE5/SearchBE/search_server.py#L281-L287)**: Hỗ trợ đọc biến môi trường `SEARCH_LLM_PROVIDER` riêng cho truy vấn `Text -> K` realtime (giữ nguyên `LLM_PROVIDER` cho tác vụ convert offline VLM).
- **[database.niagara.json](file:///F:/Docs/VFX_Search_UE5/VFXData/Database/database.niagara.json)**: Tái tạo toàn bộ 7 mẫu template bằng `gemma4:12b` (mô tả thị giác từ contact sheet) và `qwen3-embedding:4b` (vector dense 2560 chiều).

---

## 2. Kết quả Kiểm thử Đã Xác minh

| Hạng mục | Kết quả | Chi tiết đo được |
| :--- | :--- | :--- |
| **Biên dịch UE 5.8.4 (`VFXSearchHostEditor`)** | **PASS** | `build_ue58.ps1` -> `Result: Succeeded` (exit code `0`, `373.99s`), cập nhật `UnrealEditor-VFXSearchEditor.dll`. |
| **Convert AI thật (`main.py convert`)** | **PASS (7/7)** | 7 hiệu ứng có mô tả thực tế từ `gemma4:12b` và embedding `dim: 2560` từ `qwen3-embedding:4b`. |
| **Python Unit Tests** | **PASS (2/2)** | `unittest discover -s SearchBE/tests -v` -> `Ran 2 tests in 0.664s OK`. |
| **HTTP `/health` (`127.0.0.1:8008`)** | **PASS** | `status: "ok"`, `engine: "UE5-Niagara"`, `records: 7`, `llm_provider: "heuristic"`, `llm_model: "gemma4:12b"`. |
| **Live `/search` (Semantic + Kinematic)** | **PASS** | `"explosion smoke burst"` (`239 ms`) -> #1 `SimpleExplosion` (`0.2764`); `"upward fountain spray"` -> #1 `FountainLightweight` (`0.3012`); `"cyan red parabolic trails"` (`672 ms`) -> #1 `AttributeReaderTrails` (`0.3154`); K-Menu filter `shape=sphere, type=explosion` (`7 ms`) -> #1 `SimpleExplosion`. |

---

## 3. Việc cần kiểm tra thủ công trên Unreal Editor 5.8.4

1. Mở lại [VFXSearchHost.uproject](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/VFXSearchHost.uproject) trong Unreal Editor 5.8.4.
2. Mở bảng `Details` nếu chưa hiện: **`Window` -> `Details` -> `Details 1`** rồi kéo gắn vào góc dưới bên phải.
3. Mở **`Tools` -> `VFX Search (Niagara)`** và xác nhận `Backend:` đã kết nối `7` records.
4. Kiểm tra **toàn bộ các nút K-Menu** (bấm mở cả 8 dropdown `Shape`, `Role`, `Motion`, `Color`, `Speed`, `Duration`, `CountCurve`, `Emitters` và các nút tag `type:`, `element:`, `motion:`, `color:`) để xác nhận không còn crash.
5. Gõ thử `"explosion smoke burst"` hoặc `"cyan red parabolic trails"` -> bấm **Search**, thử kéo thanh trượt **S / K**, **Hover Flipbook**, **Spawn** (`Ctrl+Z`), và **Drag & Drop**.

Sau khi xác nhận UI chạy ổn định và nạp xong pack Niagara VFX thật vào [Content/VFX](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Content/VFX), sẽ chuyển sang **Giai đoạn 2** (Capture -> Cleanup Audit -> Convert `--exclude-name-hint` -> Benchmark).
