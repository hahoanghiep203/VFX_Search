# Walkthrough — Giai đoạn 2A: Tối ưu 2-Pass & Chuẩn hóa Audit/Benchmark UE5

## 1. Các thay đổi đã thực hiện

### 1.1. Tối ưu `convert_be.py` chạy 2-Pass
- **[convert_be.py](file:///F:/Docs/VFX_Search_UE5/SearchBE/convert_be.py)**:
  - Thêm cờ `compute_embedding: bool = True` cho `_convert_multik_to_stage2` và `_convert_stage1_to_stage2`.
  - Tái cấu trúc `run_conversion(...)` thành 2 lượt tách biệt:
    - **Pass 1**: Chạy VLM (`gemma4:12b`) sinh mô tả cho toàn bộ hiệu ứng và lưu tạm `PerEffect/*.json`, giúp model vision giữ nguyên trên VRAM RTX 4060 8GB.
    - **Pass 2**: Chạy nối tiếp `qwen3-embedding:4b` cho toàn bộ các hiệu ứng vừa xử lý, tránh tráo VRAM giữa hai model sau mỗi hiệu ứng.
  - Nâng cấp `--resume-existing`: nếu file `PerEffect/*.json` đã có `S.description` từ Pass 1 nhưng `S.embedding` còn trống (do ngắt giữa chừng), hệ thống bỏ qua VLM và đưa thẳng vào Pass 2.

### 1.2. Chuẩn hóa bộ Cleanup, Image Audit & Benchmark sang UE5 Niagara
- **[analyze_vfxdata_cleanup.py](file:///F:/Docs/VFX_Search_UE5/SearchBE/benchmark/analyze_vfxdata_cleanup.py)**:
  - Hỗ trợ `--multik-dir`, `--frames-dir`, `--output-dir` và tự nhận diện `VFXData/NiagaraK`.
  - Đếm ảnh `.jpg`/`.jpeg` bên cạnh `.png`, nhận diện đường dẫn Unreal (`/Game/...`, `/Niagara/...`) không báo lỗi `missing_prefab_source` giả.
  - Xử lý đúng đặc thù UE5: burst ngắn kết thúc sớm (`1 <= len(frames) <= captureFrameCount`) và `Stateless` emitter có `SimCache` rỗng nhưng ảnh `.jpg` render đầy đủ.
- **[analyze_vfx_images.py](file:///F:/Docs/VFX_Search_UE5/SearchBE/benchmark/analyze_vfx_images.py)**:
  - Hỗ trợ đọc header & thống kê pixel cho ảnh `.jpg`/`.jpeg` qua Pillow (`rgb.tobytes()`) bên cạnh `.png`.
- **13 script benchmark trong [SearchBE/benchmark/](file:///F:/Docs/VFX_Search_UE5/SearchBE/benchmark)**:
  - Sửa toàn bộ đường dẫn mặc định cũ `"Search BE/..."` và `"Unity CLI/VFXData/..."` sang `"SearchBE/benchmark_artifacts..."` và `"VFXData/..."`.

### 1.3. Mở rộng Unit Tests
- **[test_niagara_pipeline.py](file:///F:/Docs/VFX_Search_UE5/SearchBE/tests/test_niagara_pipeline.py)**: Bổ sung `test_two_pass_conversion_order_and_resume` và `test_ue5_cleanup_and_image_audit_jpg`.

---

## 2. Kết quả Kiểm thử Đã Xác minh

| Hạng mục | Kết quả | Chi tiết đo được |
| :--- | :--- | :--- |
| **Python Unit Tests** | **PASS (4/4)** | `unittest discover -s SearchBE/tests -v` -> `Ran 4 tests in 1.090s OK` (không còn cảnh báo). |
| **UE5 Cleanup Smoke Audit (7 mẫu)** | **PASS (7/7 keep)** | `analyze_vfxdata_cleanup.py --multik-dir VFXData\NiagaraK` -> `multiKFileCount: 7`, `orphanFrameFolderCount: 0`, `statusCounts: {"keep": 7}`. |
| **UE5 Image Smoke Audit (7 mẫu)** | **PASS** | `analyze_vfx_images.py --vfxdata VFXData --view 0 --expected-views 8 --decode-content` -> `keep: 6`, `review_candidate: 1` (`MinimalLightweight` bị phát hiện đúng là `static_or_duplicate_view`). |

---

## 3. Việc tiếp theo (Giai đoạn 2B)

1. Nạp bộ Niagara VFX thật (`UNiagaraSystem`) vào [VFXSearchHost/Content/VFX](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Content/VFX) theo 4 tiêu chí trong kế hoạch (đúng Niagara UE5.x, đa dạng 30–120+ hiệu ứng, tự kích hoạt trong 5s, chuyển/migrate vào `/Game/VFX`).
2. Báo lại sau khi nạp xong để tiến hành dọn 7 mẫu template cũ, Capture `/Game/VFX`, chạy Audit, Convert (`--exclude-name-hint`) và Benchmark Prompt × K-Menu (`normal,qwen`).
