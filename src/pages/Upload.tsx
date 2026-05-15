import { useCallback, useState, useRef } from 'react';
import { Upload, ImagePlus, X, Clock, Hash } from 'lucide-react';
import { useStore } from '@/store/useStore';
import type { ImageItem } from '@/types';
import exifr from 'exifr';

function generateId(): string {
  return `img-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
}

async function extractTimestamp(file: File): Promise<Date | null> {
  try {
    const exif = await exifr.parse(file, { tiff: true, exif: true });
    if (exif?.DateTimeOriginal) return new Date(exif.DateTimeOriginal);
    if (exif?.CreateDate) return new Date(exif.CreateDate);
  } catch {}

  const nameMatch = file.name.match(/(\d{4})[_-]?(\d{2})[_-]?(\d{2})[_-]?(\d{2})[_-]?(\d{2})[_-]?(\d{2})/);
  if (nameMatch) {
    const [, y, mo, d, h, mi, s] = nameMatch;
    return new Date(+y, +mo - 1, +d, +h, +mi, +s || 0);
  }

  return new Date(file.lastModified);
}

async function createThumbnail(file: File): Promise<string> {
  return new Promise((resolve) => {
    const reader = new FileReader();
    reader.onload = (e) => resolve(e.target?.result as string);
    reader.readAsDataURL(file);
  });
}

export default function UploadPage() {
  const { images, addImages, removeImage, clearImages } = useStore();
  const [isDragging, setIsDragging] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const processFiles = useCallback(async (files: FileList | File[]) => {
    setIsProcessing(true);
    const fileArray = Array.from(files).filter((f) =>
      /\.(jpe?g|png|webp|bmp)$/i.test(f.name)
    );

    const newImages: ImageItem[] = [];
    for (const file of fileArray) {
      const [thumbnail, capturedAt] = await Promise.all([
        createThumbnail(file),
        extractTimestamp(file),
      ]);
      newImages.push({
        id: generateId(),
        file,
        fileName: file.name,
        capturedAt,
        thumbnail,
        status: 'pending',
        result: null,
      });
    }

    addImages(newImages);
    setIsProcessing(false);
  }, [addImages]);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files.length > 0) {
      processFiles(e.dataTransfer.files);
    }
  }, [processFiles]);

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  }, []);

  const handleDragLeave = useCallback(() => {
    setIsDragging(false);
  }, []);

  const handleClick = useCallback(() => {
    fileInputRef.current?.click();
  }, []);

  const handleFileChange = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      processFiles(e.target.files);
      e.target.value = '';
    }
  }, [processFiles]);

  const sortedImages = [...images].sort((a, b) => {
    if (a.capturedAt && b.capturedAt) return a.capturedAt.getTime() - b.capturedAt.getTime();
    return a.fileName.localeCompare(b.fileName);
  });

  const timeRange = (() => {
    const withTime = images.filter((i) => i.capturedAt);
    if (withTime.length < 2) return null;
    const times = withTime.map((i) => i.capturedAt!.getTime());
    const start = new Date(Math.min(...times));
    const end = new Date(Math.max(...times));
    return { start, end };
  })();

  const formatTime = (d: Date) =>
    `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;

  return (
    <div className="animate-fade-in-up">
      <div className="mb-8">
        <h2 className="font-serif text-2xl font-bold text-navy-500">上传图片</h2>
        <p className="text-sm text-slate-warm mt-1">
          将延时摄影照片拖入下方区域，或点击选择文件
        </p>
      </div>

      <div className="grid grid-cols-3 gap-4 mb-6">
        <div className="bg-white rounded-xl p-4 border border-navy-100/30 shadow-sm">
          <div className="flex items-center gap-2 text-slate-warm text-xs mb-1">
            <Hash size={14} />
            <span>图片总数</span>
          </div>
          <p className="text-2xl font-bold text-navy-500">{images.length}</p>
        </div>
        <div className="bg-white rounded-xl p-4 border border-navy-100/30 shadow-sm">
          <div className="flex items-center gap-2 text-slate-warm text-xs mb-1">
            <Clock size={14} />
            <span>时间范围</span>
          </div>
          <p className="text-sm font-semibold text-navy-500">
            {timeRange
              ? `${formatTime(timeRange.start)} — ${formatTime(timeRange.end)}`
              : '--'}
          </p>
        </div>
        <div className="bg-white rounded-xl p-4 border border-navy-100/30 shadow-sm">
          <div className="flex items-center gap-2 text-slate-warm text-xs mb-1">
            <ImagePlus size={14} />
            <span>待分析</span>
          </div>
          <p className="text-2xl font-bold text-amber-300">
            {images.filter((i) => i.status === 'pending').length}
          </p>
        </div>
      </div>

      <div
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onClick={handleClick}
        className={`relative border-2 border-dashed rounded-2xl p-12 text-center cursor-pointer transition-all duration-300
          ${isDragging
            ? 'border-amber-300 bg-amber-50/50 scale-[1.01]'
            : 'border-navy-200/50 bg-white hover:border-amber-300/50 hover:bg-amber-50/20'
          }
          ${isProcessing ? 'pointer-events-none opacity-60' : ''}`}
      >
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept="image/jpeg,image/png,image/webp,image/bmp"
          onChange={handleFileChange}
          className="hidden"
        />
        <div className={`transition-transform duration-300 ${isDragging ? 'scale-110' : ''}`}>
          <Upload
            size={40}
            className={`mx-auto mb-4 ${isDragging ? 'text-amber-300' : 'text-navy-200'}`}
          />
          <p className="text-navy-500 font-medium text-base mb-1">
            {isProcessing ? '正在处理...' : '拖拽图片到此处，或点击选择文件'}
          </p>
          <p className="text-slate-warm text-xs">
            支持 JPG、PNG、WebP、BMP 格式，可批量上传
          </p>
        </div>
      </div>

      {images.length > 0 && (
        <div className="mt-8">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-serif text-lg font-semibold text-navy-500">
              已上传图片
            </h3>
            <button
              onClick={clearImages}
              className="text-xs text-red-400 hover:text-red-600 transition-colors px-3 py-1.5 rounded-lg hover:bg-red-50"
            >
              清空全部
            </button>
          </div>
          <div className="grid grid-cols-4 gap-3">
            {sortedImages.map((img, idx) => (
              <div
                key={img.id}
                className="group relative bg-white rounded-xl overflow-hidden border border-navy-100/20 shadow-sm hover:shadow-md transition-shadow"
                style={{ animationDelay: `${idx * 30}ms` }}
              >
                <div className="aspect-[4/3] overflow-hidden">
                  <img
                    src={img.thumbnail}
                    alt={img.fileName}
                    className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                  />
                </div>
                <div className="p-2.5">
                  <p className="text-xs text-navy-500 truncate font-medium">
                    {img.fileName}
                  </p>
                  {img.capturedAt && (
                    <p className="text-[10px] text-slate-warm mt-0.5">
                      {formatTime(img.capturedAt)}
                    </p>
                  )}
                </div>
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    removeImage(img.id);
                  }}
                  className="absolute top-2 right-2 w-6 h-6 rounded-full bg-navy-500/60 text-white flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity hover:bg-red-500"
                >
                  <X size={12} />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
