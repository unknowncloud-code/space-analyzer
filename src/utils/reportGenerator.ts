import jsPDF from 'jspdf';
import type { AnalysisResult } from '@/types';
import { BEHAVIOR_LABELS, ZONE_LABELS, INTERACTION_LABELS } from '@/types';
import type { ReportInfo } from '@/types';
import {
  computeHourlyData,
  computeBehaviorDistribution,
  computeZoneUsage,
  computeSoloVsGroup,
  computeSummary,
} from './dataAggregator';

export function generateReport(reportInfo: ReportInfo, results: AnalysisResult[]): void {
  const doc = new jsPDF({ orientation: 'portrait', unit: 'mm', format: 'a4' });
  const pageWidth = doc.internal.pageSize.getWidth();
  const margin = 20;
  const contentWidth = pageWidth - margin * 2;
  let y = margin;

  const addTitle = (text: string, size: number = 18) => {
    doc.setFontSize(size);
    doc.setFont('helvetica', 'bold');
    doc.text(text, pageWidth / 2, y, { align: 'center' });
    y += size * 0.6;
  };

  const addSubtitle = (text: string) => {
    doc.setFontSize(12);
    doc.setFont('helvetica', 'bold');
    doc.text(text, margin, y);
    y += 8;
  };

  const addText = (text: string) => {
    doc.setFontSize(10);
    doc.setFont('helvetica', 'normal');
    const lines = doc.splitTextToSize(text, contentWidth);
    doc.text(lines, margin, y);
    y += lines.length * 5;
  };

  const addSeparator = () => {
    doc.setDrawColor(200, 200, 200);
    doc.line(margin, y, pageWidth - margin, y);
    y += 6;
  };

  const checkPage = () => {
    if (y > 270) {
      doc.addPage();
      y = margin;
    }
  };

  addTitle(reportInfo.title || 'Space Analysis Report', 20);
  y += 4;
  doc.setFontSize(10);
  doc.setFont('helvetica', 'normal');
  doc.text(`Author: ${reportInfo.author || '--'}`, pageWidth / 2, y, { align: 'center' });
  y += 5;
  doc.text(`Date: ${reportInfo.date || '--'}`, pageWidth / 2, y, { align: 'center' });
  y += 10;
  addSeparator();

  if (results.length === 0) {
    addText('No analysis data available.');
    doc.save(`${reportInfo.title || 'report'}.pdf`);
    return;
  }

  const summary = computeSummary(results);

  addSubtitle('1. Overview');
  addText(`Total images analyzed: ${summary.totalImages}`);
  addText(`Average people per image: ${summary.avgPeople}`);
  addText(`Peak hour: ${summary.peakHour} (${summary.peakCount} people)`);
  addText(`Solo activities: ${summary.soloCount} | Group activities: ${summary.groupCount}`);
  y += 4;
  addSeparator();

  checkPage();
  addSubtitle('2. Hourly People Count');
  const hourlyData = computeHourlyData(results);
  const tableTop = y;
  doc.setFontSize(9);
  doc.setFont('helvetica', 'bold');
  doc.text('Time', margin, tableTop);
  doc.text('Avg', margin + 40, tableTop);
  doc.text('Max', margin + 70, tableTop);
  doc.text('Min', margin + 100, tableTop);
  y = tableTop + 5;
  doc.setFont('helvetica', 'normal');
  for (const row of hourlyData) {
    checkPage();
    doc.text(row.hour, margin, y);
    doc.text(String(row.avgPeople), margin + 40, y);
    doc.text(String(row.maxPeople), margin + 70, y);
    doc.text(String(row.minPeople), margin + 100, y);
    y += 4;
  }
  y += 4;
  addSeparator();

  checkPage();
  addSubtitle('3. Behavior Distribution');
  const behaviorData = computeBehaviorDistribution(results);
  for (const item of behaviorData) {
    checkPage();
    const pct = ((item.value / results.length) * 100).toFixed(1);
    addText(`${item.name}: ${item.value} occurrences (${pct}%)`);
  }
  y += 4;
  addSeparator();

  checkPage();
  addSubtitle('4. Zone Usage');
  const zoneData = computeZoneUsage(results);
  for (const item of zoneData) {
    checkPage();
    addText(`${item.zone}: ${item.count} people total, avg ${item.avgPeople} per group`);
  }
  y += 4;
  addSeparator();

  checkPage();
  addSubtitle('5. Solo vs Group');
  const soloGroup = computeSoloVsGroup(results);
  for (const item of soloGroup) {
    checkPage();
    addText(`${item.hour} - Solo: ${item.solo}, Group: ${item.group}`);
  }
  y += 4;
  addSeparator();

  if (reportInfo.notes) {
    checkPage();
    addSubtitle('6. Notes');
    addText(reportInfo.notes);
  }

  doc.save(`${reportInfo.title || 'space-analysis-report'}.pdf`);
}
