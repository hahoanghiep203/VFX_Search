# Kế hoạch Triển khai Tiếp theo: Sửa Crash UI + Bật AI thật + Nạp thư viện VFX

## Chẩn đoán sự cố vừa gặp & Mục tiêu

Qua phân tích crash dump tại [CrashContext.runtime-xml](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Saved/Crashes/UECC-Windows-A2D2E05445297E45BA9D2F8D71984EEA_0000/CrashContext.runtime-xml) và mã nguồn Slate:
1. **Nguyên nhân crash khi bấm vào K-Menu (`EXCEPTION_ACCESS_VIOLATION` tại `SListView::ScrollIntoView`)**:
   - Trong [SVFXSearchPanel.h](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/UI/SVFXSearchPanel.h#L77) và [SVFXSearchPanel.cpp](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/UI/SVFXSearchPanel.cpp#L680-L762), `DropdownOptionSources` đang là `TMap<FString, TArray<TSharedPtr<FString>>>`.
   - Khi `RebuildKMenuWidgets` gọi `BuildDropdownRow` lần lượt cho 8 dropdown (`Shape`, `Role`, `Motion`, `Color`, `Speed`, `Duration`, `CountCurve`, `Emitters`), hàm `DropdownOptionSources.FindOrAdd(...)` làm `TMap` cấp phát lại vùng nhớ (`rehash`), khiến con trỏ `&Source` truyền vào `.OptionsSource(&Source)` của các `SComboBox` đầu tiên trở thành **dangling pointer**. Khi bấm mở dropdown, `SListView::ScrollIntoView()` đọc vào vùng nhớ đã giải phóng và gây crash ngay lập tức.
2. **Lý do Search chờ lâu & trả về đủ 7 kết quả**:
   - `SVFXSearchPanel` gửi `top_k = 24`, nên khi DB mới chỉ có 7 bản ghi, hệ thống trả về cả 7 bản ghi xếp theo độ khớp giảm dần.
   - Độ trễ lúc bấm Search là do Ollama (`127.0.0.1:11434`) chưa bật nên backend phải chờ lỗi kết nối trước khi fallback sang chế độ heuristic/hash.
3. **Tối ưu phần cứng (RTX 4060 8GB VRAM / 32GB RAM)**:
   - Dùng **`gemma4:12b`** cho mặc định Editor (`VisionModel`) và convert; **`qwen3-embedding:4b`** cho embedding; **`heuristic`** cho `SEARCH_LLM_PROVIDER` realtime để search đạt độ trễ dưới 1 giây.

```mermaid
flowchart LR
    A["1. Vá crash C++ SVFXSearchPanel<br/>& Sync VFXSearchSettings.h (gemma4:12b)"] --> B["2. Đóng UE Editor & Build DLL<br/>(build_ue58.ps1)"]
    B --> C["3. Cập nhật SearchBE/.env + Bật Ollama<br/>(gemma4:12b + qwen3-embedding:4b)"]
    C --> D["4. Rebuild DB 7 mẫu bằng AI thật<br/>& Restart SearchBE :8008"]
    D --> E["5. Mở lại UE 5.8.4 & Test toàn bộ UI<br/>(cả 8 dropdown K-Menu + Spawn/Drag)"]
    E --> F["6. Nạp pack VFX thật vào /Game/VFX<br/>Capture -> Audit -> Convert -> Benchmark"]
```

---

## Proposed Changes

### Giai đoạn 1A: Vá Crash Slate UI & Đồng bộ Default C++ *(Đã hoàn tất)*
- [SVFXSearchPanel.h](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/UI/SVFXSearchPanel.h)
- [SVFXSearchPanel.cpp](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/UI/SVFXSearchPanel.cpp)
- [VFXSearchSettings.h](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Public/VFXSearchSettings.h)

### Giai đoạn 1B: Bật Ollama, Đồng bộ `.env` & Tái tạo DB AI thật *(Đã hoàn tất)*
- [SearchBE/.env](file:///F:/Docs/VFX_Search_UE5/SearchBE/.env)
- [search_server.py](file:///F:/Docs/VFX_Search_UE5/SearchBE/search_server.py)
- [database.niagara.json](file:///F:/Docs/VFX_Search_UE5/VFXData/Database/database.niagara.json)

### Giai đoạn 2: Nạp thư viện `/Game/VFX` thật, làm sạch & Benchmark *(Kế tiếp)*
1. Nạp pack Niagara VFX vào [VFXSearchHost/Content/VFX](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Content/VFX) và dọn dữ liệu 7 template cũ trong `VFXData/`.
2. **Capture**: Bấm **Capture & Update Index** hoặc chạy `UnrealEditor-Cmd.exe ... -run=VFXCapture -Path=/Game/VFX -Force -AllowCommandletRendering`.
3. **Audit**: Chạy `SearchBE\benchmark\analyze_vfxdata_cleanup.py`.
4. **Convert chống rò rỉ tên (`--exclude-name-hint`)**: Chạy `SearchBE\main.py convert --exclude-name-hint --frame-input-mode contact-sheet --max-frames 0`.
5. **Benchmark Prompt × K-Menu**: Chạy `SearchBE\main.py benchmark --database-path VFXData\Database\database.niagara.json --artifact-dir SearchBE\benchmark_artifacts --multik-dir VFXData\NiagaraK --frames-dir VFXData\Frames --name niagara_v2 --embeddings normal,qwen`.
