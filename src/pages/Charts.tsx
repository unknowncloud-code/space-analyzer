import { useMemo } from 'react';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, Legend,
  BarChart, Bar,
  AreaChart, Area,
} from 'recharts';
import { BarChart3 } from 'lucide-react';
import { useStore } from '@/store/useStore';
import {
  computeHourlyData,
  computeBehaviorDistribution,
  computeZoneUsage,
  computeSoloVsGroup,
  computeDwellTimeDistribution,
  computeSummary,
} from '@/utils/dataAggregator';

const BEHAVIOR_COLORS: Record<string, string> = {
  solo_study: '#3B82F6',
  group_discussion: '#E8A838',
  resting: '#22C55E',
  walking: '#A855F7',
  eating: '#F43F5E',
};

const ZONE_COLORS = ['#3B82F6', '#E8A838', '#22C55E', '#A855F7'];

export default function ChartsPage() {
  const images = useStore((s) => s.images);
  const results = useMemo(
    () => images.filter((i) => i.result).map((i) => i.result!),
    [images]
  );

  const hourlyData = useMemo(() => computeHourlyData(results), [results]);
  const behaviorData = useMemo(() => computeBehaviorDistribution(results), [results]);
  const zoneData = useMemo(() => computeZoneUsage(results), [results]);
  const soloGroupData = useMemo(() => computeSoloVsGroup(results), [results]);
  const dwellData = useMemo(() => computeDwellTimeDistribution(results), [results]);
  const summary = useMemo(() => computeSummary(results), [results]);

  if (results.length === 0) {
    return (
      <div className="animate-fade-in-up flex flex-col items-center justify-center py-32 text-slate-warm">
        <BarChart3 size={48} className="mb-4 text-navy-200" />
        <p className="text-base font-medium text-navy-500">暂无分析数据</p>
        <p className="text-sm mt-1">请先上传图片并完成 AI 分析</p>
      </div>
    );
  }

  return (
    <div className="animate-fade-in-up">
      <div className="mb-8">
        <h2 className="font-serif text-2xl font-bold text-navy-500">数据图表</h2>
        <p className="text-sm text-slate-warm mt-1">
          基于分析结果自动生成的可视化图表
        </p>
      </div>

      <div className="grid grid-cols-4 gap-4 mb-8">
        <div className="bg-white rounded-xl p-4 border border-navy-100/20 shadow-sm">
          <p className="text-xs text-slate-warm">分析图片数</p>
          <p className="text-2xl font-bold text-navy-500">{summary.totalImages}</p>
        </div>
        <div className="bg-white rounded-xl p-4 border border-navy-100/20 shadow-sm">
          <p className="text-xs text-slate-warm">平均人数</p>
          <p className="text-2xl font-bold text-amber-300">{summary.avgPeople}</p>
        </div>
        <div className="bg-white rounded-xl p-4 border border-navy-100/20 shadow-sm">
          <p className="text-xs text-slate-warm">高峰时段</p>
          <p className="text-2xl font-bold text-navy-500">{summary.peakHour}</p>
        </div>
        <div className="bg-white rounded-xl p-4 border border-navy-100/20 shadow-sm">
          <p className="text-xs text-slate-warm">小组 / 独处</p>
          <p className="text-lg font-bold text-navy-500">
            <span className="text-amber-300">{summary.groupCount}</span>
            <span className="text-xs font-normal text-slate-warm mx-1">/</span>
            <span className="text-blue-500">{summary.soloCount}</span>
          </p>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-6">
        <div className="bg-white rounded-xl p-6 border border-navy-100/20 shadow-sm">
          <h3 className="font-serif text-base font-semibold text-navy-500 mb-4">
            全天人数变化曲线
          </h3>
          <ResponsiveContainer width="100%" height={260}>
            <LineChart data={hourlyData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E8ECF2" />
              <XAxis dataKey="hour" tick={{ fontSize: 11, fill: '#6B7B8D' }} />
              <YAxis tick={{ fontSize: 11, fill: '#6B7B8D' }} />
              <Tooltip
                contentStyle={{
                  borderRadius: '8px',
                  border: '1px solid #C5D5E4',
                  fontSize: '12px',
                }}
              />
              <Line
                type="monotone"
                dataKey="avgPeople"
                stroke="#E8A838"
                strokeWidth={2.5}
                dot={{ fill: '#E8A838', r: 4 }}
                name="平均人数"
              />
              <Line
                type="monotone"
                dataKey="maxPeople"
                stroke="#1B2A4A"
                strokeWidth={1.5}
                strokeDasharray="5 5"
                dot={false}
                name="最大人数"
              />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-white rounded-xl p-6 border border-navy-100/20 shadow-sm">
          <h3 className="font-serif text-base font-semibold text-navy-500 mb-4">
            行为类型分布
          </h3>
          <ResponsiveContainer width="100%" height={260}>
            <PieChart>
              <Pie
                data={behaviorData}
                cx="50%"
                cy="50%"
                innerRadius={55}
                outerRadius={90}
                paddingAngle={3}
                dataKey="value"
                nameKey="name"
              >
                {behaviorData.map((entry) => (
                  <Cell
                    key={entry.behavior}
                    fill={BEHAVIOR_COLORS[entry.behavior] || '#999'}
                  />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{
                  borderRadius: '8px',
                  border: '1px solid #C5D5E4',
                  fontSize: '12px',
                }}
              />
              <Legend
                iconType="circle"
                iconSize={8}
                wrapperStyle={{ fontSize: '12px' }}
              />
            </PieChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-white rounded-xl p-6 border border-navy-100/20 shadow-sm">
          <h3 className="font-serif text-base font-semibold text-navy-500 mb-4">
            独自学习 vs 小组讨论
          </h3>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={soloGroupData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E8ECF2" />
              <XAxis dataKey="hour" tick={{ fontSize: 11, fill: '#6B7B8D' }} />
              <YAxis tick={{ fontSize: 11, fill: '#6B7B8D' }} />
              <Tooltip
                contentStyle={{
                  borderRadius: '8px',
                  border: '1px solid #C5D5E4',
                  fontSize: '12px',
                }}
              />
              <Bar dataKey="solo" fill="#3B82F6" name="独自学习" radius={[4, 4, 0, 0]} />
              <Bar dataKey="group" fill="#E8A838" name="小组讨论" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-white rounded-xl p-6 border border-navy-100/20 shadow-sm">
          <h3 className="font-serif text-base font-semibold text-navy-500 mb-4">
            空间区域使用热度
          </h3>
          <ResponsiveContainer width="100%" height={260}>
            <AreaChart data={zoneData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E8ECF2" />
              <XAxis dataKey="zone" tick={{ fontSize: 11, fill: '#6B7B8D' }} />
              <YAxis tick={{ fontSize: 11, fill: '#6B7B8D' }} />
              <Tooltip
                contentStyle={{
                  borderRadius: '8px',
                  border: '1px solid #C5D5E4',
                  fontSize: '12px',
                }}
              />
              <Area
                type="monotone"
                dataKey="count"
                stroke="#E8A838"
                fill="#E8A838"
                fillOpacity={0.3}
                strokeWidth={2}
                name="累计人数"
              />
              <Area
                type="monotone"
                dataKey="avgPeople"
                stroke="#3B82F6"
                fill="#3B82F6"
                fillOpacity={0.15}
                strokeWidth={1.5}
                strokeDasharray="5 5"
                name="平均人数"
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        <div className="col-span-2 bg-white rounded-xl p-6 border border-navy-100/20 shadow-sm">
          <h3 className="font-serif text-base font-semibold text-navy-500 mb-4">
            停留时长分布
          </h3>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={dwellData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E8ECF2" />
              <XAxis dataKey="range" tick={{ fontSize: 11, fill: '#6B7B8D' }} />
              <YAxis tick={{ fontSize: 11, fill: '#6B7B8D' }} />
              <Tooltip
                contentStyle={{
                  borderRadius: '8px',
                  border: '1px solid #C5D5E4',
                  fontSize: '12px',
                }}
              />
              <Bar dataKey="count" fill="#1B2A4A" name="频次" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
