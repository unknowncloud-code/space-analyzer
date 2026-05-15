import type { AnalysisResult, BehaviorType, ZoneType, InteractionLevel, GroupInfo } from '@/types';

function randomInt(min: number, max: number): number {
  return Math.floor(Math.random() * (max - min + 1)) + min;
}

function randomChoice<T>(arr: T[]): T {
  return arr[Math.floor(Math.random() * arr.length)];
}

function generateGroups(peopleCount: number): GroupInfo[] {
  if (peopleCount === 0) return [];

  const groups: GroupInfo[] = [];
  let remaining = peopleCount;
  const behaviors: BehaviorType[] = ['solo_study', 'group_discussion', 'resting', 'walking', 'eating'];
  const zones: ZoneType[] = ['zone_a', 'zone_b', 'zone_c', 'zone_d'];

  while (remaining > 0) {
    const isGroup = remaining > 1 && Math.random() > 0.5;
    const size = isGroup ? Math.min(randomInt(2, 4), remaining) : 1;
    const behavior: BehaviorType =
      size === 1
        ? randomChoice(['solo_study', 'resting', 'eating', 'walking'] as BehaviorType[])
        : randomChoice(['group_discussion', 'eating'] as BehaviorType[]);

    groups.push({
      id: `g-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
      size,
      behavior,
      zone: randomChoice(zones),
    });
    remaining -= size;
  }

  return groups;
}

export function analyzeImage(
  imageId: string,
  timestamp: Date,
  _imageData?: string
): AnalysisResult {
  const hour = timestamp.getHours();
  const isPeakHour = hour >= 9 && hour <= 16;
  const isLunchTime = hour >= 11 && hour <= 13;

  let peopleCount: number;
  if (isPeakHour) {
    peopleCount = isLunchTime ? randomInt(3, 12) : randomInt(5, 15);
  } else {
    peopleCount = randomInt(0, 5);
  }

  const groups = generateGroups(peopleCount);
  const behaviors: BehaviorType[] = groups.map((g) => g.behavior);
  const uniqueBehaviors = [...new Set(behaviors)];

  const interactionLevel: InteractionLevel =
    peopleCount === 0
      ? 'low'
      : groups.some((g) => g.behavior === 'group_discussion')
        ? 'high'
        : peopleCount > 5
          ? 'medium'
          : 'low';

  const zones: ZoneType[] = ['zone_a', 'zone_b', 'zone_c', 'zone_d'];
  const mainZone: ZoneType =
    groups.length > 0
      ? groups.reduce((prev, curr) =>
          groups.filter((g) => g.zone === prev.zone).length >=
          groups.filter((g) => g.zone === curr.zone).length
            ? prev
            : curr
        ).zone
      : randomChoice(zones);

  const dwellTime = randomInt(5, 120);

  return {
    imageId,
    timestamp,
    peopleCount,
    behaviors: uniqueBehaviors,
    interactionLevel,
    zone: mainZone,
    groups,
    dwellTime,
  };
}
