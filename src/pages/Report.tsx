import { useState, useMemo } from 'react';
import { FileDown, FileText, User, Calendar, StickyNote } from 'lucide-react';
import { useStore } from '@/store/useStore';
import { generateReport } from '@/utils/reportGenerator';
import { computeSummary, computeHourlyData, computeBehaviorDistribution, computeZoneUsage } from '@/utils/dataAggregator';

export default function ReportPage() {
  const { reportInfo, updateReportInfo, images } = useStore();
  const [isGenerating, setIsGenerating] = useState(false);

  const results = useMemo(
    () => images.filter((i) => i.result).map((i) => i.result!),
    [images]
  );

  const summary = useMemo(() => computeSummary(results), [results]);
  const hourlyData = useMemo(() => computeHourlyData(results), [results]);
  const behaviorData = useMemo(() => computeBehaviorDistribution(results), [results]);
  const zoneData = useMemo(() => computeZoneUsage(results), [results]);

  const handleGenerate = () => {
    setIsGenerating(true);
    setTimeout(() => {
      generateReport(reportInfo, results);
      setIsGenerating(false);
    }, 1200);
  };

  const hasData = results.length > 0;

  return (
    <div className="animate-fade-in-up">
      <div className="mb-8">
        <h2 className="font-serif text-2xl font-bold text-navy-500">导出报告</h2>
        <p className="text-sm text-slate-warm mt-1">
          填写报告信息后生成完整的分析报告 PDF
        </p>
      </div>

      <div className="grid grid-cols-2 gap-8">
        <div>
          <div className="bg-white rounded-xl p-6 border border-navy-100/20 shadow-sm">
            <h3 className="font-serif text-base font-semibold text-navy-500 mb-5">
              报告信息
            </h3>
            <div className="space-y-4">
              <div>
                <label className="flex items-center gap-1.5 text-xs font-medium text-slate-warm mb-1.5">
                  <FileText size={12} />
                  报告标题
                </label>
                <input
                  type="text"
                  value={reportInfo.title}
                  onChange={(e) => updateReportInfo({ title: e.target.value })}
                  placeholder="例：图书馆一层非正式学习空间行为观测报告"
                  className="w-full px-4 py-2.5 rounded-lg border border-navy-100/40 text-sm text-navy-500 placeholder:text-navy-200 focus:outline-none focus:border-amber-300 focus:ring-1 focus:ring-amber-300/30 transition-colors"
                />
              </div>
              <div>
                <label className="flex items-center gap-1.5 text-xs font-medium text-slate-warm mb-1.5">
                  <User size={12} />
                  研究者姓名
                </label>
                <input
                  type="text"
                  value={reportInfo.author}
                  onChange={(e) => updateReportInfo({ author: e.target.value })}
                  placeholder="请输入姓名"
                  className="w-full px-4 py-2.5 rounded-lg border border-navy-100/40 text-sm text-navy-500 placeholder:text-navy-200 focus:outline-none focus:border-amber-300 focus:ring-1 focus:ring-amber-300/30 transition-colors"
                />
              </div>
              <div>
                <label className="flex items-center gap-1.5 text-xs font-medium text-slate-warm mb-1.5">
                  <Calendar size={12} />
                  研究日期
                </label>
                <input
                  type="date"
                  value={reportInfo.date}
                  onChange={(e) => updateReportInfo({ date: e.target.value })}
                  className="w-full px-4 py-2.5 rounded-lg border border-navy-100/40 text-sm text-navy-500 focus:outline-none focus:border-amber-300 focus:ring-1 focus:ring-amber-300/30 transition-colors"
                />
              </div>
              <div>
                <label className="flex items-center gap-1.5 text-xs font-medium text-slate-warm mb-1.5">
                  <StickyNote size={12} />
                  备注说明
                </label>
                <textarea
                  value={reportInfo.notes}
                  onChange={(e) => updateReportInfo({ notes: e.target.value })}
                  placeholder="可选：关于本次观测的补充说明"
                  rows={3}
                  className="w-full px-4 py-2.5 rounded-lg border border-navy-100/40 text-sm text-navy-500 placeholder:text-navy-200 focus:outline-none focus:border-amber-300 focus:ring-1 focus:ring-amber-300/30 transition-colors resize-none"
                />
              </div>
            </div>
          </div>

          <button
            onClick={handleGenerate}
            disabled={!hasData || isGenerating}
            className="mt-6 w-full flex items-center justify-center gap-2 px-6 py-3 bg-amber-300 text-navy-700 font-semibold text-sm rounded-xl hover:bg-amber-400 transition-all disabled:opacity-40 disabled:cursor-not-allowed"
          >
            <FileDown size={18} />
            {isGenerating ? '正在生成...' : '生成并下载 PDF 报告'}
          </button>

          {!hasData && (
            <p className="text-xs text-red-400 mt-2 text-center">
              请先完成图片分析后再生成报告
            </p>
          )}
        </div>

        <div>
          <div className="bg-white rounded-xl border border-navy-100/20 shadow-sm overflow-hidden">
            <div className="bg-navy-500 px-6 py-3">
              <h4 className="text-white text-sm font-semibold">报告预览</h4>
            </div>
            <div className="p-6 space-y-5">
              <div className="text-center border-b border-navy-100/20 pb-5">
                <h3 className="font-serif text-lg font-bold text-navy-500">
                  {reportInfo.title || '空间行为分析报告'}
                </h3>
                <p className="text-xs text-slate-warm mt-1">
                  {reportInfo.author || '研究者'} · {reportInfo.date || '日期'}
                </p>
              </div>

              <div>
                <h5 className="text-xs font-semibold text-slate-warm uppercase tracking-wider mb-2">
                  概览数据
                </h5>
                <div className="grid grid-cols-2 gap-2">
                  <div className="bg-cream rounded-lg p-3">
                    <p className="text-[10px] text-slate-warm">分析图片数</p>
                    <p className="text-sm font-bold text-navy-500">{summary.totalImages}</p>
                  </div>
                  <div className="bg-cream rounded-lg p-3">
                    <p className="text-[10px] text-slate-warm">平均人数</p>
                    <p className="text-sm font-bold text-amber-300">{summary.avgPeople}</p>
                  </div>
                  <div className="bg-cream rounded-lg p-3">
                    <p className="text-[10px] text-slate-warm">高峰时段</p>
                    <p className="text-sm font-bold text-navy-500">{summary.peakHour}</p>
                  </div>
                  <div className="bg-cream rounded-lg p-3">
                    <p className="text-[10px] text-slate-warm">高峰人数</p>
                    <p className="text-sm font-bold text-navy-500">{summary.peakCount}</p>
                  </div>
                </div>
              </div>

              {behaviorData.length > 0 && (
                <div>
                  <h5 className="text-xs font-semibold text-slate-warm uppercase tracking-wider mb-2">
                    行为分布
                  </h5>
                  <div className="space-y-1.5">
                    {behaviorData.map((item) => (
                      <div key={item.behavior} className="flex items-center justify-between">
                        <span className="text-xs text-navy-500">{item.name}</span>
                        <div className="flex items-center gap-2">
                          <div className="w-20 h-1.5 bg-navy-100/30 rounded-full overflow-hidden">
                            <div
                              className="h-full bg-amber-300 rounded-full"
                              style={{
                                width: `${Math.min(100, (item.value / results.length) * 100)}%`,
                              }}
                            />
                          </div>
                          <span className="text-xs font-medium text-navy-500 w-6 text-right">
                            {item.value}
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {zoneData.length > 0 && (
                <div>
                  <h5 className="text-xs font-semibold text-slate-warm uppercase tracking-wider mb-2">
                    区域使用
                  </h5>
                  <div className="space-y-1.5">
                    {zoneData.map((item, idx) => (
                      <div key={item.zoneKey} className="flex items-center justify-between">
                        <div className="flex items-center gap-1.5">
                          <div
                            className="w-2 h-2 rounded-full"
                            style={{ backgroundColor: ZONE_COLORS[idx] || '#999' }}
                          />
                          <span className="text-xs text-navy-500">{item.zone}</span>
                        </div>
                        <span className="text-xs font-medium text-navy-500">
                          {item.count} 人次
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {hourlyData.length > 0 && (
                <div>
                  <h5 className="text-xs font-semibold text-slate-warm uppercase tracking-wider mb-2">
                    时段统计
                  </h5>
                  <div className="max-h-32 overflow-y-auto">
                    <table className="w-full text-xs">
                      <thead>
                        <tr className="text-slate-warm">
                          <th className="text-left py-1">时段</th>
                          <th className="text-right py-1">平均</th>
                          <th className="text-right py-1">最大</th>
                        </tr>
                      </thead>
                      <tbody>
                        {hourlyData.map((row) => (
                          <tr key={row.hour} className="text-navy-500">
                            <td className="py-1">{row.hour}</td>
                            <td className="text-right">{row.avgPeople}</td>
                            <td className="text-right">{row.maxPeople}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

const ZONE_COLORS = ['#3B82F6', '#E8A838', '#22C55E', '#A855F7'];
