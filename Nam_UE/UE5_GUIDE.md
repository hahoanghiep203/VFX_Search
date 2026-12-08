# Hướng dẫn Unreal Engine 5.8 & Kiến trúc Dự án VFX Search (`VFXSearchHost`)

Tài liệu này giúp bạn nắm nhanh cách vận hành **Unreal Engine 5 (UE 5.8.4)** nói chung và hiểu rõ toàn bộ cấu trúc, luồng dữ liệu, giao diện của dự án **VFX Search** hiện tại trước khi chạy các bước nâng cấp AI thật và nạp thư viện VFX.

---

## Phần 1: Unreal Engine 5 hoạt động như thế nào?

Nếu bạn đã từng làm việc với **Unity**, bảng đối chiếu nhanh dưới đây sẽ giúp bạn hình dung ngay các khái niệm cốt lõi của Unreal Engine 5:

| Khái niệm trong Unity | Khái niệm tương đương trong Unreal Engine 5 | Ý nghĩa thực tế |
| :--- | :--- | :--- |
| Project Folder + `ProjectSettings` | Tệp **`.uproject`** + thư mục `Config/` (`.ini`) | Định nghĩa phiên bản Engine (`5.8`), các Module C++ và Plugin được bật. |
| `Assets/` | **`Content/`** (đường dẫn ảo `/Game/...`) | Chứa toàn bộ asset nhị phân `.uasset` (VFX, Material, Texture, Mesh...) và map `.umap`. |
| `Scene` (`.unity`) | **Level** (`.umap`) | Môi trường 3D đang mở trong Editor để đặt và chạy thử các đối tượng. |
| `GameObject` | **Actor** (`AActor`) | Mọi thực thể có thể đặt vào Level (ví dụ `ANiagaraActor` chứa hiệu ứng). |
| `MonoBehaviour` / `Component` | **Component** (`UActorComponent`) | Thành phần gắn vào Actor (ví dụ `UNiagaraComponent` gắn trong `ANiagaraActor`). |
| `Prefab` / `ScriptableObject` | **Asset** (`.uasset`, Blueprint, `UNiagaraSystem`) | Tài nguyên lưu trong Content Browser; kéo vào Level sẽ sinh ra một Actor thực thể. |
| `Library/` | `Intermediate/`, `Binaries/`, `DerivedDataCache/`, `Saved/` | Cache biên dịch C++, shader và log; có thể sinh lại được khi build. |
| `ParticleSystem` (Shuriken) | **Niagara System (`UNiagaraSystem`)** | Hệ thống hiệu ứng hạt hiện đại của UE5 (thay thế Cascade cũ). |
| `EditorWindow` (IMGUI / UI Toolkit) | **Slate** (`SDockTab`, `SCompoundWidget`) + `UEditorSubsystem` | Hệ thống vẽ giao diện Editor bằng C++ và các dịch vụ chạy ngầm trong Editor. |

### 1.1. Hệ tọa độ & Đơn vị trong UE5 (Quan trọng với VFX Search)
- **Trục tọa độ**: UE5 sử dụng hệ tọa độ tay trái **Z-up** (**X** hướng tới trước, **Y** sang phải, **Z** hướng thẳng lên trời). *(Khác với Unity là Y-up.)*
- **Đơn vị đo**: Mặc định trong UE5 là **centimet (`cm`)**, tức `100 Unreal Units = 1 mét`.
  - Khi dự án `VFXSearch` xuất dữ liệu động học `NiagaraK v2`, plugin tự nhân `0.01` để chuẩn hóa toàn bộ vị trí, AABB và vận tốc về **mét (`m`)** và **m/s**.

### 1.2. Các vùng chính trên giao diện Unreal Editor 5.8.4
Khi mở [VFXSearchHost.uproject](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/VFXSearchHost.uproject), cửa sổ Editor gồm 4 khu vực chính:
1. **Level Viewport (Chính giữa)**: Khung nhìn 3D của Level hiện tại.
   - **Di chuyển camera**: Giữ **Chuột phải** và nhấn `W / A / S / D` (bay tới/lùi/trái/phải), `Q / E` (hạ xuống / nâng lên), lăn con lăn chuột để đổi tốc độ bay.
   - **Phóng tới vật thể**: Chọn 1 Actor rồi bấm phím **`F`** để camera focus vào đúng vị trí hiệu ứng.
   - **Chỉnh vị trí/xoay/tỉ lệ**: Phím **`W`** (Move), **`E`** (Rotate), **`R`** (Scale), **`Ctrl + Z`** (Undo).
2. **Outliner (Góc trên bên phải)**: Danh sách toàn bộ Actor đang có trong Level (ánh sáng, camera, hay các `ANiagaraActor` bạn vừa Spawn).
3. **Details (Góc dưới bên phải)**: Hiển thị và cho phép chỉnh sửa thuộc tính của Actor hoặc Asset đang chọn (ví dụ thông số `NiagaraComponent`).
4. **Content Browser (Phía dưới hoặc bấm `Ctrl + Space` / `Content Drawer`)**: Trình quản lý tệp tài nguyên của dự án.
   - Đường dẫn gốc **`All -> Content`** trong Content Browser tương ứng với đường dẫn nội bộ **`/Game/`** (trên ổ đĩa là `VFXSearchHost/Content/`).
   - **Mẹo quan trọng**: Nhấn nút **Settings** (biểu tượng bánh răng ở góc phải Content Browser) và tick chọn **Show Engine Content** + **Show Plugin Content** nếu bạn muốn xem các asset mẫu có sẵn của Engine (như thư mục `/Niagara/DefaultAssets/Templates/Systems/`).

### 1.3. Hệ thống hiệu ứng Niagara (`UNiagaraSystem`) hoạt động ra sao?
- Một hiệu ứng hoàn chỉnh trong UE5 là một tài sản **`UNiagaraSystem`**. Khi kéo vào Level, Unreal tạo ra một `ANiagaraActor` chứa `UNiagaraComponent` chạy hệ thống đó.
- Bên trong 1 `UNiagaraSystem` có thể gồm nhiều **Emitter** (`FNiagaraEmitterHandle`, có thể bật/tắt độc lập):
  - **Standard Emitter**: chạy mô phỏng trên **CPU (`CPUSim`)** hoặc **GPU (`GPUComputeSim`)**.
  - **Stateless (Lightweight) Emitter**: chế độ emitter nhẹ mới trong UE 5.x (không chạy stack mô phỏng phức tạp).
- Mỗi Emitter gắn với một hoặc nhiều **Renderer** quyết định hình thức hiển thị: **Sprite** (hạt 2D/billboard), **Ribbon** (dải vệt/tia), **Mesh** (lưới 3D như sóng xung kích/mảnh vỡ), **Light** (ánh sáng), **Decal**.
- **`UNiagaraSimCache`**: là tính năng ghi lại toàn bộ trạng thái hạt theo từng khung hình (vị trí, vận tốc, kích thước, màu sắc, bounding box) bất kể emitter chạy trên CPU, GPU hay Stateless. Dự án của bạn dùng chính `UNiagaraSimCache` để trích xuất thông số vật lý mà không cần viết bộ đọc riêng cho từng loại component.

---

## Phần 2: Giải thích Dự án `VFX_Search_UE5` trong Unreal Engine hiện tại

Dự án được tổ chức thành 3 lớp phối hợp chặt chẽ giữa **Unreal Engine 5.8.4 (C++)**, **Dữ liệu trung gian (`VFXData`)** và **AI Backend Python (`SearchBE`)**:

```mermaid
flowchart LR
    subgraph UE["Unreal Editor 5.8.4 (VFXSearchHost)"]
        CB["Content Browser<br/>(/Game/VFX hoặc Templates)"]
        UI["Tab Slate: Tools -> VFX Search (Niagara)<br/>(SVFXSearchPanel & SVFXResultCard)"]
        CAP["VFXBatchCaptureSubsystem<br/>(FPreviewScene + UNiagaraSimCache)"]
        BE_SUB["VFXBackendSubsystem<br/>(HTTP Client + Quản lý tiến trình Python)"]
        VP["Level Viewport<br/>(Spawn / Drag & Drop ANiagaraActor)"]
    end

    subgraph DATA["VFXData/ (Ổ đĩa chung)"]
        NK["NiagaraK/*.json<br/>(Telemetry v2.0-niagara)"]
        FR["Frames/ & Previews/*_strip.jpg<br/>(8 góc nhìn + Contact Sheet 4x4)"]
        DB["Database/database.niagara.json<br/>(Vector S + Đặc trưng K)"]
    end

    subgraph PY["SearchBE/ (.venv Python 3.13)"]
        CONV["main.py convert (convert_be.py)"]
        SERV["main.py serve (:8008)"]
        AI["Ollama Local<br/>(gemma4 VLM + qwen3-embedding)"]
    end

    CB -->|"1. Quét UNiagaraSystem"| CAP
    CAP -->|"2. Ghi JSON & Ảnh"| NK
    CAP -->|"2. Render 8 views & 4x4 strip"| FR
    NK --> CONV
    FR --> CONV
    CONV <-->|"3. Sinh mô tả S & Embedding"| AI
    CONV -->|"4. Xuất chỉ mục"| DB
    DB --> SERV
    UI <-->|"5. HTTP /search, /infer-k, /reload-db"| BE_SUB
    BE_SUB <-->|"http://127.0.0.1:8008"| SERV
    SERV <-->|"Query Embedding & Text->K"| AI
    UI -->|"6. Spawn / Locate / Drag & Drop"| VP
```

### 2.1. Cấu trúc các thành phần trong Repository
1. **Host Project (`VFXSearchHost/`)**:
   - [VFXSearchHost.uproject](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/VFXSearchHost.uproject): Khai báo `EngineAssociation: "5.8"` và bật 4 plugin cần thiết: `Niagara`, `NiagaraSimCaching`, `EditorScriptingUtilities`, `VFXSearch`.
   - `Content/VFX/`: Nơi chứa thư viện `UNiagaraSystem` của dự án (`/Game/VFX`). **Hiện tại thư mục này đang trống**, chờ bạn nạp các pack VFX thật ở bước sau.
2. **Editor Plugin (`VFXSearchHost/Plugins/VFXSearch/`)**:
   - Khai báo tại [VFXSearch.uplugin](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/VFXSearch.uplugin) với module `VFXSearchEditor` (`Type: Editor` — chỉ chạy trong Unreal Editor, không đóng gói vào game runtime).
   - **Đăng ký Menu**: [VFXSearchEditorModule.cpp](file:///F:/Docs/VFX_Search_UE5/VFXSearchHost/Plugins/VFXSearch/Source/VFXSearchEditor/Private/VFXSearchEditorModule.cpp) gắn mục **`VFX Search (Niagara)`** vào thanh menu **`Tools`** của Unreal Editor.
   - **Trích xuất Telemetry (`NiagaraTelemetryExtractor`)**: Đọc `UNiagaraSimCache` và duyệt đồng nhất các emitter (`Standard` & `Stateless`), xuất vận tốc hệ tọa độ trụ `[v_radial, v_axial, v_angular]` (m/s, trục Z), `meanSpeed`, `avgScale`, `aabb`, `emissive`, `alpha`, `count`. Nhờ vận tốc trụ, các vụ nổ tỏa tròn 360° hoặc vòng xoáy đối xứng không bị triệt tiêu tổng vector về `0`.
   - **Chụp đa góc nhìn cô lập (`NiagaraMultiViewCapture` & `VFXBatchCaptureSubsystem`)**: Tạo một `FPreviewScene` tách biệt hoàn toàn khỏi Level bạn đang mở, chạy mô phỏng theo bước thời gian cố định (`SimulationDuration = 5.0s`, `8 FPS`), chụp `8` góc quay bằng `USceneCaptureComponent2D` (`512×512`, JPG q85) vào `VFXData/Frames/`, rồi ghép thành ảnh lưới `4×4` `VFXData/Previews/<Tên>_strip.jpg`.
   - **Quản lý Server Backend (`VFXBackendSubsystem`)**: Khi mở tab VFX Search, plugin tự tìm Python trong `.venv\Scripts\python.exe` và tự khởi chạy [search_server.py](file:///F:/Docs/VFX_Search_UE5/SearchBE/search_server.py) trên `http://127.0.0.1:8008` (nếu `bAutoStartBackend = true`).
   - **Giao diện Tìm kiếm (`SVFXSearchPanel` & `SVFXResultCard`)**:
     - **Hàng trên (Pipeline & Backend)**: Hiển thị trạng thái kết nối `Backend`, ô nhập `Niagara Folder` (mặc định `/Game/VFX`), và các nút **Capture & Update Index**, **Cancel**, **Reload DB**, **Restart Backend**.
     - **Hàng giữa (Query & S/K Slider)**: Ô mô tả truy vấn tự nhiên, nút **Search**, nút **Suggest K Filters** (tự trích bộ lọc K từ câu chữ), và thanh trượt điều chỉnh tỷ lệ trọng số **Semantic (S) ↔ Kinematic (K)**.
     - **K-Menu Structured Behavioral Filters**: Vùng gập/mở cho phép lọc chính xác theo `Shape`, `Role`, `Duration`, `Speed`, `Motion`, `Color`, `CountCurve`, `ComponentCount` và các `Tags` (`type`, `element`, `motion`, `shape`, `color`, `speed`).
     - **Lưới kết quả (`SVFXResultCard`)**:
       - Rê chuột vào ảnh thẻ để xem **flipbook động 8 FPS** chạy qua 16 ô (`4×4`) của file `*_strip.jpg`.
       - Nút **Spawn**: Đặt ngay một `ANiagaraActor` cách camera Level Viewport `400 cm` (`4 m`), tự kích hoạt hiệu ứng và hỗ trợ `Ctrl + Z` để Undo.
       - Nút **Locate**: Tự mở và highlight đúng tài sản `UNiagaraSystem` trong Content Browser.
       - **Drag & Drop**: Nhấn giữ chuột trái vào thẻ và kéo thả thẳng vào bất kỳ vị trí nào trong Level Viewport.
3. **Python Search Backend (`SearchBE/`) & Dữ liệu (`VFXData/`)**:
   - Đọc cài đặt tại [SearchBE/.env](file:///F:/Docs/VFX_Search_UE5/SearchBE/.env) và chạy trên môi trường `.venv`.
   - Khi chuyển đổi (`convert`), AI Vision đọc lưới `4×4` để viết mô tả hình ảnh (`S.description`) + embedding ngữ nghĩa (`S.embedding`), kết hợp cùng thẻ động học (`K.tags`) suy luận từ JSON `NiagaraK` để tạo [database.niagara.json](file:///F:/Docs/VFX_Search_UE5/VFXData/Database/database.niagara.json).

### 2.2. Trạng thái hiện tại trên phiên UE 5.8.4 bạn đang mở
- Trong phiên chạy kiểm thử trước đó, commandlet đã capture sẵn **7 mẫu Niagara template mặc định của Engine** (`/Niagara/DefaultAssets/Templates/Systems/...`: `AttributeReaderTrails`, `DirectionalBurst`, `DirectionalBurstLightweight`, `FountainLightweight`, `MinimalLightweight`, `RadialBurst`, `SimpleExplosion`) vào `VFXData/`.
- Server `SearchBE` hiện **đang chạy** trên cổng `8008` với 7 bản ghi này, nhưng phần mô tả ngữ nghĩa hiện tại vẫn là dữ liệu `--provider mock` (chưa chạy qua Ollama VLM thật), và `Content/VFX` của project chưa có asset riêng.

---

## Phần 3: Thực hành nhanh trên cửa sổ UE 5.8.4 đang mở (Trước khi chạy kế hoạch)

Bạn có thể thử ngay các thao tác sau trong Unreal Editor để làm quen giao diện trước khi chúng ta bắt đầu Giai đoạn 1:

1. **Mở bảng VFX Search**:
   - Trên thanh menu trên cùng của Unreal Editor, chọn **`Tools` -> `VFX Search (Niagara)`**.
   - Bạn có thể kéo tab mới mở gắn (dock) cạnh Content Browser hoặc Outliner cho tiện quan sát.
   - Quan sát dòng **`Backend:`** ở góc trên bên trái của tab xem đã hiện kết nối `7` records chưa.
2. **Thử tìm kiếm và thao tác với Level**:
   - Gõ thử `radial burst` hoặc `fountain` vào ô tìm kiếm và bấm **Search**.
   - Rê chuột lên ảnh kết quả để xem **flipbook preview** chuyển động.
   - Bấm **Spawn** trên một thẻ -> hiệu ứng sẽ xuất hiện ngay trước mặt camera trong **Level Viewport** và hiện tên trong bảng **Outliner**; bấm **`Ctrl + Z`** để thử Undo.
   - Thử kéo thả (Drag & Drop) một thẻ kết quả từ bảng `VFX Search` vào **Level Viewport**.
   - *(Lưu ý với nút **Locate** trên 7 mẫu template hiện tại)*: Vì 7 mẫu này nằm trong thư mục Engine (`/Niagara/...`), nếu Content Browser đang ẩn tài nguyên Engine, bạn hãy bấm biểu tượng **Settings** ở góc phải Content Browser -> bật **Show Engine Content** & **Show Plugin Content** rồi bấm **Locate** để thấy asset được trỏ tới.
3. **Xem nơi cấu hình Plugin trong Unreal Editor**:
   - Vào **`Edit` -> `Project Settings...`**, cuộn xuống mục **`Plugins`** bên trái và chọn **`VFX Search (Niagara)`**.
   - Đây là nơi chứa các thiết lập mặc định như `Default Niagara Folder` (`/Game/VFX`), `Simulation Duration` (`5.0`), `Server Port` (`8008`), `Vision Provider` (`ollama`), `Vision Model` (nơi sẽ đổi sang `gemma4:31b-it-q4_K_M` ở Giai đoạn 1).
4. **Cách nạp pack VFX từ Fab / Marketplace hoặc project khác vào `/Game/VFX` (cho Giai đoạn 2)**:
   - **Từ Epic Games Launcher / Fab**: Chọn pack Niagara VFX -> bấm **Add to Project** -> chọn `VFXSearchHost` (phiên bản 5.8) -> sau đó trong Content Browser có thể dời hoặc giữ thư mục VFX trong `Content/VFX` (hoặc nhập thẳng đường dẫn thư mục chứa Niagara vào ô `Niagara Folder` trên tab `VFX Search`).
   - **Từ project UE5 có sẵn**: Mở project nguồn -> chuột phải vào thư mục VFX trong Content Browser -> chọn **`Asset Actions` -> `Migrate...`** -> trỏ đích tới `F:\Docs\VFX_Search_UE5\VFXSearchHost\Content\VFX\`.

---

> Khi bạn đã đọc qua tài liệu này và sẵn sàng tiếp tục, hãy xác nhận để tôi tiến hành **Giai đoạn 1** trong kế hoạch (bật Ollama, đồng bộ `.env` sang `gemma4:31b-it-q4_K_M` + `qwen3-embedding:4b`, chuyển 7 mẫu template sang dữ liệu AI thật và khởi động lại backend).
