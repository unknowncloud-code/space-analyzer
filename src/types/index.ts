export type BehaviorType = 'solo_study' | 'group_discussion' | 'resting' | 'walking' | 'eating';
export type ZoneType = 'zone_a' | 'zone_b' | 'zone_c' | 'zone_d';
export type InteractionLevel = 'low' | 'medium' | 'high';
export type AnalysisStatus = 'idle' | 'running' | 'paused' | 'completed';

export interface GroupInfo {
  id: string;
  size: number;
  behavior: BehaviorType;
  zone: ZoneType;
}

export interface AnalysisResult {
  imageId: string;
  timestamp: Date;
  peopleCount: number;
  behaviors: BehaviorType[];
  interactionLevel: InteractionLevel;
  zone: ZoneType;
  groups: GroupInfo[];
  dwellTime: number;
}

export interface ImageItem {
  id: string;
  file: File;
  fileName: string;
  capturedAt: Date | null;
  thumbnail: string;
  status: 'pending' | 'analyzing' | 'done';
  result: AnalysisResult | null;
}

export interface ReportInfo {
  title: string;
  author: string;
  date: string;
  notes: string;
}

export const BEHAVIOR_LABELS: Record<BehaviorType, string> = {
  solo_study: '独自学习',
  group_discussion: '小组讨论',
  resting: '休息',
  walking: '走动',
  eating: '饮食',
};

export const ZONE_LABELS: Record<ZoneType, string> = {
  zone_a: 'A 区（窗边）',
  zone_b: 'B 区（中央）',
  zone_c: 'C 区（角落）',
  zone_d: 'D 区（入口）',
};

export const INTERACTION_LABELS: Record<InteractionLevel, string> = {
  low: '低',
  medium: '中',
  high: '高',
};
