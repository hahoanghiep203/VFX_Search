# Walkthrough — Giai đoạn 2B: Nạp `NiagaraExamples`, Audit, Convert 2-Pass & Benchmark S+K

## 1. Dữ liệu Thư viện Đã Nạp & Kiểm toán
- **Nguồn**: Gói **Niagara Examples Pack** (chính chủ Epic Games từ Fab) tại [VFXSearchHost/Content/NiagaraExamples](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Content/NiagaraExamples) (`67` asset `NS_*.uasset`, tương thích chạy tốt trên UE 5.8.4).
- **Capture headless (`VFXCapture`)**:
  - Đã dọn `7` mẫu engine template cũ khỏi `VFXData/` để đảm bảo bộ dữ liệu thuần túy `/Game/NiagaraExamples`.
  - Capture thu được `59` hệ thống (riêng `NS_ExplosionRoil` thuộc nhóm Grid3D sprite baker lỗi tham số do không bật plugin NiagaraFluids).
- **Kiểm toán & Lọc sạch (`analyze_vfxdata_cleanup.py` + kiểm tra pixel JPG)**:
  - Loại bỏ `14` capture rỗng/utility (`max_luma <= 22` trên toàn bộ 320 frame hoặc asset debug): `NS_Bubble_Burst`, `NS_BulletTracer`, `NS_ExplosionRoil`, `NS_Footstep_Bubbles`, `NS_NDC_Footsteps*`, `NS_NDC_Impacts`, `NS_RocketTrail`, `NS_SimpleRibbonTrail`, `NS_SmokePuffLight`, `NS_Smoke_Plume`, `NS_SubUV_Utilities`, `NS_TestSprite`.
  - Giữ lại **`45` hiệu ứng Niagara hiển thị rõ** (`keep: 45/45`, `orphanFrameFolderCount: 0`).

---

## 2. Tối ưu & Convert 2-Pass Chống Rò Rỉ Tên (`--exclude-name-hint`)
- Cập nhật [convert_be.py](file:///F:/Docs/VFX_Search_UE5/SearchBE/convert_be.py):
  - Hỗ trợ `thinkingConfig: {"thinkingLevel": "MINIMAL"}` + lọc bỏ phần `thought` cho `google_ai_studio`.
  - Chuyển Ollama VLM sang `/api/chat` với `"think": False` kết hợp contact sheet `time-rows` (`64` frame: 8 góc × 8 thời điểm), giảm thời gian từ ~3 phút/hiệu ứng xuống ~10–12 giây/hiệu ứng.
- Chạy Convert 2-pass với `gemma4:12b` (Pass 1) + `qwen3-embedding:4b` (Pass 2) + `--exclude-name-hint`:
  - **45/45** hiệu ứng thành công ngay lượt 1 (`~8` phút tổng cộng), xuất [database.niagara.json](file:///F:/Docs/VFX_Search_UE5/VFXData/Database/database.niagara.json) (`dim: 2560`).
  - Nạp nóng vào server `SearchBE` (`http://127.0.0.1:8008/reload-db` -> `records: 45`).

---

## 3. Kết quả Benchmark Prompt × K-Menu (`45` hiệu ứng × `405` tổ hợp truy vấn)

Báo cáo đầy đủ: [benchmark_prompt_k_niagara_v2.summary.md](file:///F:/Docs/VFX_Search_UE5/SearchBE/benchmark_artifacts/benchmark_prompt_k_niagara_v2.summary.md)

| Embedding | Chế độ (`wS / wK`) | Strict@1 | Strict@3 | MRR@5 | Ghi chú |
| :--- | :--- | ---: | ---: | ---: | :--- |
| `normal` (hash) | `S-only` (`1.0 / 0.0`) | 0.711 | 0.748 | 0.737 | `51.61s` tổng |
| `normal` (hash) | `S50 / K50` (`0.5 / 0.5`) | 0.941 | 0.998 | 0.965 | |
| `normal` (hash) | `S30 / K70` (`0.3 / 0.7`) | 0.951 | 1.000 | 0.972 | |
| **`qwen` (`qwen3-embedding:4b`)** | `S-only` (`1.0 / 0.0`) | 0.719 | 0.763 | 0.739 | Mức `s-simple` chỉ đạt `0.156` |
| **`qwen` (`qwen3-embedding:4b`)** | `K-only` (`0.0 / 1.0`) | 0.896 | 0.993 | 0.943 | |
| **`qwen` (`qwen3-embedding:4b`)** | `S70 / K30` (`0.7 / 0.3`) | 0.874 | 0.956 | 0.917 | |
| **`qwen` (`qwen3-embedding:4b`)** | `S50 / K50` (`0.5 / 0.5`) | 0.941 | 0.998 | 0.967 | |
| **`qwen` (`qwen3-embedding:4b`)** | **`S30 / K70` (`0.3 / 0.7`)** | **0.956** | **1.000** | **0.977** | `s-simple__k-full` đạt `0.911` Strict@1 / `1.000` Strict@3 |

**Nhận xét chính:**
- Mô hình lai **S30 / K70** kết hợp `qwen3-embedding:4b` đạt **95.6% Strict@1**, **100% Strict@3** và **0.977 MRR@5** ngay cả khi đã bật `--exclude-name-hint` (không rò rỉ tên asset).
- Khi truy vấn người dùng ngắn (`s-simple`), `S-only` chỉ đạt `15.6%`, nhưng khi phối hợp bộ lọc K-Menu (`S30/K70`) tăng vọt lên **91.1% Strict@1** (`100%` Top-3).
- Tốc độ tìm kiếm trung bình đo được trong benchmark: **`0.0153s` / truy vấn** (với query embedding đã cache).

---

## 4. Việc bạn có thể trải nghiệm ngay trong Unreal Editor 5.8.4
1. Mở [VFXSearchHost.uproject](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/VFXSearchHost.uproject) -> vào **`Tools -> VFX Search (Niagara)`**.
2. Server `SearchBE` đã sẵn sàng với **45 hiệu ứng `NiagaraExamples`** (bấm **Reload DB** nếu mở Editor sau).
3. Thử tìm kiếm (`"orange dirt explosion debris"`, `"electric shock"`, `"fire"`...), kết hợp **K-Menu filters** (`Shape`, `Motion`, `Color`, `type:`...), **Hover Flipbook**, **Spawn** (`Ctrl+Z`), **Locate** và **Drag & Drop** thẳng vào Level!
