## 1. 架构设计

```mermaid
flowchart TB
    subgraph "前端层"
        A["React 单页应用"]
        A1["图片上传模块"]
        A2["AI 分析模块"]
        A3["数据图表模块"]
        A4["报告导出模块"]
    end
    subgraph "数据处理层"
        B["EXIF 解析 (exifr)"]
        C["模拟 AI 分析引擎"]
        D["数据聚合与统计"]
    end
    subgraph "可视化层"
        E["Recharts 图表库"]
        F["jsPDF 报告生成"]
    end
    A1 --> B
    A2 --> C
    C --> D
    D --> E
    D --> F
```

## 2. 技术说明

- **前端框架**：React 18 + TypeScript + Vite
- **样式方案**：Tailwind CSS 3
- **图表库**：Recharts（基于 React 的声明式图表）
- **PDF 生成**：jsPDF + html2canvas
- **EXIF 解析**：exifr（浏览器端读取图片 EXIF 时间信息）
- **状态管理**：React Context + useReducer（轻量级，无需 Redux）
- **后端服务**：无后端，AI 分析采用模拟引擎（前端本地模拟识别结果，架构预留真实 API 接入点）
- **数据存储**：浏览器 IndexedDB（存储上传图片与分析结果，避免刷新丢失）

### AI 分析策略

由于本应用的核心是 AI 视觉分析，但实际部署需要接入大模型 API（如 GPT-4V、Claude Vision 等），当前版本采用**模拟分析引擎**方案：

1. 前端上传图片后，模拟引擎根据图片元数据（时间、文件名）生成合理的分析结果
2. 模拟结果包含：人数（随机 0-15）、行为类型（独自学习/小组讨论/休息/走动/饮食）、互动程度（低/中/高）、空间区域（A/B/C/D 区）
3. 代码架构中预留 `analyzeImage` 接口，后续只需替换为真实 API 调用即可无缝切换

## 3. 路由定义

| 路由 | 用途 |
|------|------|
| `/` | 重定向至上传页 |
| `/upload` | 图片上传与预览 |
| `/analyze` | AI 分析进度与实时结果 |
| `/charts` | 可视化图表展示 |
| `/report` | 报告信息填写与导出 |

## 4. API 定义

无后端 API。前端模拟分析引擎接口定义：

```typescript
interface AnalysisResult {
  imageId: string;
  timestamp: Date;
  peopleCount: number;
  behaviors: BehaviorType[];
  interactionLevel: 'low' | 'medium' | 'high';
  zone: ZoneType;
  groups: GroupInfo[];
  dwellTime: number;
}

type BehaviorType = 'solo_study' | 'group_discussion' | 'resting' | 'walking' | 'eating';

type ZoneType = 'zone_a' | 'zone_b' | 'zone_c' | 'zone_d';

interface GroupInfo {
  size: number;
  behavior: BehaviorType;
  zone: ZoneType;
}

interface AnalysisProgress {
  current: number;
  total: number;
  status: 'idle' | 'running' | 'paused' | 'completed';
  currentResult: AnalysisResult | null;
  allResults: AnalysisResult[];
}
```

## 5. 服务器架构图

不适用（纯前端应用）

## 6. 数据模型

### 6.1 数据模型定义

```mermaid
erDiagram
    "ImageBatch" ||--o{ "ImageItem" : "contains"
    "ImageItem" ||--o| "AnalysisResult" : "produces"
    "AnalysisResult" ||--o{ "GroupInfo" : "contains"

    "ImageBatch" {
        string batchId PK
        number totalCount
        datetime startTime
        datetime endTime
        datetime createdAt
    }

    "ImageItem" {
        string imageId PK
        string batchId FK
        string fileName
        datetime capturedAt
        blob thumbnail
        string status
    }

    "AnalysisResult" {
        string resultId PK
        string imageId FK
        number peopleCount
        string interactionLevel
        string zone
        number dwellTime
    }

    "GroupInfo" {
        string groupId PK
        string resultId FK
        number size
        string behavior
        string zone
    }
```

### 6.2 数据定义语言

使用 IndexedDB 存储，数据结构通过 TypeScript 接口定义（见上方 API 定义），无需 DDL。
