import { useCallback, useEffect, useRef } from 'react';
import { Play, Pause, RotateCcw, Users, MessageCircle, Coffee, Footprints, Utensils } from 'lucide-react';
import { useStore } from '@/store/useStore';
import { analyzeImage } from '@/utils/mockAnalyzer';
import { BEHAVIOR_LABELS, INTERACTION_LABELS, ZONE_LABELS } from '@/types';
import type { BehaviorType } from '@/types';

const BEHAVIOR_ICONS: Record<BehaviorType, React.ReactNode> = {
  solo_study: <Users size={12} />,
  group_discussion: <MessageCircle size={12} />,
  resting: <Coffee size={12} />,
  walking: <Footprints size={12} />,
  eating: <Utensils size={12} />,
};

const BEHAVIOR_COLORS: Record<BehaviorType, string> = {
  solo_study: 'bg-blue-100 text-blue-700',
  group_discussion: 'bg-amber-100 text-amber-700',
  resting: 'bg-green-100 text-green-700',
  walking: 'bg-purple-100 text-purple-700',
  eating: 'bg-rose-100 text-rose-700',
};

export default function AnalyzePage() {
  const {
    images,
    analysisStatus,
    currentIndex,
    startAnalysis,
    pauseAnalysis,
    resumeAnalysis,
    resetAnalysis,
    updateImageStatus,
    updateImageResult,
    incrementIndex,
    completeAnalysis,
  } = useStore();

  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const doneCount = images.filter((i) => i.status === 'done').length;
  const totalCount = images.length;
  const progress = totalCount > 0 ? (doneCount / totalCount) * 100 : 0;

  const results = images.filter((i) => i.result !== null).map((i) => i.result!);
  const avgPeople = results.length > 0
    ? Math.round((results.reduce((s, r) => s + r.peopleCount, 0) / results.length) * 10) / 10
    : 0;

  const behaviorCounts: Record<string, number> = {};
  for (const r of results) {
    for (const b of r.behaviors) {
      behaviorCounts[b] = (behaviorCounts[b] || 0) + 1;
    }
  }

  const processNext = useCallback(() => {
    if (analysisStatus !== 'running') return;

    const pendingImages = images.filter((i) => i.status === 'pending');
    if (pendingImages.length === 0) {
      completeAnalysis();
      return;
    }

    const image = pendingImages[0];
    updateImageStatus(image.id, 'analyzing');

    timerRef.current = setTimeout(() => {
      const timestamp = image.capturedAt || new Date();
      const result = analyzeImage(image.id, timestamp, image.thumbnail);
      updateImageResult(image.id, result);
      incrementIndex();
    }, 600 + Math.random() * 800);
  }, [analysisStatus, images, updateImageStatus, updateImageResult, incrementIndex, completeAnalysis]);

  useEffect(() => {
    if (analysisStatus === 'running') {
      processNext();
    }
    return () => {
      if (timerRef.current) {
        clearTimeout(timerRef.current);
        timerRef.current = null;
      }
    };
  }, [analysisStatus, processNext, currentIndex]);

  const handleStart = () => {
    if (images.length === 0) return;
    startAnalysis();
  };

  const currentAnalyzing = images.find((i) => i.status === 'analyzing');
  const latestResult = images.filter((i) => i.result).slice(-1)[0]?.result;

  return (
    <div className="animate-fade-in-up">
      <div className="mb-8">
        <h2 className="font-serif text-2xl font-bold text-navy-500">AI 分析</h2>
        <p className="text-sm text-slate-warm mt-1">
          逐张分析图片，识别空间中的人数、行为与互动模式
        </p>
      </div>

      <div className="mb-6">
        <div className="flex items-center gap-3 mb-2">
          <div className="flex-1 h-2 bg-navy-100/30 rounded-full overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-amber-400 to-amber-300 rounded-full transition-all duration-500 ease-out"
              style={{ width: `${progress}%` }}
            />
          </div>
          <span className="text-sm font-semibold text-navy-500 min-w-[80px] text-right">
            {doneCount} / {totalCount}
          </span>
        </div>
        <p className="text-xs text-slate-warm">
          {analysisStatus === 'completed'
            ? '分析完成'
            : analysisStatus === 'running'
              ? '正在分析中...'
              : analysisStatus === 'paused'
                ? '已暂停'
                : '等待开始'}
        </p>
      </div>

      <div className="flex gap-3 mb-8">
        {analysisStatus === 'idle' && (
          <button
            onClick={handleStart}
            disabled={images.length === 0}
            className="flex items-center gap-2 px-6 py-2.5 bg-amber-300 text-navy-700 font-semibold text-sm rounded-lg hover:bg-amber-400 transition-colors disabled:opacity-40 disabled:cursor-not-allowed animate-pulse-amber"
          >
            <Play size={16} />
            开始分析
          </button>
        )}
        {analysisStatus === 'running' && (
          <button
            onClick={pauseAnalysis}
            className="flex items-center gap-2 px-6 py-2.5 bg-navy-500 text-white font-semibold text-sm rounded-lg hover:bg-navy-400 transition-colors"
          >
            <Pause size={16} />
            暂停
          </button>
        )}
        {analysisStatus === 'paused' && (
          <button
            onClick={resumeAnalysis}
            className="flex items-center gap-2 px-6 py-2.5 bg-amber-300 text-navy-700 font-semibold text-sm rounded-lg hover:bg-amber-400 transition-colors"
          >
            <Play size={16} />
            继续
          </button>
        )}
        {analysisStatus !== 'idle' && (
          <button
            onClick={resetAnalysis}
            className="flex items-center gap-2 px-4 py-2.5 border border-navy-200 text-navy-500 text-sm rounded-lg hover:bg-navy-50 transition-colors"
          >
            <RotateCcw size={14} />
            重置
          </button>
        )}
      </div>

      <div className="grid grid-cols-3 gap-6">
        <div className="col-span-2 space-y-3 max-h-[600px] overflow-y-auto pr-2">
          {currentAnalyzing && (
            <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 animate-slide-in-right">
              <div className="flex items-center gap-3">
                <div className="w-16 h-12 rounded-lg overflow-hidden bg-navy-100">
                  <img
                    src={currentAnalyzing.thumbnail}
                    alt=""
                    className="w-full h-full object-cover"
                  />
                </div>
                <div className="flex-1">
                  <p className="text-sm font-medium text-navy-500">
                    {currentAnalyzing.fileName}
                  </p>
                  <div className="flex items-center gap-2 mt-1">
                    <div className="w-3 h-3 rounded-full bg-amber-300 animate-pulse" />
                    <span className="text-xs text-amber-600">正在识别...</span>
                  </div>
                </div>
              </div>
            </div>
          )}

          {images
            .filter((i) => i.result)
            .reverse()
            .map((img) => (
              <div
                key={img.id}
                className="bg-white rounded-xl p-4 border border-navy-100/20 shadow-sm animate-slide-in-right"
              >
                <div className="flex gap-4">
                  <div className="w-20 h-16 rounded-lg overflow-hidden bg-navy-100 flex-shrink-0">
                    <img
                      src={img.thumbnail}
                      alt=""
                      className="w-full h-full object-cover"
                    />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center justify-between mb-2">
                      <p className="text-xs text-slate-warm truncate">
                        {img.fileName}
                      </p>
                      <span className="text-xs font-bold text-navy-500">
                        {img.result!.peopleCount} 人
                      </span>
                    </div>
                    <div className="flex flex-wrap gap-1.5 mb-2">
                      {img.result!.behaviors.map((b) => (
                        <span
                          key={b}
                          className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-medium ${BEHAVIOR_COLORS[b]}`}
                        >
                          {BEHAVIOR_ICONS[b]}
                          {BEHAVIOR_LABELS[b]}
                        </span>
                      ))}
                    </div>
                    <div className="flex items-center gap-3 text-[10px] text-slate-warm">
                      <span>互动程度: <b className="text-navy-500">{INTERACTION_LABELS[img.result!.interactionLevel]}</b></span>
                      <span>主要区域: <b className="text-navy-500">{ZONE_LABELS[img.result!.zone]}</b></span>
                    </div>
                  </div>
                </div>
              </div>
            ))}

          {images.length === 0 && (
            <div className="text-center py-16 text-slate-warm">
              <p className="text-sm">请先上传图片</p>
            </div>
          )}
        </div>

        <div className="space-y-4">
          <div className="bg-white rounded-xl p-5 border border-navy-100/20 shadow-sm">
            <h4 className="text-xs font-semibold text-slate-warm uppercase tracking-wider mb-4">
              实时摘要
            </h4>
            <div className="space-y-4">
              <div>
                <p className="text-xs text-slate-warm">平均人数</p>
                <p className="text-2xl font-bold text-navy-500">{avgPeople}</p>
              </div>
              <div>
                <p className="text-xs text-slate-warm mb-2">行为分布</p>
                <div className="space-y-1.5">
                  {Object.entries(behaviorCounts)
                    .sort(([, a], [, b]) => b - a)
                    .slice(0, 5)
                    .map(([b, count]) => (
                      <div key={b} className="flex items-center justify-between">
                        <span className="text-xs text-navy-500">
                          {BEHAVIOR_LABELS[b as BehaviorType]}
                        </span>
                        <span className="text-xs font-semibold text-navy-500">
                          {count}
                        </span>
                      </div>
                    ))}
                </div>
              </div>
              <div>
                <p className="text-xs text-slate-warm">已分析</p>
                <p className="text-lg font-bold text-amber-300">
                  {doneCount} <span className="text-xs font-normal text-slate-warm">/ {totalCount}</span>
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
