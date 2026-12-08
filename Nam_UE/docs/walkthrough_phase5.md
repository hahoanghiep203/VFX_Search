# Walkthrough — Giai đoạn 5: Nâng cấp 3D Learning, `K-Overlay`, So sánh 2 VFX & Di chuyển Data sang `G:`

## 1. Di chuyển Dữ liệu sang `G:\VFX_Search_UE5_Data`
- Di chuyển và kiểm tra toàn vẹn **`14,589` file (`507,908,784` bytes)** sang `G:\VFX_Search_UE5_Data`, tạo NTFS Directory Junction tại `F:\Docs\VFX_Search_UE5\VFXData`.
- Cập nhật `VFX_DATA_DIR=G:\VFX_Search_UE5_Data` trong [SearchBE/.env](file:///f:/Docs/VFX_Search_UE5/SearchBE/.env), [search_server.py](file:///f:/Docs/VFX_Search_UE5/SearchBE/search_server.py), [main.py](file:///f:/Docs/VFX_Search_UE5/SearchBE/main.py), và `VFXDataPath=G:/VFX_Search_UE5_Data` trong [DefaultEditorPerProjectUserSettings.ini](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Config/DefaultEditorPerProjectUserSettings.ini).

## 2. Tính năng & Tối ưu Giai đoạn 5
- **[search_server.py](file:///f:/Docs/VFX_Search_UE5/SearchBE/search_server.py)**: Bổ sung `has_particles` trong `/search` và trả kèm chuỗi `frames` telemetry đầy đủ của từng emitter trong `/effect/<id>`.
- **[ThreeVfxViewport.tsx](file:///f:/Docs/VFX_Search_UE5/WebFE/src/components/ThreeVfxViewport.tsx)**:
  - **Stateless / Volume Fallback**: Tự động dựng khối 3D mờ theo AABB & `emissive` cho 11/45 hệ thống ít/không có sprite particles (`NS_Boundary`, `NS_HitDissolve`, ...).
  - **`K-Overlay`**: Nút bật/tắt khung AABB (xanh) + mũi tên vector vận tốc trụ (vàng) ngay trong không gian 3D.
- **[KAnalyticsPanel.tsx](file:///f:/Docs/VFX_Search_UE5/WebFE/src/components/KAnalyticsPanel.tsx)** & **[ReferencePreviewPanel.tsx](file:///f:/Docs/VFX_Search_UE5/WebFE/src/components/ReferencePreviewPanel.tsx)**:
  - Sub-tab **`Phân tích K & Học`**: Đồ thị SVG đồng bộ playhead (`Số hạt`, `Tốc độ m/s`, `Cỡ m`), vận tốc trụ `[r, z, θ]`, và gợi ý cách dựng emitter/renderer/lực trong UE5 Niagara.
  - Preload/cache ảnh UE5 Reference theo góc nhìn đang chọn để tránh fetch lại khi phát lặp.
- **[App.tsx](file:///f:/Docs/VFX_Search_UE5/WebFE/src/App.tsx)**, **[SearchSidebar.tsx](file:///f:/Docs/VFX_Search_UE5/WebFE/src/components/SearchSidebar.tsx)** & **[PlaybackControlsBar.tsx](file:///f:/Docs/VFX_Search_UE5/WebFE/src/components/PlaybackControlsBar.tsx)**:
  - Chọn mặc định lúc mở Web là hiệu ứng giàu hạt 3D (`NS_FireworkBurst`).
  - **Dual Compare Mode**: Ghim 2 hiệu ứng cạnh nhau trên 2 khung 3D đồng bộ + thanh chỉ số Peak (`emitters`, `Peak hạt`, `Peak m/s`).
  - Bổ sung `id`/`name` cho các form input và badge `whitespace-nowrap`.
- **[vite.config.ts](file:///f:/Docs/VFX_Search_UE5/WebFE/vite.config.ts)**: Tách chunk `three` riêng (`471.03 kB`), build không còn cảnh báo.
- **[SVFXSearchPanel.cpp](file:///f:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/UI/SVFXSearchPanel.cpp)**: Thu gọn phần `Batch Capture & Indexing Pipeline` vào `SExpandableArea` đóng mặc định để tiết kiệm chiều cao khi dock tab trong Unreal Editor.
- **[Start_WebVFX_Studio.bat](file:///f:/Docs/VFX_Search_UE5/Start_WebVFX_Studio.bat)**: Script 1-click bật `SearchBE` (`:8008`) + `WebFE` (`:4173`) và mở trình duyệt.

## 3. Kết quả Kiểm thử Đã Xác minh
| Hạng mục | Kết quả | Chi tiết đo được |
| :--- | :--- | :--- |
| **UE5 C++ Build (`-NoUBA`)** | **PASS** | `SVFXSearchPanel.cpp` biên dịch thành công (`4/4` actions, `26.31s`, `exit code 0`). |
| **SearchBE Unit Tests** | **PASS** | `unittest discover -s SearchBE/tests -v` -> **`4/4 OK`** (`0.919s`). |
| **WebFE Production Build** | **PASS** | `tsc -b && vite build` -> `index` (`213.92 kB`) + `three` (`471.03 kB`) + PWA `dist/sw.js` (`2.79s`, `0` warning). |
| **Chrome E2E (`http://localhost:4173/`)** | **PASS** | Kiểm chứng đủ `K-Overlay`, `Phân tích K & Học`, Volume Fallback (`NS_Boundary`), Dual Compare (`NS_Fire` vs `NS_Explosion`), Mobile (`390x844`), `0` console error/warning, `0` lỗi network (`4xx`/`5xx`). |
