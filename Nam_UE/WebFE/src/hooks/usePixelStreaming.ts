import { useCallback, useEffect, useRef, useState } from 'react';
import { sendLiveCommand } from '../api/ue5LiveApi';

export type PixelStreamStatus = 'connecting' | 'connected' | 'waiting-ue5' | 'disconnected';

export interface Ue5BroadcastMessage {
  event: string;
  data: Record<string, unknown>;
}

const PS_TO_STREAMER_UI_INTERACTION = 50;
const PS_FROM_STREAMER_RESPONSE = 1;

function encodeUiInteraction(jsonStr: string): ArrayBuffer {
  const byteLen = jsonStr.length * 2;
  const buf = new ArrayBuffer(1 + 2 + byteLen);
  const view = new DataView(buf);
  view.setUint8(0, PS_TO_STREAMER_UI_INTERACTION);
  view.setUint16(1, byteLen, true);
  for (let i = 0; i < jsonStr.length; i++) {
    view.setUint16(3 + i * 2, jsonStr.charCodeAt(i), true);
  }
  return buf;
}

function decodeUtf16LeSlice(bytes: Uint8Array, startOffset: number): string {
  if (bytes.length <= startOffset) return '';
  const evenLen = (bytes.length - startOffset) & ~1;
  if (evenLen <= 0) return '';
  const slice = bytes.subarray(startOffset, startOffset + evenLen);
  return new TextDecoder('utf-16le').decode(slice);
}

function decodeResponsePayload(data: unknown): Ue5BroadcastMessage | null {
  let rawText = '';
  if (typeof data === 'string') {
    rawText = data;
  } else if (data instanceof ArrayBuffer) {
    const bytes = new Uint8Array(data);
    if (bytes.length < 2) return null;
    if (bytes[0] !== PS_FROM_STREAMER_RESPONSE) {
      // Fallback: maybe raw UTF-8 JSON without header
      const utf8 = new TextDecoder('utf-8').decode(bytes).trim();
      if (utf8.startsWith('{')) rawText = utf8;
      else return null;
    } else {
      // Handle both [id(1), utf16le...] and [id(1), len(2), utf16le...]
      const candidate3 = decodeUtf16LeSlice(bytes, 3).trim();
      const candidate1 = decodeUtf16LeSlice(bytes, 1).trim();
      rawText = candidate3.startsWith('{') ? candidate3 : candidate1;
    }
  } else {
    return null;
  }

  const trimmed = rawText.replace(/\0+$/, '').trim();
  if (!trimmed.startsWith('{')) return null;
  try {
    const parsed = JSON.parse(trimmed) as Ue5BroadcastMessage;
    if (parsed && typeof parsed.event === 'string') {
      return parsed;
    }
  } catch {
    return null;
  }
  return null;
}

export function usePixelStreaming(options: {
  videoRef: React.RefObject<HTMLVideoElement>;
  onStudioEvent?: (msg: Ue5BroadcastMessage) => void;
}) {
  const { videoRef, onStudioEvent } = options;
  const onStudioEventRef = useRef(onStudioEvent);
  onStudioEventRef.current = onStudioEvent;

  const [status, setStatus] = useState<PixelStreamStatus>('connecting');
  const [streamerId, setStreamerId] = useState<string | null>(null);
  const [resolution, setResolution] = useState<{ w: number; h: number }>({ w: 0, h: 0 });
  const [reconnectSeq, setReconnectSeq] = useState(0);

  const wsRef = useRef<WebSocket | null>(null);
  const pcRef = useRef<RTCPeerConnection | null>(null);
  const dcRef = useRef<RTCDataChannel | null>(null);
  const retryTimerRef = useRef<number | null>(null);
  const listTimerRef = useRef<number | null>(null);

  const sendCommand = useCallback((cmd: Record<string, unknown>) => {
    const dc = dcRef.current;
    const json = JSON.stringify(cmd);
    if (dc && dc.readyState === 'open') {
      try {
        dc.send(encodeUiInteraction(json));
        return;
      } catch {
        // Fallback to HTTP below
      }
    }
    void sendLiveCommand(cmd).catch(() => {});
  }, []);

  const reconnect = useCallback(() => {
    setReconnectSeq((n) => n + 1);
  }, []);

  useEffect(() => {
    let disposed = false;
    let peerOptions: RTCConfiguration = {};

    const cleanupPeer = () => {
      if (dcRef.current) {
        dcRef.current.onopen = null;
        dcRef.current.onmessage = null;
        dcRef.current.onclose = null;
        try {
          dcRef.current.close();
        } catch {
          // ignore
        }
        dcRef.current = null;
      }
      if (pcRef.current) {
        pcRef.current.onicecandidate = null;
        pcRef.current.ontrack = null;
        pcRef.current.ondatachannel = null;
        pcRef.current.onconnectionstatechange = null;
        try {
          pcRef.current.close();
        } catch {
          // ignore
        }
        pcRef.current = null;
      }
    };

    const cleanupAll = () => {
      if (retryTimerRef.current) {
        window.clearTimeout(retryTimerRef.current);
        retryTimerRef.current = null;
      }
      if (listTimerRef.current) {
        window.clearInterval(listTimerRef.current);
        listTimerRef.current = null;
      }
      cleanupPeer();
      if (wsRef.current) {
        wsRef.current.onopen = null;
        wsRef.current.onmessage = null;
        wsRef.current.onclose = null;
        wsRef.current.onerror = null;
        try {
          wsRef.current.close();
        } catch {
          // ignore
        }
        wsRef.current = null;
      }
    };

    const scheduleReconnect = (delayMs = 1500) => {
      if (disposed) return;
      if (retryTimerRef.current) return;
      retryTimerRef.current = window.setTimeout(() => {
        retryTimerRef.current = null;
        if (!disposed) setReconnectSeq((n) => n + 1);
      }, delayMs);
    };

    const setupPeerConnection = (ws: WebSocket) => {
      cleanupPeer();
      const pc = new RTCPeerConnection(peerOptions);
      pcRef.current = pc;

      const wireDataChannel = (dc: RTCDataChannel) => {
        dcRef.current = dc;
        dc.binaryType = 'arraybuffer';
        dc.onmessage = (evt) => {
          const parsed = decodeResponsePayload(evt.data);
          if (parsed) {
            onStudioEventRef.current?.(parsed);
          }
        };
      };

      pc.ondatachannel = (evt) => {
        wireDataChannel(evt.channel);
      };

      const pendingCandidates: RTCIceCandidateInit[] = [];
      let hasRemoteDesc = false;

      pc.ontrack = (evt) => {
        if (evt.track.kind !== 'video') return;
        const video = videoRef.current;
        if (!video) return;
        const stream = evt.streams?.[0] || new MediaStream([evt.track]);
        if (video.srcObject !== stream) {
          video.srcObject = stream;
        }
        video.muted = true;
        void video.play().catch(() => {});
        if (video.videoWidth > 0 && video.videoHeight > 0) {
          setResolution({ w: video.videoWidth, h: video.videoHeight });
          setStatus('connected');
        }
      };

      pc.onicecandidate = (evt) => {
        if (evt.candidate && ws.readyState === WebSocket.OPEN) {
          ws.send(JSON.stringify({ type: 'iceCandidate', candidate: evt.candidate }));
        }
      };

      pc.onconnectionstatechange = () => {
        if (disposed) return;
        if (pc.connectionState === 'failed' || pc.connectionState === 'closed') {
          setStatus('disconnected');
          scheduleReconnect(1500);
        }
      };

      return {
        pc,
        markRemoteDescSet: async () => {
          hasRemoteDesc = true;
          while (pendingCandidates.length > 0) {
            const c = pendingCandidates.shift();
            if (c) {
              try {
                await pc.addIceCandidate(new RTCIceCandidate(c));
              } catch {
                // ignore
              }
            }
          }
        },
        pushCandidate: async (c: RTCIceCandidateInit) => {
          if (!hasRemoteDesc) {
            pendingCandidates.push(c);
            return;
          }
          try {
            await pc.addIceCandidate(new RTCIceCandidate(c));
          } catch {
            // ignore
          }
        },
      };
    };

    const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const customWs = import.meta.env.VITE_PS_WS_URL as string | undefined;
    const wsUrl = customWs || `${wsProtocol}//${window.location.host}/ps-ws`;

    setStatus('connecting');
    const ws = new WebSocket(wsUrl);
    ws.binaryType = 'arraybuffer';
    wsRef.current = ws;

    ws.onopen = () => {
      if (disposed) return;
      setStatus('waiting-ue5');
      ws.send(JSON.stringify({ type: 'listStreamers' }));
      if (listTimerRef.current) window.clearInterval(listTimerRef.current);
      listTimerRef.current = window.setInterval(() => {
        if (ws.readyState === WebSocket.OPEN && !pcRef.current) {
          ws.send(JSON.stringify({ type: 'listStreamers' }));
        }
      }, 1200);
    };

    let activePeerHelpers: ReturnType<typeof setupPeerConnection> | null = null;

    ws.onmessage = async (evt) => {
      if (disposed) return;
      let msg: Record<string, unknown>;
      try {
        const text =
          typeof evt.data === 'string'
            ? evt.data
            : evt.data instanceof ArrayBuffer
            ? new TextDecoder('utf-8').decode(evt.data)
            : await (evt.data as Blob).text();
        msg = JSON.parse(text) as Record<string, unknown>;
      } catch {
        return;
      }

      const type = String(msg.type || '');
      if (type === 'config') {
        if (msg.peerConnectionOptions && typeof msg.peerConnectionOptions === 'object') {
          peerOptions = msg.peerConnectionOptions as RTCConfiguration;
        }
      } else if (type === 'streamerList') {
        const ids = Array.isArray(msg.ids) ? (msg.ids as string[]) : [];
        if (ids.length > 0 && !pcRef.current) {
          const picked = ids[0];
          setStreamerId(picked);
          if (listTimerRef.current) {
            window.clearInterval(listTimerRef.current);
            listTimerRef.current = null;
          }
          ws.send(JSON.stringify({ type: 'subscribe', streamerId: picked }));
        }
      } else if (type === 'offer' && typeof msg.sdp === 'string') {
        const helpers = setupPeerConnection(ws);
        activePeerHelpers = helpers;
        await helpers.pc.setRemoteDescription({ type: 'offer', sdp: msg.sdp });
        await helpers.markRemoteDescSet();
        const answer = await helpers.pc.createAnswer();
        await helpers.pc.setLocalDescription(answer);
        ws.send(JSON.stringify({ type: 'answer', sdp: answer.sdp }));
      } else if (type === 'iceCandidate' && msg.candidate && activePeerHelpers) {
        await activePeerHelpers.pushCandidate(msg.candidate as RTCIceCandidateInit);
      }
    };

    ws.onerror = () => {
      if (!disposed) {
        setStatus('disconnected');
        scheduleReconnect(2000);
      }
    };

    ws.onclose = () => {
      if (!disposed) {
        setStatus('disconnected');
        scheduleReconnect(1500);
      }
    };

    return () => {
      disposed = true;
      cleanupAll();
    };
  }, [videoRef, reconnectSeq]);

  // Track video natural resolution once frames arrive
  useEffect(() => {
    const video = videoRef.current;
    if (!video) return;
    const onVideoFramesReady = () => {
      if (video.videoWidth > 0 && video.videoHeight > 0) {
        setResolution({ w: video.videoWidth, h: video.videoHeight });
        setStatus('connected');
      }
    };
    video.addEventListener('loadedmetadata', onVideoFramesReady);
    video.addEventListener('loadeddata', onVideoFramesReady);
    video.addEventListener('playing', onVideoFramesReady);
    video.addEventListener('resize', onVideoFramesReady);
    return () => {
      video.removeEventListener('loadedmetadata', onVideoFramesReady);
      video.removeEventListener('loadeddata', onVideoFramesReady);
      video.removeEventListener('playing', onVideoFramesReady);
      video.removeEventListener('resize', onVideoFramesReady);
    };
  }, [videoRef]);

  return {
    status,
    streamerId,
    resolution,
    sendCommand,
    reconnect,
  };
}
