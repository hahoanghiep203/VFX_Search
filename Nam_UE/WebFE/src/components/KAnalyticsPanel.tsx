import { Activity, BookOpen, Cpu } from 'lucide-react';
import type { EffectDetail, EmitterMetadata } from '../types/vfx';

interface KAnalyticsPanelProps {
  detail: EffectDetail;
  currentStep: number;
  hiddenEmitterIds: Set<string>;
}

function buildPolylinePoints(values: number[], width: number, height: number): string {
  if (values.length === 0) return '';
  const maxVal = Math.max(1e-4, ...values);
  const padY = 8;
  const usableH = height - padY * 2;
  const n = Math.max(1, values.length - 1);
  return values
    .map((v, idx) => {
      const x = values.length === 1 ? width * 0.5 : (idx / n) * width;
      const y = height - padY - (Math.max(0, v) / maxVal) * usableH;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(' ');
}

function buildNiagaraRecipeHint(em: EmitterMetadata): string {
  const renderers = em.rendererTypes?.join(' + ') || 'Sprite';
  const blend = em.static?.materialFlags?.blendMode || 'Translucent';
  const simHint =
    em.simTarget === 'Stateless'
      ? 'Stateless Emitter (nhẹ CPU/GPU, cấu hình trực tiếp theo thời gian)'
      : em.simTarget === 'GPUSim'
      ? 'GPU Compute Sim (hỗ trợ số lượng hạt lớn mượt trên GPU)'
      : 'CPU Sim (linh hoạt với collision/events/gameplay)';

  const frames = em.frames || [];
  let maxCount = 0;
  let maxSpeed = 0;
  let sumRad = 0;
  let sumAx = 0;
  let sumAng = 0;

  for (const f of frames) {
    if ((f.count || 0) > maxCount) maxCount = f.count;
    if ((f.meanSpeed || 0) > maxSpeed) maxSpeed = f.meanSpeed;
    sumRad += Math.abs(f.cylindricalVelocity?.[0] || 0);
    sumAx += f.cylindricalVelocity?.[1] || 0;
    sumAng += Math.abs(f.cylindricalVelocity?.[2] || 0);
  }

  const forces: string[] = [];
  if (frames.length > 0) {
    if (sumRad / frames.length > 0.35) forces.push('Point/Radial Velocity');
    if (Math.abs(sumAx / frames.length) > 0.35) {
      forces.push(sumAx > 0 ? 'Upward Buoyancy / Lift (+Z)' : 'Gravity Force (-Z)');
    }
    if (sumAng / frames.length > 0.35) forces.push('Vortex Velocity (xoáy)');
  }
  if (forces.length === 0) forces.push('Scale/Alpha over Life hoặc Curl Noise nhẹ');

  return `${simHint} • ${renderers} (${blend}) • Peak ${Math.round(maxCount)} hạt, tốc độ tối đa ${maxSpeed.toFixed(1)} m/s • Lực gợi ý: ${forces.join(', ')}.`;
}

export function KAnalyticsPanel({ detail, currentStep, hiddenEmitterIds }: KAnalyticsPanelProps) {
  const activeEmitters = detail.emitters.filter((e) => !hiddenEmitterIds.has(e.id));
  const emittersToUse = activeEmitters.length > 0 ? activeEmitters : detail.emitters;
  const maxFrames = Math.max(
    1,
    ...emittersToUse.map((e) => (e.frames ? e.frames.length : 0))
  );

  const countSeries: number[] = [];
  const speedSeries: number[] = [];
  const scaleSeries: number[] = [];

  for (let step = 0; step < maxFrames; step++) {
    let totalCount = 0;
    let speedSum = 0;
    let speedN = 0;
    let scaleSum = 0;
    let scaleN = 0;

    for (const em of emittersToUse) {
      const f = em.frames?.[step];
      if (!f) continue;
      totalCount += f.count || 0;
      if ((f.count || 0) > 0 || (f.meanSpeed || 0) > 0) {
        speedSum += f.meanSpeed || 0;
        speedN++;
      }
      scaleSum += f.avgScale || 0;
      scaleN++;
    }

    countSeries.push(totalCount);
    speedSeries.push(speedN > 0 ? speedSum / speedN : 0);
    scaleSeries.push(scaleN > 0 ? scaleSum / scaleN : 0);
  }

  const safeStep = Math.max(0, Math.min(currentStep, maxFrames - 1));
  const curCount = countSeries[safeStep] ?? 0;
  const curSpeed = speedSeries[safeStep] ?? 0;
  const curScale = scaleSeries[safeStep] ?? 0;

  const firstFrame = emittersToUse[0]?.frames?.[safeStep];
  const cyl = firstFrame?.cylindricalVelocity || [0, 0, 0];

  const chartW = 280;
  const chartH = 92;
  const playheadX = maxFrames > 1 ? (safeStep / (maxFrames - 1)) * chartW : chartW * 0.5;

  return (
    <div className="space-y-4">
      {/* Live Kinematic Telemetry Chart */}
      <div className="rounded-[14px] border border-[#e0e0e0] bg-[#fafafc] p-3">
        <div className="mb-2 flex items-center justify-between">
          <div className="flex items-center gap-1.5 text-[12px] font-semibold text-[#1d1d1f]">
            <Activity className="h-3.5 w-3.5 text-[#0066cc]" />
            <span>Biểu đồ Hành vi K theo Frame</span>
          </div>
          <span className="v1-tabular text-[11px] font-medium text-[#7a7a7a]">F{safeStep}</span>
        </div>

        <svg
          viewBox={`0 0 ${chartW} ${chartH}`}
          className="h-24 w-full rounded-[10px] border border-[#ebebef] bg-white"
          role="img"
          aria-label="Kinematic telemetry chart"
        >
          <line x1={0} y1={chartH / 2} x2={chartW} y2={chartH / 2} stroke="#ececef" strokeDasharray="3 3" />
          <polyline
            fill="none"
            stroke="#0066cc"
            strokeWidth="2"
            points={buildPolylinePoints(countSeries, chartW, chartH)}
          />
          <polyline
            fill="none"
            stroke="#16a34a"
            strokeWidth="1.8"
            points={buildPolylinePoints(speedSeries, chartW, chartH)}
          />
          <polyline
            fill="none"
            stroke="#d97706"
            strokeWidth="1.5"
            points={buildPolylinePoints(scaleSeries, chartW, chartH)}
          />
          <line x1={playheadX} y1={0} x2={playheadX} y2={chartH} stroke="#1d1d1f" strokeWidth="1.4" opacity="0.8" />
        </svg>

        <div className="mt-2.5 grid grid-cols-3 gap-2 text-center text-[10px]">
          <div className="rounded-[10px] border border-[#e8e8ed] bg-white px-2 py-1.5">
            <div className="font-medium text-[#0066cc]">Số hạt</div>
            <div className="v1-tabular mt-0.5 text-[12px] font-semibold text-[#1d1d1f]">{Math.round(curCount)}</div>
          </div>
          <div className="rounded-[10px] border border-[#e8e8ed] bg-white px-2 py-1.5">
            <div className="font-medium text-[#16a34a]">Tốc độ (m/s)</div>
            <div className="v1-tabular mt-0.5 text-[12px] font-semibold text-[#1d1d1f]">{curSpeed.toFixed(2)}</div>
          </div>
          <div className="rounded-[10px] border border-[#e8e8ed] bg-white px-2 py-1.5">
            <div className="font-medium text-[#d97706]">Cỡ (m)</div>
            <div className="v1-tabular mt-0.5 text-[12px] font-semibold text-[#1d1d1f]">{curScale.toFixed(2)}</div>
          </div>
        </div>

        <div className="v1-tabular mt-2 rounded-[10px] border border-[#e8e8ed] bg-white px-2.5 py-1.5 text-[10px] text-[#525252]">
          Vận tốc trụ [r, z, θ]: [{cyl[0].toFixed(2)}, {cyl[1].toFixed(2)}, {cyl[2].toFixed(2)}] m/s
        </div>
      </div>

      {/* Niagara Learner Recipe Card */}
      <div className="rounded-[14px] border border-[#e0e0e0] bg-[#fafafc] p-3">
        <div className="mb-2 flex items-center gap-1.5 text-[12px] font-semibold text-[#1d1d1f]">
          <BookOpen className="h-3.5 w-3.5 text-[#0066cc]" />
          <span>Gợi ý dựng lại trong UE5 Niagara</span>
        </div>
        <div className="divide-y divide-[#ececef] rounded-[10px] border border-[#e8e8ed] bg-white">
          {detail.emitters.map((em) => (
            <div key={em.id} className="p-2.5">
              <div className="flex items-center gap-1.5 text-[12px] font-semibold text-[#1d1d1f]">
                <Cpu className="h-3.5 w-3.5 shrink-0 text-[#0066cc]" />
                <span className="truncate">{em.id}</span>
                <span className="ml-auto rounded-full bg-[#f5f5f7] px-2 py-0.5 text-[9px] font-medium uppercase text-[#525252]">
                  {em.role}
                </span>
              </div>
              <p className="mt-1 text-[11px] leading-relaxed text-[#525252]">
                {buildNiagaraRecipeHint(em)}
              </p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
