import { useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { SettingsModal } from './SettingsModal';

export function Header() {
  const { pathname } = useLocation();
  const [settingsOpen, setSettingsOpen] = useState(false);

  const isActive = (path: string) =>
    pathname.startsWith(path) ? 'text-white bg-white/20' : 'text-white/70 hover:text-white hover:bg-white/10';

  return (
    <>
      <header className="bg-gradient-to-r from-indigo-600 to-purple-600 shadow-md">
        <div className="max-w-6xl mx-auto px-4 py-3 flex items-center justify-between">
          <Link to="/documents" className="text-xl font-bold text-white tracking-tight">
            问答系统
          </Link>
          <nav className="flex items-center gap-1">
            <Link
              to="/upload"
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${isActive('/upload')}`}
            >
              上传文件
            </Link>
            <Link
              to="/documents"
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${isActive('/documents')}`}
            >
              文档列表
            </Link>
            <button
              onClick={() => setSettingsOpen(true)}
              className="ml-2 p-2 rounded-lg text-white/70 hover:text-white hover:bg-white/10 transition-colors"
              title="设置 API Key"
            >
              <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                  d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.066 2.573c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.573 1.066c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.066-2.573c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
              </svg>
            </button>
          </nav>
        </div>
      </header>
      <SettingsModal open={settingsOpen} onClose={() => setSettingsOpen(false)} />
    </>
  );
}
