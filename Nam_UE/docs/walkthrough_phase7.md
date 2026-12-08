# Walkthrough Giai đoạn 7: Mở rộng Thư viện lên 371 Niagara VFX (24 Asset Packs)

Giai đoạn 7 hoàn thành việc mở rộng hạ tầng UE 5.8.4 C++, `SearchBE` và `WebFE` để nạp hàng trăm hiệu ứng Niagara từ nhiều asset pack Fab / Epic Samples lưu trên `G:\VFX_Search_UE5_Data`.

## Các nâng cấp đã thực hiện

1. **UE 5.8.4 C++ Capture & Shader Stability (`VFXSearchEditor`)**
   - [VFXSearchSettings.h](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Public/VFXSearchSettings.h): Đổi `DefaultNiagaraFolder` sang `TEXT("/Game")`.
   - [VFXBatchCaptureSubsystem.h](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Public/VFXBatchCaptureSubsystem.h) & [VFXBatchCaptureSubsystem.cpp](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/Capture/VFXBatchCaptureSubsystem.cpp): Lọc bỏ `/Developers`, `/Collections`, `/Utilities`, `/SpriteGeneration`, `/Gallery`; thêm `BuildUniqueCaptureIds` (`<AssetName>__<PackSlug>`, giữ nguyên tên cho `NiagaraExamples`) và chặn ghi file khi `SimCache` không hợp lệ.
   - [NiagaraMultiViewCapture.cpp](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/Capture/NiagaraMultiViewCapture.cpp): Thay `ProcessAsyncResults` bằng `GShaderCompilingManager->FinishAllCompilation()`, bật `bAlwaysPersistRenderingState = true`, tắt `EyeAdaptation` khi capture để tránh frame đen do shader chưa compile xong, và tự quét `View 1..7` khi `View 0` tối (`max channel <= 24`) để tạo `_strip.jpg`.

2. **SearchBE & WebFE Scaling (`1000` VFX, Pack Filter, Pagination)**
   - [search_server.py](file:///f:/Docs/VFX_Search_UE5/SearchBE/search_server.py): Bổ sung `_extract_pack_name`, trường `pack` trong kết quả `/search`, tham số lọc `pack`, `options.packs` trong `/k-menu-options`, và nâng giới hạn `top_k` lên **`1000`**.
   - [convert_cascade_helper.py](file:///f:/Docs/VFX_Search_UE5/SearchBE/tools/convert_cascade_helper.py): Helper chuyển đổi Cascade sang Niagara trong UE5 (khi cần).
   - [vfx.ts](file:///f:/Docs/VFX_Search_UE5/WebFE/src/types/vfx.ts), [vfxApi.ts](file:///f:/Docs/VFX_Search_UE5/WebFE/src/api/vfxApi.ts), [App.tsx](file:///f:/Docs/VFX_Search_UE5/WebFE/src/App.tsx), [SearchSidebar.tsx](file:///f:/Docs/VFX_Search_UE5/WebFE/src/components/SearchSidebar.tsx): Thêm dải chip lọc theo Pack, nâng `topK` lên `1000`, phân trang `40` thẻ (`Xem thêm (còn N hiệu ứng)`), và chuyển thumbnail 4x4 sang `<img loading="lazy" decoding="async">`.

3. **Capture, Kiểm toán, Dọn dữ liệu & Convert AI 2-Pass (`G:\VFX_Search_UE5_Data`)**
   - Quét capture toàn bộ `466` `UNiagaraSystem` trong `/Game`; kiểm toán và lọc bỏ `95` hiệu ứng tối hoàn toàn / distortion / helper, giữ **`371` VFX sạch** (`45` từ `NiagaraExamples` + `326` từ 23 pack mới, tổng `24` packs: `Vefects`: 110, `NiagaraExamples`: 45, `ToonAbilityVFX`: 36, `MagicSamplerVol2VFX`: 27, `MagicSamplerVol3VFX`: 24, `MagicSamplerVol1VFX`: 20, v.v.).
   - Đồng bộ đầy đủ `371` `NiagaraK`, `371` thư mục `Frames`, `371` `Previews/*_strip.jpg`, và `371` `SimCache3D/*.sim3d.json` (`0` file thiếu, `0` orphan folder).
   - Chạy **2-pass Ollama convert** (`gemma4:12b` với `--exclude-name-hint` + contact sheet `time-rows`, tiếp nối embedding `qwen3-embedding:4b` 2560 chiều): sinh `G:\VFX_Search_UE5_Data\Database\database.niagara.json` gồm **371/371** hiệu ứng có mô tả & vector 2560 chiều (`14` mẫu thumbnail tối/nhỏ cho mô tả black-frame ở tầng S nhưng vẫn giữ nguyên dữ liệu K & `SimCache3D`).

## Kết quả kiểm thử & Benchmark

- **UE 5.8.4 C++ Build (`-NoUBA`)**: PASS (`0` lỗi).
- **SearchBE Unit Tests (`SearchBE/tests`)**: `unittest discover` PASS **4/4** (`2.057s`).
- **WebFE Production Build**: `tsc -b && vite build` PASS (`3.49s`).
- **Live Server & Data API (`:8008` & `:4173`)**: `/health` (`records: 371`), `/k-menu-options` (`24` packs), `/search` (`top_k=1000` trả đủ `371`, lọc `ToonAbilityVFX`=36, `MagicSamplerVol1VFX`=20, `Vefects`=110, `NiagaraExamples`=45), toàn bộ `371` `SimCache3D` & `_strip.jpg` sẵn sàng và trả `HTTP 200`. *(Ghi chú: lượt kiểm tra cuối qua `chrome_devtools` bị chặn do Chrome chưa mở chế độ `chrome://inspect/#remote-debugging`; trước đó bản build cùng UI lọc Pack & phân trang đã PASS Chrome DevTools E2E ở 45 VFX với `0` lỗi).*
- **S+K Retrieval Benchmark (`benchmark_k_menu_371_report.md`, `371` hiệu ứng × `5` cấu hình = `1,855` truy vấn, trung bình `0.2030s`/truy vấn)**:

| Suite | Mode | wS | wK | Strict @1 | Strict @3 | MRR@5 | Avg search (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Full-371-By-SDescription | `s_only` | 1.0 | 0.0 | 0.935 | 0.957 | 0.948 | 0.0683 |
| Full-371-By-SDescription | `k_only` | 0.0 | 1.0 | 0.957 | 0.992 | 0.974 | 0.1856 |
| Full-371-By-SDescription | `s_plus_k` | 0.7 | 0.3 | 0.978 | 0.984 | 0.982 | 0.2532 |
| Full-371-By-SDescription | `s_plus_k` | 0.5 | 0.5 | 0.989 | 0.995 | 0.992 | 0.2561 |
| Full-371-By-SDescription | **`s_plus_k`** | **0.3** | **0.7** | **0.992** | **1.000** | **0.996** | **0.2520** |

## Tóm tắt Pipeline đã chạy hoàn tất

1. Build `VFXSearchHostEditor Win64 Development -NoUBA` -> thành công (`0` lỗi).
2. Capture headless UE 5.8 `VFXCapture -Path=/Game -AllowCommandletRendering` -> quét `466` `UNiagaraSystem`, kiểm toán giữ lại `371` VFX sạch (`24` packs) trên `G:\VFX_Search_UE5_Data`.
3. Chạy Convert AI 2-Pass (`SearchBE/main.py convert --provider ollama --model gemma4:12b --exclude-name-hint --resume-existing` + `qwen3-embedding:4b`) -> tạo `database.niagara.json` đủ `371/371` bản ghi (vector `2560` chiều).
4. Chạy `SearchBE/tests` (`unittest discover`) -> `4/4` PASS (`2.057s`), `WebFE` build (`tsc -b && vite build`) -> PASS (`3.49s`), kiểm tra API HTTP (`:8008` & `:4173`) -> PASS.
5. Chạy `SearchBE/main.py benchmark-k-menu` cho toàn bộ `371` VFX -> lưu báo cáo tại `G:\VFX_Search_UE5_Data\Database\benchmark_k_menu_371_report.md` (`99.2% Strict@1`, `100.0% Strict@3`, `0.996 MRR@5` ở `S30/K70`).
6. Sau khi tắt máy và bật lại, có thể mở ngay **Web 3D Studio** + **SearchBE** bằng `Start_WebVFX_Studio.bat`.
