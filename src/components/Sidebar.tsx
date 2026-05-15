import { NavLink, useLocation } from 'react-router-dom';
import { Upload, ScanSearch, BarChart3, FileDown } from 'lucide-react';

const navItems = [
  { to: '/upload', icon: Upload, label: '上传图片' },
  { to: '/analyze', icon: ScanSearch, label: 'AI 分析' },
  { to: '/charts', icon: BarChart3, label: '数据图表' },
  { to: '/report', icon: FileDown, label: '导出报告' },
];

export default function Sidebar() {
  const location = useLocation();

  return (
    <aside className="fixed left-0 top-0 h-screen w-[220px] bg-navy-500 text-white flex flex-col z-50">
      <div className="px-6 py-8 border-b border-navy-400/30">
        <h1 className="font-serif text-lg font-bold leading-tight tracking-wide">
          空间行为
        </h1>
        <p className="text-xs text-navy-100/60 mt-1 font-light">
          延时摄影分析平台
        </p>
      </div>

      <nav className="flex-1 px-3 py-6 space-y-1">
        {navItems.map(({ to, icon: Icon, label }, index) => {
          const isActive = location.pathname === to;
          return (
            <NavLink
              key={to}
              to={to}
              className={`flex items-center gap-3 px-4 py-3 rounded-lg text-sm transition-all duration-200 group
                ${isActive
                  ? 'bg-amber-300/15 text-amber-300 font-medium'
                  : 'text-navy-100/70 hover:bg-navy-400/20 hover:text-white'
                }`}
            >
              <Icon
                size={18}
                className={`transition-colors ${isActive ? 'text-amber-300' : 'text-navy-100/50 group-hover:text-amber-300/70'}`}
              />
              <span>{label}</span>
              {isActive && (
                <div className="ml-auto w-1.5 h-1.5 rounded-full bg-amber-300" />
              )}
            </NavLink>
          );
        })}
      </nav>

      <div className="px-6 py-5 border-t border-navy-400/30">
        <div className="flex items-center gap-2 text-xs text-navy-100/40">
          <div className="w-2 h-2 rounded-full bg-emerald-400/60" />
          <span>模拟分析模式</span>
        </div>
      </div>
    </aside>
  );
}
