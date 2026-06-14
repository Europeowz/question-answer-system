import { useEffect, useRef, useState } from 'react';
import api from '../../api/client';
import toast from 'react-hot-toast';

interface ProviderStatus {
  id: string;
  name: string;
  configured: boolean;
  masked_key: string;
  has_vision: boolean;
}

interface SettingsData {
  providers: ProviderStatus[];
  active_provider: string;
  vision_provider: string;
}

const PROVIDER_ICONS: Record<string, string> = {
  anthropic: 'bg-orange-100 text-orange-600',
  openai: 'bg-green-100 text-green-600',
  deepseek: 'bg-blue-100 text-blue-600',
  qwen: 'bg-purple-100 text-purple-600',
};

const PROVIDER_ICON_LETTERS: Record<string, string> = {
  anthropic: 'C',
  openai: 'G',
  deepseek: 'D',
  qwen: '千',
};

export function SettingsModal({ open, onClose }: { open: boolean; onClose: () => void }) {
  const [settings, setSettings] = useState<SettingsData | null>(null);
  const [textProvider, setTextProvider] = useState('');
  const [visionProvider, setVisionProvider] = useState('');
  const [apiKey, setApiKey] = useState('');
  const [keyTarget, setKeyTarget] = useState<'text' | 'vision'>('text');
  const [saving, setSaving] = useState(false);
  const [showKey, setShowKey] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (open) {
      api.get<SettingsData>('/settings').then(({ data }) => {
        setSettings(data);
        setTextProvider(data.active_provider);
        setVisionProvider(data.vision_provider);
      }).catch(() => {});
      setTimeout(() => inputRef.current?.focus(), 150);
    }
  }, [open]);

  const handleSelectTextProvider = async (id: string) => {
    setTextProvider(id);
    try {
      await api.post('/settings/provider', { provider: id });
      toast.success('文本供应商已切换');
    } catch { toast.error('切换失败'); }
  };

  const handleSelectVisionProvider = async (id: string) => {
    setVisionProvider(id);
    try {
      await api.post('/settings/vision-provider', { provider: id });
      toast.success('识图供应商已切换');
    } catch (err: any) {
      toast.error(err?.response?.data?.detail || '切换失败');
    }
  };

  const handleSaveKey = async () => {
    if (!apiKey.trim()) return;
    const provider = keyTarget === 'vision' ? visionProvider : textProvider;
    if (!provider) return;
    setSaving(true);
    try {
      await api.post('/settings/apikey', { provider, api_key: apiKey.trim() });
      setApiKey('');
      toast.success('API Key 已保存');
      const { data } = await api.get<SettingsData>('/settings');
      setSettings(data);
    } catch (err: any) {
      toast.error(err?.response?.data?.detail || '保存失败');
    } finally {
      setSaving(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') handleSaveKey();
    if (e.key === 'Escape') onClose();
  };

  const currentKeyProvider = keyTarget === 'vision' ? visionProvider : textProvider;
  const currentProviderInfo = settings?.providers.find(p => p.id === currentKeyProvider);
  const visionProviders = settings?.providers.filter(p => p.has_vision) || [];

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center">
      <div className="absolute inset-0 bg-black/40" onClick={onClose} />
      <div className="relative bg-white rounded-2xl shadow-xl p-6 w-full max-w-lg mx-4 max-h-[90vh] overflow-auto">

        {/* Header */}
        <div className="flex items-center justify-between mb-5">
          <h2 className="text-lg font-semibold text-gray-900">AI 供应商设置</h2>
          <button onClick={onClose} className="p-1 text-gray-400 hover:text-gray-600 transition-colors">
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {/* ====== TEXT PROVIDER ====== */}
        <div className="mb-5 p-4 bg-gray-50 rounded-xl">
          <div className="flex items-center gap-2 mb-3">
            <span className="text-xs font-bold uppercase tracking-wider text-gray-500 bg-gray-200 px-2 py-0.5 rounded">
              文本处理
            </span>
            <span className="text-xs text-gray-400">题目识别 · 分类 · 答案提取 · 生成</span>
          </div>

          <div className="grid grid-cols-4 gap-2">
            {settings?.providers.map((p) => (
              <button
                key={p.id}
                onClick={() => handleSelectTextProvider(p.id)}
                className={`flex flex-col items-center gap-1.5 py-3 px-2 rounded-xl border-2 transition-all text-sm ${
                  textProvider === p.id
                    ? 'border-indigo-500 bg-indigo-50 shadow-sm'
                    : 'border-gray-200 hover:border-gray-300 bg-white'
                }`}
              >
                <span className={`w-8 h-8 rounded-lg flex items-center justify-center text-xs font-bold ${PROVIDER_ICONS[p.id]}`}>
                  {PROVIDER_ICON_LETTERS[p.id]}
                </span>
                <span className="text-xs font-medium text-gray-700">{p.name}</span>
                <span className={`text-[10px] ${p.configured ? 'text-green-600' : 'text-gray-400'}`}>
                  {p.configured ? '已配置' : '未配置'}
                </span>
              </button>
            ))}
          </div>
        </div>

        {/* ====== VISION PROVIDER ====== */}
        <div className="mb-5 p-4 bg-amber-50 rounded-xl">
          <div className="flex items-center gap-2 mb-3">
            <span className="text-xs font-bold uppercase tracking-wider text-amber-700 bg-amber-200 px-2 py-0.5 rounded">
              图片识别
            </span>
            <span className="text-xs text-amber-600">PDF 图片题 OCR · 图表文字提取</span>
          </div>

          <div className="grid grid-cols-3 gap-2">
            {visionProviders.map((p) => (
              <button
                key={p.id}
                onClick={() => handleSelectVisionProvider(p.id)}
                className={`flex flex-col items-center gap-1.5 py-3 px-2 rounded-xl border-2 transition-all text-sm ${
                  visionProvider === p.id
                    ? 'border-amber-500 bg-amber-50 shadow-sm'
                    : 'border-gray-200 hover:border-gray-300 bg-white'
                }`}
              >
                <span className={`w-8 h-8 rounded-lg flex items-center justify-center text-xs font-bold ${PROVIDER_ICONS[p.id]}`}>
                  {PROVIDER_ICON_LETTERS[p.id]}
                </span>
                <span className="text-xs font-medium text-gray-700">{p.name}</span>
                <span className={`text-[10px] ${p.configured ? 'text-green-600' : 'text-gray-400'}`}>
                  {p.configured ? '已配置' : '未配置'}
                </span>
              </button>
            ))}
          </div>

          {/* Vision provider note */}
          <p className="text-xs text-amber-500 mt-2">
            💡 DeepSeek 不支持图片识别。建议选千问或 Claude 做识图。
          </p>
        </div>

        {/* ====== API KEY INPUT ====== */}
        {currentProviderInfo && (
          <div className="border-t border-gray-100 pt-4">
            <div className="flex items-center gap-2 mb-3">
              {/* Toggle key target */}
              <div className="flex rounded-lg bg-gray-100 p-0.5">
                <button
                  onClick={() => setKeyTarget('text')}
                  className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
                    keyTarget === 'text' ? 'bg-white text-gray-800 shadow-sm' : 'text-gray-500'
                  }`}
                >
                  文本 Key
                </button>
                <button
                  onClick={() => setKeyTarget('vision')}
                  className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
                    keyTarget === 'vision' ? 'bg-white text-gray-800 shadow-sm' : 'text-gray-500'
                  }`}
                >
                  识图 Key
                </button>
              </div>
            </div>

            <div className="flex items-center gap-2 mb-2">
              <span className={`w-6 h-6 rounded-md flex items-center justify-center text-[10px] font-bold ${PROVIDER_ICONS[currentKeyProvider]}`}>
                {PROVIDER_ICON_LETTERS[currentKeyProvider]}
              </span>
              <span className="text-sm font-medium text-gray-700">
                {currentProviderInfo.name}
                <span className="text-xs text-gray-400 ml-1">
                  {keyTarget === 'vision' ? '识图' : '文本'} Key
                </span>
              </span>
              {currentProviderInfo.configured && (
                <span className="text-xs text-green-600 bg-green-50 px-2 py-0.5 rounded-full">
                  {currentProviderInfo.masked_key}
                </span>
              )}
            </div>

            <div className="relative">
              <input
                ref={inputRef}
                type={showKey ? 'text' : 'password'}
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder={`输入 ${currentProviderInfo.name} API Key`}
                className="w-full px-4 py-2.5 pr-20 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none"
              />
              <button onClick={() => setShowKey(!showKey)} className="absolute right-14 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600">
                {showKey ? (
                  <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13.875 18.825A10.05 10.05 0 0112 19c-4.478 0-8.268-2.943-9.543-7a9.97 9.97 0 011.563-3.029m5.858.908a3 3 0 114.243 4.243M9.878 9.878l4.242 4.242" /></svg>
                ) : (
                  <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" /><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" /></svg>
                )}
              </button>
              <button onClick={() => { setApiKey(''); inputRef.current?.focus(); }} className="absolute right-8 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600">
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" /></svg>
              </button>
            </div>

            <button
              onClick={handleSaveKey}
              disabled={!apiKey.trim() || saving}
              className="w-full mt-3 py-2.5 bg-indigo-600 text-white rounded-lg text-sm font-medium hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              {saving ? '保存中...' : `保存 ${keyTarget === 'vision' ? '识图' : '文本'} Key`}
            </button>
          </div>
        )}

        <div className="mt-4 pt-3 border-t border-gray-100">
          <p className="text-xs text-gray-400">
            Key 仅保存在本地 .env 文件，不上传任何服务器。
          </p>
        </div>
      </div>
    </div>
  );
}
