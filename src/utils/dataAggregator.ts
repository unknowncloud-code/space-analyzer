import type { AnalysisResult, BehaviorType, ZoneType } from '@/types';
import { BEHAVIOR_LABELS, ZONE_LABELS } from '@/types';

export interface HourlyData {
  hour: string;
  avgPeople: number;
  maxPeople: number;
  minPeople: number;
}

export interface BehaviorDistribution {
  name: string;
  value: number;
  behavior: BehaviorType;
}

export interface ZoneUsage {
  zone: string;
  count: number;
  avgPeople: number;
  zoneKey: ZoneType;
}

export interface SoloVsGroupData {
  hour: string;
  solo: number;
  group: number;
}

export interface DwellTimeDistribution {
  range: string;
  count: number;
}

export function computeHourlyData(results: AnalysisResult[]): HourlyData[] {
  const hourMap = new Map<number, number[]>();
  for (const r of results) {
    const h = new Date(r.timestamp).getHours();
    if (!hourMap.has(h)) hourMap.set(h, []);
    hourMap.get(h)!.push(r.peopleCount);
  }

  const hours: HourlyData[] = [];
  for (let h = 0; h < 24; h++) {
    const counts = hourMap.get(h);
    if (counts && counts.length > 0) {
      hours.push({
        hour: `${h.toString().padStart(2, '0')}:00`,
        avgPeople: Math.round((counts.reduce((a, b) => a + b, 0) / counts.length) * 10) / 10,
        maxPeople: Math.max(...counts),
        minPeople: Math.min(...counts),
      });
    }
  }
  return hours;
}

export function computeBehaviorDistribution(results: AnalysisResult[]): BehaviorDistribution[] {
  const countMap = new Map<BehaviorType, number>();
  for (const r of results) {
    for (const b of r.behaviors) {
      countMap.set(b, (countMap.get(b) || 0) + 1);
    }
  }

  return Array.from(countMap.entries()).map(([behavior, value]) => ({
    name: BEHAVIOR_LABELS[behavior],
    value,
    behavior,
  }));
}

export function computeZoneUsage(results: AnalysisResult[]): ZoneUsage[] {
  const zoneMap = new Map<ZoneType, { count: number; people: number[] }>();
  for (const r of results) {
    for (const g of r.groups) {
      if (!zoneMap.has(g.zone)) zoneMap.set(g.zone, { count: 0, people: [] });
      const entry = zoneMap.get(g.zone)!;
      entry.count += g.size;
      entry.people.push(g.size);
    }
  }

  return Array.from(zoneMap.entries()).map(([zoneKey, data]) => ({
    zone: ZONE_LABELS[zoneKey],
    count: data.count,
    avgPeople: Math.round((data.people.reduce((a, b) => a + b, 0) / data.people.length) * 10) / 10,
    zoneKey,
  }));
}

export function computeSoloVsGroup(results: AnalysisResult[]): SoloVsGroupData[] {
  const hourMap = new Map<number, { solo: number; group: number }>();
  for (const r of results) {
    const h = new Date(r.timestamp).getHours();
    if (!hourMap.has(h)) hourMap.set(h, { solo: 0, group: 0 });
    const entry = hourMap.get(h)!;
    for (const g of r.groups) {
      if (g.size === 1) entry.solo += 1;
      else entry.group += 1;
    }
  }

  return Array.from(hourMap.entries())
    .sort(([a], [b]) => a - b)
    .map(([h, data]) => ({
      hour: `${h.toString().padStart(2, '0')}:00`,
      solo: data.solo,
      group: data.group,
    }));
}

export function computeDwellTimeDistribution(results: AnalysisResult[]): DwellTimeDistribution[] {
  const ranges = [
    { label: '0-15 分钟', min: 0, max: 15 },
    { label: '15-30 分钟', min: 15, max: 30 },
    { label: '30-60 分钟', min: 30, max: 60 },
    { label: '60-90 分钟', min: 60, max: 90 },
    { label: '90-120 分钟', min: 90, max: 120 },
  ];

  return ranges.map(({ label, min, max }) => ({
    range: label,
    count: results.filter((r) => r.dwellTime >= min && r.dwellTime < max).length,
  }));
}

export function computeSummary(results: AnalysisResult[]) {
  const totalImages = results.length;
  const totalPeople = results.reduce((sum, r) => sum + r.peopleCount, 0);
  const avgPeople = totalImages > 0 ? Math.round((totalPeople / totalImages) * 10) / 10 : 0;
  const peakResult = results.reduce(
    (max, r) => (r.peopleCount > max.peopleCount ? r : max),
    results[0]
  );
  const peakHour = peakResult
    ? `${new Date(peakResult.timestamp).getHours().toString().padStart(2, '0')}:00`
    : '--';
  const peakCount = peakResult?.peopleCount ?? 0;

  const groupCount = results.reduce(
    (sum, r) => sum + r.groups.filter((g) => g.size > 1).length,
    0
  );
  const soloCount = results.reduce(
    (sum, r) => sum + r.groups.filter((g) => g.size === 1).length,
    0
  );

  return { totalImages, totalPeople, avgPeople, peakHour, peakCount, groupCount, soloCount };
}
