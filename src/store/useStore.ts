import { create } from 'zustand';
import type {
  ImageItem,
  AnalysisResult,
  AnalysisStatus,
  ReportInfo,
  BehaviorType,
  ZoneType,
  InteractionLevel,
  GroupInfo,
} from '@/types';

interface AppState {
  images: ImageItem[];
  analysisStatus: AnalysisStatus;
  currentIndex: number;
  reportInfo: ReportInfo;

  addImages: (images: ImageItem[]) => void;
  removeImage: (id: string) => void;
  clearImages: () => void;
  updateImageStatus: (id: string, status: ImageItem['status']) => void;
  updateImageResult: (id: string, result: AnalysisResult) => void;

  startAnalysis: () => void;
  pauseAnalysis: () => void;
  resumeAnalysis: () => void;
  completeAnalysis: () => void;
  incrementIndex: () => void;
  resetAnalysis: () => void;

  updateReportInfo: (info: Partial<ReportInfo>) => void;
}

export const useStore = create<AppState>((set) => ({
  images: [],
  analysisStatus: 'idle',
  currentIndex: 0,
  reportInfo: {
    title: '',
    author: '',
    date: new Date().toISOString().split('T')[0],
    notes: '',
  },

  addImages: (images) =>
    set((state) => ({ images: [...state.images, ...images] })),

  removeImage: (id) =>
    set((state) => ({
      images: state.images.filter((img) => img.id !== id),
    })),

  clearImages: () =>
    set({ images: [], analysisStatus: 'idle', currentIndex: 0 }),

  updateImageStatus: (id, status) =>
    set((state) => ({
      images: state.images.map((img) =>
        img.id === id ? { ...img, status } : img
      ),
    })),

  updateImageResult: (id, result) =>
    set((state) => ({
      images: state.images.map((img) =>
        img.id === id ? { ...img, status: 'done' as const, result } : img
      ),
    })),

  startAnalysis: () => set({ analysisStatus: 'running', currentIndex: 0 }),
  pauseAnalysis: () => set({ analysisStatus: 'paused' }),
  resumeAnalysis: () => set({ analysisStatus: 'running' }),
  completeAnalysis: () => set({ analysisStatus: 'completed' }),
  incrementIndex: () => set((state) => ({ currentIndex: state.currentIndex + 1 })),
  resetAnalysis: () => set({ analysisStatus: 'idle', currentIndex: 0 }),

  updateReportInfo: (info) =>
    set((state) => ({
      reportInfo: { ...state.reportInfo, ...info },
    })),
}));
