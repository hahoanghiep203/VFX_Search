# UE5 Pixel Streaming & Pixel Streaming 2 Technical Reference (UE 5.5–5.8)

> Tài liệu tổng hợp được crawl qua Chrome DevTools từ tài liệu chính thức của Epic Games (UE 5.8/5.9), UE 5.8 C++/Blueprint API, repository `EpicGames/PixelStreamingInfrastructure` (`master` / `UE5.8`), và các issue/forum kỹ thuật liên quan để phục vụ xây dựng & debug hệ thống UE5 Live PixelStreaming2.

---

## 1. Nguồn tài liệu đã thu thập & trạng thái truy cập

### Nguồn chính thức đã truy cập thành công qua Chrome
- **Tài liệu Epic Games (Unreal Engine 5.8 / 5.9)**:
  - `https://dev.epicgames.com/documentation/en-us/unreal-engine/pixel-streaming-in-unreal-engine`
  - `https://dev.epicgames.com/documentation/unreal-engine/pixel-streaming-2-overview-in-unreal-engine`
  - `https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-pixel-streaming-reference`
  - `https://dev.epicgames.com/documentation/unreal-engine/hosting-and-networking-guide-for-pixel-streaming-in-unreal-engine`
  - `https://dev.epicgames.com/documentation/unreal-engine/interacting-with-the-pixel-streaming-system-in-unreal-engine`
  - `https://dev.epicgames.com/documentation/unreal-engine/customizing-the-player-web-page-in-unreal-engine`
  - `https://dev.epicgames.com/documentation/unreal-engine/stream-tuning-guide`
  - `https://dev.epicgames.com/documentation/unreal-engine/overview-of-pixel-streaming-in-unreal-engine`
  - `https://dev.epicgames.com/documentation/unreal-engine/pixel-streaming-in-editor`
- **UE 5.8 C++ & Blueprint API Reference**:
  - `https://dev.epicgames.com/documentation/unreal-engine/API/PluginIndex/PixelStreaming2?application_version=5.8&lang=en-US`
  - `https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/PixelStreaming2?application_version=5.8&lang=en-US`
  - `https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/PixelStreaming2/IPixelStreaming2Module?application_version=5.8&lang=en-US`
  - `https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/PixelStreaming2/UPixelStreaming2Delegates?application_version=5.8&lang=en-US`
  - `https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/PixelStreaming2Core?application_version=5.8&lang=en-US`
  - `https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/PixelStreaming2Core/IPixelStreaming2Streamer?application_version=5.8&lang=en-US`
  - `https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/PixelStreaming2Core/IPixelStreaming2VideoProducer?application_version=5.8&lang=en-US`
  - `https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/PixelStreaming2Core/UPixelStreaming2VideoProducer?application_version=5.8&lang=en-US`
  - `https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/PixelStreaming2Servers?application_version=5.8&lang=en-US`
  - `https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/PixelStreaming2Servers/IServer?application_version=5.8&lang=en-US`
  - `https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/PixelStreaming2Input?application_version=5.8&lang=en-US`
  - `https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/PixelStreaming2Input/IPixelStreaming2DataProtocol?application_version=5.8&lang=en-US`
  - `https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/PixelStreaming2RTC?application_version=5.8&lang=en-US`
  - `https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/PixelStreaming2Settings?application_version=5.8&lang=en-US`
  - `https://dev.epicgames.com/documentation/unreal-engine/BlueprintAPI/PixelStreaming2?application_version=5.8&lang=en-US`
- **GitHub `EpicGames/PixelStreamingInfrastructure`** (chuyển hướng từ `EpicGamesExt/PixelStreamingInfrastructure`, nhánh `master` & `UE5.8`):
  - `https://github.com/EpicGames/PixelStreamingInfrastructure` (`/releases`, `UE5.8/CHANGELOG.md`, `master/CHANGELOG.md`)
  - `Docs/pixel-streaming-2-migration-guide.md`
  - `SignallingWebServer/README.md` & `SignallingWebServer/src/index.ts`
  - `SFU/README.md`
  - `Common/docs/Protocol.md` & `Common/docs/messages.md`
  - `Frontend/Docs/Communicating from the Player Page to UE5.md` & `Communicating from UE5 to the Player Page.md`
  - `Frontend/library/src/` (`PixelStreaming.ts`, `WebRtcPlayerController.ts`, `PeerConnectionController.ts`, `Config.ts`, `DataChannelSender.ts`, `DataChannelController.ts`, `ToStreamerMessagesController.ts`, `StreamMessageController.ts`, `SendMessageController.ts`, `ResponseController.ts`)
  - Issues / PRs: `#49`, `#145`, `#307`, `#683`, `#704`, `#755`, `#756`, `#790`, `#900`, `#954`, `#1120`, `#1163`, `#1191`, `#1195`, cùng `truong-bui/AsyncLoadingScreen#112`
- **Diễn đàn & Tài liệu cộng đồng**:
  - `https://forums.unrealengine.com/t/ice-server-configuration-in-pixelstreaming2-epicrtc/2658689`
  - `https://forums.unrealengine.com/t/receiving-ui-message-on-pixelstreaming2/2567691`
  - `https://forums.unrealengine.com/t/add-streamer-in-pixel-streaming2/2596458`
  - `https://forums.unrealengine.com/t/pixelstreaming-memory-leak-in-5-7/2712465`
  - `https://forums.developer.nvidia.com/t/ue5-7-dlss-crashes-while-pixelstreaming-if-h264-encoder-is-used/356979`
  - `https://unrealdirective.com/resources/engine-plugins/pixelstreaming2/`
  - `https://unrealdirective.com/resources/console-variables/slate-ballowthrottling/`
  - `https://unrealcontainers.com/docs/use-cases/pixel-streaming`

### URL bị chặn anti-bot, lỗi 404 hoặc timeout
- **Bị chặn anti-bot / HTTP 429 + Cloudflare `"Just a moment..."`** (dừng ngay không bypass):
  - `https://dev.epicgames.com/community/search?query=PixelStreamingConnectionURL`
  - `https://dev.epicgames.com/community/search?query=PixelStreaming2%20black%20screen`
- **Timeout (20s)**:
  - `https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-engine-5-6-release-notes?application_version=5.6`
  - `https://forums.unrealengine.com/t/.../2743934`
  - `https://dev.epicgames.com/community/search?query=VideoProducerRenderTarget...`
  - `https://dev.epicgames.com/community/search?query=IPixelStreaming2Module...`
- **404**:
  - `python-api/class/PixelStreaming2VideoProducerRenderTarget` (lấy được metadata qua kết quả tìm kiếm)
  - `python-api/class/PixelStreaming2VideoProducerBackBuffer`
  - `PixelStreaming2Servers/UE__PixelStreaming2Servers__IServer` (đường dẫn đúng là `/PixelStreaming2Servers/IServer?application_version=5.8&lang=en-US`)

---

## 2. Kiến trúc `PixelStreaming2` & Thay đổi UE 5.5–5.8

### `PixelStreaming2` vs Legacy `PixelStreaming`
- Ra mắt từ **UE 5.5** (`Plugin: PixelStreaming2`, v1.0, trạng thái `Production`, mặc định tắt — cần bật trong `.uproject`). Hai plugin `PixelStreaming` (cũ) và `PixelStreaming2` (mới) cùng tồn tại để hỗ trợ migration.
- **Tầng trừu tượng WebRTC nội bộ**: Từ UE 5.5, Epic trừu tượng hóa WebRTC bên dưới engine và **loại bỏ toàn bộ kiểu dữ liệu WebRTC khỏi public C++ API**.
- **Tương thích `PixelStreamingInfrastructure`**: Dùng đúng branch tương ứng phiên bản Engine (vd: `UE5.8` hoặc `master`).

### Các thay đổi quan trọng (UE 5.5–5.8)
1. **Blueprint Nodes**: Toàn bộ node Blueprint có bản mới `Pixel Streaming 2`; redirector tự động không hoạt động do đổi tên plugin, phải tạo và nối lại node mới.
2. **Thứ tự ưu tiên cấu hình**: `.ini` < Command-line < Console.
3. **Thay `QP` bằng `Quality` chuẩn hóa (`1–100`)**: Giá trị càng cao chất lượng càng tốt; tự động map theo thang QP của từng codec (`H.264: 0–51`, `AV1: 0–255`, `VP8: 0–63`, `VP9: 0–63`).
4. **Tính năng bị loại bỏ / deprecated từ UE 5.5+**:
   - **Matchmaker** (deprecated UE 5.5, bị xóa khỏi `PixelStreamingInfrastructure`).
   - **Browser-send-offer** (`offerToReceive` / trình duyệt tự khởi tạo SDP offer — PS2 chỉ hỗ trợ **UE Streamer gửi Offer**).
   - **Stream sharing** (thay bằng SFU).
   - `-NVENCIntraRefreshPeriodFrames` và `-NVENCIntraRefreshCountFrames` đã bị loại bỏ trong PS2.
5. **Tích hợp Pixel Streaming Player**: Plugin `PixelStreamingPlayer` cũ được gộp vào `PixelStreaming2` (`Pixel Streaming Peer` + `Pixel Streaming Media Texture`).
6. **Cấu trúc Module (`PixelStreaming2.uplugin`, UE 5.8)**:
   - Modules: `PixelStreaming2`, `PixelStreaming2Core`, `PixelStreaming2RTC`, `PixelStreaming2Servers`, `PixelStreaming2Editor`, `PixelStreaming2HMD`, `PixelStreaming2Input`, `PixelStreaming2Settings`.
   - Phụ thuộc plugin: `PixelCapture`, `WmfMedia`, `AVCodecsCore`, `NVCodecs`, `AMFCodecs`, `VTCodecs`, `LibVpxCodecs`, `WebSocketNetworking`, `XRBase`, `MediaIOFramework`.
   - `DefaultStreamer`: ID streamer mặc định (`endpointId`: `"DefaultStreamer"`, URL mặc định `"ws://127.0.0.1:8888"`).
   - **Embedded Signalling Server (`PixelStreaming2Servers`)**: `MakeCirrusServer` / `MakeLegacySignallingServer` đã bị xóa; thay bằng `MakeSignallingServer()` / `IServer` (`SignallingWebServer` cũng đổi tên từ Cirrus sang **Wilbur** `@epicgames-ps/wilbur`).

---

## 3. Networking, Cờ dòng lệnh (CLI) & CVars

### Cổng mạng mặc định
| Thành phần | Port mặc định | Tham số | Mục đích |
|---|---:|---|---|
| Signalling (Wilbur) | `80` | `--player_port` (cũ `--httpPort`) | HTTP static frontend + Player WebSocket (`--serve` mặc định `true`) |
| Signalling (HTTPS) | `443` | `--https_port` | HTTPS frontend khi bật `--https` |
| Signalling (Streamer) | `8888` | `--streamer_port` / UE `-PixelStreamingPort` | Kết nối WebSocket từ UE Streamer |
| Signalling (SFU) | `8889` | `--sfu_port` | Kết nối WebSocket từ Mediasoup SFU |
| WebRTC Media | `49152–65535` | `PixelStreaming.WebRTC.MinPort` / `MaxPort` | Dải UDP/TCP cho media transport |

### Tham số kết nối UE Streamer
| Tham số / CVar | Giá trị / Mặc định | Ghi chú |
|---|---|---|
| `-PixelStreamingIP=<ip\|domain>` | — | Địa chỉ Signalling server |
| `-PixelStreamingPort=<port>` | `8888` | Cổng streamer trên Signalling server |
| `-PixelStreamingURL=<ws_url>` | vd `"ws://127.0.0.1:8888"` | Thay `-PixelStreamingIP` + `-PixelStreamingPort` (bắt buộc có `ws://` hoặc `wss://`). Lưu ý tài liệu/migration cũng ghi nhận `-PixelStreamingSignallingURL` và `-PixelStreamingConnectionURL` (tương ứng `IPixelStreaming2Streamer::SetConnectionURL`) |
| `-AllowPixelStreamingCommands` | `false` | Bắt buộc để frontend gửi `emitConsoleCommand` / `ConsoleCommand` chạy được trong UE |
| `-PixelStreamingHideCursor` | `false` | Ẩn con trỏ chuột của ứng dụng UE |

### Headless Rendering, Độ phân giải & Throttling
| Cờ / CVar | Mặc định / Ví dụ | Tác dụng |
|---|---|---|
| `-RenderOffscreen` | tắt | Chạy UE không mở cửa sổ hiển thị cục bộ. **Quan trọng**: Nếu không bật `-RenderOffscreen`, thu nhỏ (minimize) cửa sổ UE sẽ làm dừng stream video & input. Đồng thời tránh tụt FPS khi mở RDP. |
| `-ForceRes -ResX=1920 -ResY=1080` | — | Ép độ phân giải render cố định khi chạy headless/cloud không có màn hình vật lý |
| `-AudioMixer` | tắt | Ép mixer audio bằng phần mềm (cần khi máy/container không có thiết bị âm thanh) |
| `-Unattended` | tắt | Tắt hộp thoại lỗi modal tránh treo tiến trình headless |
| `-StdOut -FullStdOutLogOutput` | tắt | Đẩy toàn bộ log ra stdout |
| `Slate.bAllowThrottling` | `1` | CVar điều khiển throttling của Slate khi ứng dụng mất focus; đặt về `0` nếu Slate tiết lưu render nền |

### Video Codec, Chất lượng, Bitrate & Simulcast
| CVar | CLI Argument | Mặc định | Ghi chú |
|---|---|---|---|
| `PixelStreaming.Encoder.Codec` | `-PixelStreamingEncoderCodec=<val>` | `H264` | `H264`, `AV1`, `VP8`, `VP9` |
| `PixelStreaming.Encoder.TargetBitrate` | `-PixelStreamingEncoderTargetBitrate=<bps>` | `-1` | Ghi đè BWE của WebRTC (`-1` để tắt) |
| `PixelStreaming.Encoder.MaxBitrateVBR` | `-PixelStreamingEncoderMaxBitrate=<bps>` | `20000000` | Không áp dụng khi NVENC ở chế độ `CBR` |
| `PixelStreaming.Encoder.MinQuality` | `-PixelStreamingEncoderMinQuality=<1..100>` | `-1` | Càng cao càng nét (`60` ≈ QP `20` trên H.264) |
| `PixelStreaming.Encoder.MaxQuality` | `-PixelStreamingEncoderMaxQuality=<1..100>` | `-1` | Đặt quá cao có thể gây drop frame khi băng thông giảm |
| `PixelStreaming.Encoder.RateControl` | `-PixelStreamingEncoderRateControl=<mode>` | `"CBR"` | `"ConstQP"`, `"VBR"`, `"CBR"` (khuyên dùng `CBR`) |
| `PixelStreaming.Encoder.EnableFillerData` | `-PixelStreamingEnableFillerData=<bool>` | `false` | Đệm bitrate trong `CBR`; không cần nếu `MinQP = -1` |
| `PixelStreaming.Encoder.Multipass` | `-PixelStreamingEncoderMultipass=<mode>` | `"FULL"` | `"DISABLED"`, `"QUARTER"`, `"FULL"` |
| `PixelStreaming.Encoder.MaxSessions` | `-PixelStreamingEncoderMaxSessions` | `-1` | Số session HW encoder tối đa (`-1` không giới hạn) |
| `PixelStreaming.Encoder.H264Profile` | `-PixelStreamingH264Profile=<profile>` | `"BASELINE"` | `AUTO`, `BASELINE`, `MAIN`, `HIGH`, `HIGH444`, `STEREO`, `SVC_TEMPORAL_SCALABILITY`, `PROGRESSIVE_HIGH`, `CONSTRAINED_HIGH` |
| `PixelStreaming.Encoder.KeyframeInterval` | `-PixelStreaming.Encoder.KeyframeInterval` | — | `0` = chỉ chèn keyframe khi cần |
| `PixelStreaming.Encoder.DumpDebugFrames` | `-PixelStreamingDebugDumpFrame=<bool>` | `false` | Ghi frame đã encode ra ổ đĩa để debug |
| — | `-PixelStreamingEncoderEnableSimulcast=true` | `false` | Bật 3 lớp simulcast SFU (100%, 50%, 25%) với H.264 hoặc VP8 |
| `PixelStreaming.UseMediaCapture` | `-PixelStreamingUseMediaCapture` | `false` | Dùng `MediaIOFramework` Media Capture thay vì backbuffer nội bộ |
| `PixelStreaming2.WebRTC.CodecPreferences=` *(UE 5.8 INI)* | `[SystemSettings]` trong `Config/DefaultEngine.ini` | — | Cần xóa rỗng trên UE 5.8 khi dùng SFU simulcast để giữ `RTX` trong SDP offer |

### Đặc tính Encoder Phần cứng vs Phần mềm
- **H.264 (GPU — NVENC / AMF / VideoToolbox)**: ~8.97 ms (1080p) / ~24.17 ms (4K). Độ trễ thấp nhất; tối đa 1 GPU session/peer (GPU NVIDIA consumer giới hạn 8 concurrent sessions, vượt ngưỡng sẽ tự fallback về software encoder và phát event `OnFallbackToSoftwareEncoding`).
- **AV1 (GPU — NVIDIA Ada Lovelace trở lên)**: ~8.98 ms (1080p) / ~15.8 ms (4K). Đẹp nhất ở bitrate thấp.
- **VP8 / VP9 (CPU — `LibVpxCodecs`)**: VP8 ~10.5 ms (1080p) / ~25 ms (4K); VP9 ~15 ms (1080p) / ~50 ms (4K). Tốn CPU tuyến tính theo số người xem.
- **Intel GPU**: Chưa hỗ trợ hardware encode (vd Intel Arc A770 tự fallback về CPU VP8/VP9 — Issue `#307`).

### WebRTC & Framerate Coupling
| CVar | CLI Argument | Mặc định | Ghi chú |
|---|---|---|---|
| `PixelStreaming.WebRTC.DegradationPreference` | `-PixelStreamingWebRTCDegradationPreference=<val>` | `"MAINTAIN_FRAMERATE"` | Chiến lược thích ứng băng thông |
| `PixelStreaming.WebRTC.MaxFps` *(PS2: `PixelStreaming2.WebRTC.Fps`)* | `-PixelStreamingWebRTCMaxFps` / `-PixelStreamingWebRTCFps` | `60` | Giới hạn FPS capture/encode/transmit |
| `PixelStreaming.DecoupleFramerate` *(PS2: `PixelStreaming2.DecoupleFramerate`)* | `-PixelStreamingDecoupleFramerate` | bật | **Coupled** (`0` / `false`): stream theo FPS render của UE (độ trễ thấp nhất). **Decoupled**: phát đều FPS đích, nhân bản frame nếu UE chậm hơn (tăng **1–2 frames độ trễ**). |
| `PixelStreaming.WebRTC.StartBitrate` / `MinBitrate` / `MaxBitrate` | `-PixelStreamingWebRTCStartBitrate` / `MinBitrate` / `MaxBitrate` | `10M` / `100K` / `100M` bps | Biên độ bitrate WebRTC |
| `PixelStreaming.WebRTC.DisableReceiveAudio` / `DisableTransmitAudio` | `-PixelStreamingWebRTCDisableReceiveAudio` / `TransmitAudio` | `false` | Tắt audio không dùng để giảm tải & độ trễ |
| `PixelStreaming.WebRTC.DisableAudioSync` | `-PixelStreamingWebRTCDisableAudioSync` | `true` | Tách đồng bộ A/V giúp giảm latency |
| `PixelStreaming.WebRTC.DisableFrameDropper` | `-PixelStreamingWebRTCDisableFrameDropper` | `false` | Hữu ích trên mạng LAN để tránh WebRTC drop frame |
| `PixelStreaming.WebRTC.EnableFlexFec` | `-PixelStreamingWebRTCEnableFlexFec` | — | Bật Flex-FEC RFC 8627 |
| `PixelStreaming.WebRTC.PortAllocator.Flags` | `-PixelStreamingWebRTCPortAllocatorFlags` | `""` | Phân tách bằng dấu phẩy (`DISABLE_UDP`, `DISABLE_STUN`, `DISABLE_RELAY`, `DISABLE_TCP`, `ENABLE_IPV6`, `ENABLE_SHARED_SOCKET`, ...) |
| `PixelStreaming.WebRTC.FieldTrials` | `-PixelStreamingWebRTCFieldTrials` | `""` | Định dạng `"TRIAL1/VALUE1/TRIAL2/VALUE2/"` |
| — | `-LogCmds="LogPixelStreamingWebRTC <Level>"` | `Log` | `Log`, `Verbose`, `VeryVerbose` |

---

## 4. C++ API, Blueprint & Frontend TypeScript (`PixelStreaming2` UE 5.8)

### `IPixelStreaming2Module` (`PixelStreaming2/Public/IPixelStreaming2Module.h`)
- Truy cập: `IPixelStreaming2Module::Get()`, `IPixelStreaming2Module::IsAvailable()`
- Trạng thái: `IsReady()`, `OnReady()`, `StartStreaming()`, `StopStreaming()`
- Quản lý Streamer: `CreateStreamer(StreamerId, Type)`, `FindStreamer(StreamerId)`, `DeleteStreamer(...)`, `ForEachStreamer(...)`, `GetStreamerIds()`
- Producers & mặc định: `CreateVideoProducer()`, `CreateAudioProducer()`, `GetDefaultConnectionURL()` (`"ws://127.0.0.1:8888"`), `GetDefaultStreamerID()`, `GetDefaultSignallingURL()`

### `IPixelStreaming2Streamer` (`PixelStreaming2Core/Public/IPixelStreaming2Streamer.h`)
- Vòng đời: `Initialize()`, `StartStreaming()`, `StopStreaming()`, `IsStreaming()`, `IsConnected()`, `IsSignallingConnected()`
- Events: `OnPreConnection()`, `OnStreamingStarted()`, `OnStreamingStopped()`
- Cấu hình URL/Options: `SetConnectionURL(...)`, `GetConnectionURL()`, `SetSignallingServerURL(...)`, `GetSignallingServerURL()`, `SetConfigOption(...)`, `GetConfigOption(...)`
- Media & FPS: `SetVideoProducer(TSharedPtr<IPixelStreaming2VideoProducer>)`, `GetVideoProducer()`, `AddAudioProducer(...)`/`RemoveAudioProducer(...)`/`GetAudioProducers()`, `SetStreamFPS(int32)`, `GetStreamFPS()`, `SetCoupleFramerate(bool bCouple)`
- Điều khiển & gửi dữ liệu: `SetInputHandler(...)`, `GetInputHandler()`, `ForceKeyFrame()`, `FreezeStream(UTexture2D*)`, `UnfreezeStream()`, `SendAllPlayersMessage(MessageType, Descriptor)`, `SendPlayerMessage(PlayerId, MessageType, Descriptor)`, `SendFileData(...)`, `KickPlayer(PlayerId)`, `GetConnectedPlayers()`, `PlayerRequestsBitrate(...)`, `RefreshStreamBitrate()`

### Video Producers (`IPixelStreaming2VideoProducer`, `RenderTarget`)
- `IPixelStreaming2VideoProducer`: `GetCapabilities()`, `ToString()`, `PushFrame(const IPixelCaptureInputFrame&)`, delegate `OnFramePushed`.
- `PixelStreaming2VideoProducerRenderTarget` (`PixelStreaming2` module): thuộc tính `target` (`UTextureRenderTarget2D`) cho phép stream trực tiếp từ bất kỳ RenderTarget nào thay cho BackBuffer.

### `UPixelStreaming2Delegates` (`PixelStreaming2/Public/PixelStreaming2Delegates.h`)
- Singleton: `UPixelStreaming2Delegates::Get()`
- Delegates (Blueprint + `*Native`): `OnNewConnection`, `OnClosedConnection`, `OnAllConnectionsClosed`, `OnConnectedToSignallingServer`, `OnDisconnectedFromSignallingServer`, `OnStatChanged`.
- **Mới ở PS2**: `OnDataTrackOpen`, `OnDataTrackClosed`, `OnFallbackToSoftwareEncoding` (và bản C++ `OnVideoTrackOpenNative`, `OnVideoTrackClosedNative`, `OnAudioTrackOpenNative`, `OnAudioTrackClosedNative`).

### `PixelStreaming2Servers` & `IServer` (`PixelStreaming2Servers/Public/PixelStreaming2Servers.h`)
- `EEndpoint`: `Signalling_Streamer`, `Signalling_Players`, `Signalling_SFU`, `Signalling_Webserver`
- `IServer`: `Launch(FLaunchArgs&)`, `Stop()`, `HasLaunched()`, `IsReady()`, `IsTimedOut()`, `GetPathOnDisk()`, `GetNumStreamers(...)`, `OnReady`, `OnFailedToReady`.

### `IPixelStreaming2DataProtocol` (`PixelStreaming2Input/Public/IPixelStreaming2DataProtocol.h`)
- Đăng ký custom DataChannel messages động qua `InputHandler`: `Add(Key)`, `Add(Key, TArray<EPixelStreaming2MessageTypes>)`, `Find(Key)`, `OnProtocolUpdated()`, `ToJson()`.

### Frontend TypeScript Library (`Frontend/library/src`)
- Class `PixelStreaming`: `connect()`, `reconnect()`, `disconnect()`, `play()`, `emitUIInteraction(descriptor)`, `emitCommand(descriptor)`, `emitConsoleCommand(command)`, `sendTextboxEntry(text)`, `addResponseEventListener(name, listener)`, `removeResponseEventListener(name)`.
- `PeerConnectionController.ts`: Hỗ trợ `ForceTURN`, gỡ extension `abs-capture-time` cho Firefox, và sửa SDP để gắn giới hạn bitrate + `stereo=1;useinbandfec=1` cho Opus.
- `WebRtcPlayerController.ts`: Điều phối offer/answer/ICE và cập nhật protocol DataChannel qua message ID `255: Protocol`.

---

## 5. Giao thức Signalling (Wilbur), WebRTC & DataChannel Binary

### Tùy chọn Wilbur (`SignallingWebServer`)
- Ports/Host: `--streamer_port` (`8888`), `--player_port` (`80`), `--sfu_port` (`8889`), `--streamer_host`, `--sfu_host`, `--https`, `--https_port` (`443`), `--https_redirect` (`true`), `--ssl_key_path`, `--ssl_cert_path`.
- Web & Player: `--serve` (`true`), `--http_root` (`www`), `--homepage` (`"player.html"`), `--rest_api` (`false`), `--max_players` (`0`), `--player_keepalive_timeout` (`30000` ms).
- ICE/Auth: `--peer_options_file` / `--peer_options`, `--turn_secret`, `--turn_ttl` (`86400`), `--player_token`, `--streamer_token`, `--sfu_token`, `--rest_api_token` (`?token=` hoặc `Authorization: Bearer`, trả `401` nếu sai).

### Chuỗi thông điệp WebSocket Signalling (`Common/docs/Protocol.md` & `messages.md`)
1. **Streamer -> Signalling (`:8888`)**:
   - Server -> Streamer: `config` (`peerConnectionOptions`, `protocolVersion: "1.3.0"`), sau đó `identify`.
   - Streamer -> Server: `{"type":"endpointId","id":"DefaultStreamer","protocolVersion":"1.1.0"}` -> Server xác nhận `endpointIdConfirm`.
2. **Player -> Signalling (`:80` / `:443`)**:
   - Server -> Player: `config` -> Player gửi `{"type":"listStreamers"}` -> Server trả `{"type":"streamerList","ids":["DefaultStreamer"]}` -> Player gửi `{"type":"subscribe","streamerId":"DefaultStreamer"}`.
3. **Thương lượng WebRTC (UE Streamer luôn gửi Offer)**:
   - Server -> Streamer: `{"type":"playerConnected","playerId":"Player0","dataChannel":true,"sfu":false}`
   - Streamer -> Server -> Player: `{"type":"offer","sdp":"...","playerId":"Player0","sfu":false,"multiplex":false,"scalabilityMode":"..."}`
   - Player -> Server -> Streamer: `{"type":"answer","sdp":"...","playerId":"Player0","minBitrateBps":...,"maxBitrateBps":...}`
   - Hai chiều: `iceCandidate`, keepalive `ping` / `pong`, lifecycle `unsubscribe` / `disconnectPlayer` / `playerDisconnected` / `streamerDisconnected` / `streamerIdChanged`, và SFU messages (`dataChannelRequest`, `streamerDataChannels`, `peerDataChannels`, `peerDataChannelsReady`, `layerPreference`).

### Cấu trúc nhị phân DataChannel (`SendMessageController.ts`, `StreamMessageController.ts`, `ResponseController.ts`)
- **Đóng gói chuẩn**: Byte `0` = `uint8` Message ID; các số nhiều byte dùng **Little-Endian**.
- **Chuỗi (`'string'`)**: Ở chiều **ToStreamer** (`SendMessageController.ts`) đóng gói `uint16` độ dài (`length` ký tự) theo sau bởi UTF-16LE (`2 * length` bytes); ở chiều **FromStreamer** (`ResponseController.ts` với ID `1`) giải mã `new TextDecoder('utf-16').decode(message.slice(1))`.
- **ToStreamer IDs (Player -> UE5)**:
  - `0: IFrameRequest`, `1: RequestQualityControl`, `2: FpsRequest`, `3: AverageBitrateRequest`, `4: StartStreaming`, `5: StopStreaming`, `6: LatencyTest`, `7: RequestInitialSettings`, `8: TestEcho`, `9: DataChannelLatencyTest`
  - `50: UIInteraction` (`['string']`), `51: Command` (`['string']`), `52: TextboxEntry` (`['string']`)
  - `60–62`: Key (`KeyDown`, `KeyUp`, `KeyPress`)
  - `70–76`: Mouse (`72 MouseDown`, `73 MouseUp`, `74 MouseMove`, `75 MouseWheel`, `76 MouseDouble`)
  - `80–82`: Touch; `90–94`: Gamepad
- **FromStreamer IDs (UE5 -> Player)**:
  - `0: QualityControlOwnership`, `1: Response`, `2: Command`, `3: FreezeFrame`, `4: UnfreezeFrame`, `5: VideoEncoderAvgQP`, `6: LatencyTest`, `7: InitialSettings`, `8: FileExtension`, `9: FileMimeType`, `10: FileContents`, `11: TestEcho`, `12: InputControlOwnership`, `13: GamepadResponse`, `14: DataChannelLatencyTest`, `255: Protocol` (schema JSON ánh xạ ID động).

---

## 6. Kinh nghiệm xử lý sự cố UE 5.6–5.8 (`-RenderOffscreen`, Leak RAM, Codec, Black Screen)

1. **D3D12 NVENC Leak bộ nhớ Commit trên UE 5.7 / 5.8 (Issues `#900`, `#954`, Forum `2712465`)**:
   - `FEncoderNVENC::ApplyConfig` -> `nvEncReconfigureEncoder` gọi lặp lại theo WebRTC BWE gây tăng ~24.4 MiB/lần (~1 GB/phút/session) trên driver NVIDIA đời trước.
   - **Khắc phục triệt để**: Nâng cấp **NVIDIA Driver `621.24`** trở lên.
   - **Workaround tạm**: Truyền `-AVCodecs.NvEnc.D3D12UsesCUDA=true` (hoặc `[AVCodecs.NvEnc] D3D12UsesCUDA=1` trong `DefaultGame.ini`), lưu ý Issue `#954` cảnh báo `D3D12UsesCUDA=true` có thể gặp lỗi `NVENC 20` / `CUDA 700` với multi-viewer; hoặc đặt `-PixelStreamingEncoderTargetBitrate=20000000` để giảm tần suất reconfigure encoder.
2. **Crash DLSS + H.264 trên UE 5.7 (`DXGI_ERROR_DEVICE_HUNG` — NVIDIA Forum `356979`)**:
   - Khi chạy `-renderoffscreen` với DLSS Super Resolution + H.264 có thể gây GPU hang/TDR; đổi sang `VP8`, `VP9`, hoặc `AV1` để tránh crash.
3. **Lỗi giới hạn Quality/Bitrate của AV1 trên UE 5.8.2/5.8.3 (Issue `#1163`)**:
   - Do thang QP của AV1 (`0–255`) khác H.264 (`0–51`), `MaxQuality=60` trên AV1 chỉ đạt ~0.35 Mbps (so với ~1.8 Mbps của H.264); cần đặt `MaxQuality` khoảng `76–82` nếu dùng AV1.
4. **Giới hạn FPS khi `-RenderOffscreen` trên UE 5.7+ (Issue `#756`)**:
   - Dùng **`PixelStreaming2.WebRTC.Fps`** (CLI `-PixelStreamingWebRTCFps`) hoặc tắt decouple **`PixelStreaming2.DecoupleFramerate 0`** / **`-PixelStreamingDecoupleFramerate=false`**, kết hợp kiểm tra `Slate.bAllowThrottling=0`.
5. **Màn hình đen / Kẹt ở "Click to start" / Đóng băng stream**:
   - Không có `-RenderOffscreen` mà thu nhỏ cửa sổ UE sẽ dừng hoàn toàn video và input.
   - Kẹt `"Click to start"` do lỗi `ICE server parsing failed: Invalid` (như `"turn::19303"` khi lookup IP công cộng rỗng trong script mẫu `#704`).
   - Plugin `AsyncLoadingScreen` đặt Video background trong lúc load map gây đen/đóng băng stream trên UE 5.8 (`truong-bui/AsyncLoadingScreen#112`); dùng ảnh tĩnh khi load sẽ stream bình thường.
   - Gọi `CreateStreamer(...)` lưu vào biến cục bộ `TSharedPtr` sẽ bị hủy ngay khi ra khỏi scope (Forum `2596458`) — phải giữ trong member class sống lâu.
6. **SFU Simulcast & UE 5.8 RTX (`#1191` / PR `#1195`)**:
   - UE 5.8 cần thêm `PixelStreaming2.WebRTC.CodecPreferences=` trong `[SystemSettings]` của `DefaultEngine.ini` để giữ `RTX` khi dùng SFU simulcast.
