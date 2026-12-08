# Kế hoạch Phase 12 — Public Website (Hybrid HTTP Ref + Single-UE5 Multi-Session Live 3D)

## 1. Mục tiêu & Kiến trúc chốt

Cho phép người dùng từ xa (qua Internet) truy cập `Niagara VFX 3D Studio` với **2 chế độ tối ưu GPU**:
1. **Mặc định (Hybrid HTTP — 0 tốn GPU, chịu tải nhiều người dùng)**:
   - Người dùng vào web có thể **tìm kiếm S+K**, xem **mô tả Gemma 4**, **phân tích K**, và xem **`UE5 Ref` 360° (`40×8` frame + Timeline `F0..F39`)** hoàn toàn qua HTTP tĩnh (`/api`, `/vfxdata`).
   - Không tự động mở luồng WebRTC khi mới tải trang.
2. **Khi bấm "Mở Live 3D View" (Single-UE5 Multi-Session — Cách 2)**:
   - Chạy **tất cả các phiên trong 1 process `UE5 Live Studio` duy nhất** (tiết kiệm VRAM, khởi tạo phiên < 0.5s).
   - Mỗi người dùng được cấp 1 `sessionId` gắn với 1 `slotIndex` (`0 .. MAX_LIVE_SESSIONS - 1`, ví dụ tối đa `4` slot đồng thời).
   - Mỗi slot nằm tại tọa độ cách biệt **`Spatial Offset = (slotIndex * 50000cm, 0, 0)`** (`500m`), có `AVFXStudioCameraPawn` + `RT 1280×720` + `IPixelStreaming2Streamer` (`streamerId = "session_<slot>"`) riêng.
   - Nếu hết slot GPU, người mới vẫn xem được `UE5 Ref` bình thường kèm thông báo hàng đợi.

```mermaid
flowchart LR
  Users["Remote Users (Internet)"] -->|"HTTPS :443 (Cloudflare Tunnel / Caddy)"| Proxy["Nginx / Caddy Reverse Proxy (:4173)"]
  Proxy -->|"/"| Dist["WebFE Static (dist/)"]
  Proxy -->|"/api/* & /vfxdata/*"| SearchBE["SearchBE (:8008) + Session Pool Manager"]
  Proxy -->|"/ue5/*"| UE5Http["UE5 Control HTTP (:8009)"]
  Proxy -->|"/ps-ws?streamerId=session_k"| UE5Sig["UE5 PixelStreaming2 Signalling (:8089)"]
  Users <-->|"WebRTC UDP/TLS (STUN + TURN)"| UE5Sig
  subgraph UE5Single ["1 Process UE5.8 Live Studio"]
    UE5Sig --> S0["Slot 0 @ X=0m (Cam + RT + Streamer)"]
    UE5Sig --> S1["Slot 1 @ X=500m (Cam + RT + Streamer)"]
    UE5Sig --> S2["Slot 2 @ X=1000m (Cam + RT + Streamer)"]
    UE5Sig --> S3["Slot 3 @ X=1500m (Cam + RT + Streamer)"]
  end
```

---

## 2. Các phần việc chi tiết

### Phần A — `SearchBE`: Quản lý Session Pool & Heartbeat
- **Files**: `SearchBE/search_server.py` (hoặc module mới `SearchBE/live_sessions.py`).
- **API mới**:
  - `POST /live/session/acquire`: Cấp phát `sessionId` và `slotIndex` (`0..MAX_SLOTS-1`, mặc định `4`), trả về `{ ok, sessionId, slotIndex, streamerId, expiresAt }` hoặc `{ ok: false, busy: true, activeCount, maxSlots }`.
  - `POST /live/session/heartbeat`: Gia hạn TTL (mỗi 20s từ client).
  - `POST /live/session/release`: Thu hồi slot ngay khi người dùng tắt Live 3D View hoặc đóng tab (`navigator.sendBeacon`).
  - Background reaper: Tự thu hồi slot nếu quá **3–5 phút** không có heartbeat và gửi `clearSession` xuống UE5 `:8009`.

---

### Phần B — `UE5.8 C++`: Single-Process Multi-Session (`VFXSearchHost`)
- **Files**:
  - `VFXSearchHost/Source/VFXSearchHost/VFXLiveStudioManager.h/.cpp`
  - `VFXSearchHost/Source/VFXSearchHost/VFXLiveStudioSubsystem.h/.cpp`
- **Thay đổi chính**:
  1. Gom state toàn cục (`Instances`, `SelectedInstanceId`, `SimTimeSeconds`, `bIsPlaying`, `GizmoMode`, `ThemeMode`, `bShowGrid`, `bShowHitbox`, `bShowRefractionProp`, `CameraPawn`) vào struct `FStudioSession` (kèm `FVector OriginOffsetCm = FVector(SlotIndex * 50000.0, 0.0, 0.0)`).
  2. Mỗi slot được spawn 1 `AVFXStudioCameraPawn` riêng và đăng ký 1 `IPixelStreaming2Streamer` riêng (`streamerId = "session_<slot>"`) cùng kết nối về `ws://127.0.0.1:8888`.
  3. Toàn bộ hàm spawn/move/draw grid/gizmo/hitbox/ref-prop cộng thêm `Session.OriginOffsetCm` để các session cô lập hoàn toàn về không gian và ánh sáng trong cùng 1 `UWorld`.
  4. `ExecuteCommand` & WebRTC `UIInteraction` đọc trường `sessionId` (hoặc `slotIndex`) để định tuyến đúng vào `FStudioSession` tương ứng.
  5. Bổ sung STUN/TURN cho Signalling / WebRTC (`--peerConnectionOptions` chứa `stun:stun.l.google.com:19302` + TURN server qua biến môi trường/config).

---

### Phần C — `WebFE`: Hybrid UX (`UE5 Ref` mặc định + Bật `Live 3D View` theo yêu cầu)
- **Files**:
  - `WebFE/src/App.tsx`
  - `WebFE/src/hooks/usePixelStreaming.ts`
  - `WebFE/src/components/Ue5LiveViewport.tsx`
  - `WebFE/src/api/ue5LiveApi.ts`
- **Thay đổi chính**:
  1. Khi mới mở web: mặc định ở chế độ **Ref Viewer (HTTP tĩnh)** — không gọi `/live/session/acquire` và không kết nối WebRTC.
  2. Nút **"Mở Live 3D View"** (góc viewport giữa):
     - Gọi `/api/live/session/acquire` → nhận `sessionId` + `streamerId`.
     - `usePixelStreaming` kết nối `/ps-ws` và chọn đúng `streamerId` (`listStreamers` / `subscribe`).
     - Gắn `sessionId` vào mọi lệnh `syncScene`, `setPlayback`, `setEnvironment`, `cameraPreset`, `orbitDrag`, `gizmoPointer`.
     - Gửi heartbeat mỗi 20s và `sendBeacon('/api/live/session/release')` khi `beforeunload` hoặc khi user bấm **"Tắt Live 3D"** để nhường GPU.
  3. Cho phép cấu hình `iceServers` (`STUN`/`TURN`) từ backend `/api/live/ice-config` trước khi khởi tạo `RTCPeerConnection`.

---

### Phần D — Public Networking (Reverse Proxy + Cloudflare Tunnel + STUN/TURN)
- **Files mới gợi ý**: `deploy/Caddyfile` (hoặc `deploy/nginx.conf`), `deploy/Start_Public_Tunnel.bat`.
- **Triển khai**:
  1. **Reverse Proxy cục bộ (Caddy hoặc Nginx)** phục vụ `WebFE/dist` (nén gzip/brotli, cache-control chuẩn cho `Frames/`) và proxy 4 route `/api`, `/vfxdata`, `/ue5`, `/ps-ws` trên `:4173`.
  2. **Cloudflare Tunnel (`cloudflared tunnel`)** trỏ HTTPS công khai (`https://vfx.<domain>`) về `http://127.0.0.1:4173` — không cần mở port TCP trên router.
  3. **TURN Server** (Cloudflare Calls TURN hoặc `coturn` trên VPS) để đảm bảo người dùng sau 4G / Symmetric NAT / firewall công ty vẫn xem được video WebRTC mượt.

---

## 3. Kế hoạch kiểm thử (Verification Plan)
1. **Unit & Build**:
   - Build `VFXSearchHostEditor Win64 Development` (`0` lỗi).
   - Build `WebFE` (`tsc -b && vite build`, `0` lỗi).
   - Test `SearchBE` session acquire / heartbeat / release / TTL reaper.
2. **Kiểm thử 2 Tab / 2 Người dùng độc lập**:
   - Mở 2 tab Chrome (hoặc 1 máy LAN/4G khác qua Cloudflare Tunnel).
   - Tab 1 mở `NS_EmberFireball` tại `F10`, bật `Hitbox`, xoay góc `Top`.
   - Tab 2 mở `NS_Water_TidalWave` tại `F3`, tắt `Grid`, xoay góc `Persp`.
   - Xác nhận 2 luồng video WebRTC hoàn toàn độc lập và không ảnh hưởng lẫn nhau.
3. **Kiểm thử giới hạn Slot & Idle Release**:
   - Mở vượt quá `MAX_LIVE_SESSIONS` → tab mới vẫn tìm kiếm & xem `UE5 Ref` bình thường với thông báo hết slot.
   - Đóng 1 tab → slot tự giải phóng và tab đang chờ kết nối vào được.
