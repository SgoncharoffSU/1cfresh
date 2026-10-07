'use client';

import { useEffect, useState } from 'react';
import { X, Send, Loader2, AlertCircle, CheckCircle2, Eye, EyeOff } from 'lucide-react';
import { API, apiFetch } from '@/lib/api';

interface Props {
  onClose: () => void;
}

export function TelegramBotModal({ onClose }: Props) {
  const [token,        setToken]        = useState('');
  const [showToken,    setShowToken]    = useState(false);
  const [loading,      setLoading]      = useState(true);
  const [saving,       setSaving]       = useState(false);
  const [error,        setError]        = useState('');
  const [botUsername,  setBotUsername]  = useState<string | null>(null);

  useEffect(() => {
    apiFetch(API.telegram.status())
      .then((r) => r.ok ? r.json() : null)
      .then((d) => { if (d?.configured && d.bot_username) setBotUsername(d.bot_username); })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  async function handleSave() {
    if (!token.trim()) return;
    setSaving(true);
    setError('');
    try {
      const res = await apiFetch(API.telegram.settings(), {
        method: 'PUT',
        body:   JSON.stringify({ bot_token: token.trim() }),
      });
      if (!res.ok) { setError('Не удалось сохранить токен'); return; }
      onClose();
    } catch {
      setError('Ошибка соединения с сервером');
    } finally {
      setSaving(false);
    }
  }

  return (
    <>
      <div className="fixed inset-0 bg-black/30 z-[60]" onClick={onClose} />
      <div className="fixed left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 z-[70]
                      w-full max-w-md bg-white dark:bg-slate-900 rounded-2xl shadow-2xl flex flex-col max-h-[90vh]">

        <div className="flex items-center justify-between px-5 py-4 border-b border-slate-100 dark:border-slate-800 flex-shrink-0">
          <div>
            <h3 className="text-sm font-bold text-slate-900 dark:text-white">Telegram-бот</h3>
            <p className="text-[11px] text-muted-foreground mt-0.5">
              Свой бот для этой фирмы — его переписка не пересекается с другими фирмами
            </p>
          </div>
          <button onClick={onClose} className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors">
            <X className="h-4 w-4 text-slate-500" />
          </button>
        </div>

        <div className="p-5 space-y-4 overflow-y-auto flex-1">
          {loading ? (
            <div className="flex items-center justify-center py-6 text-slate-400">
              <Loader2 className="h-5 w-5 animate-spin" />
            </div>
          ) : botUsername ? (
            <div className="flex items-center gap-2 text-[13px] bg-emerald-50 dark:bg-emerald-950 text-emerald-800 dark:text-emerald-400 border border-emerald-100 dark:border-emerald-900 rounded-lg px-3 py-2">
              <CheckCircle2 className="h-3.5 w-3.5 flex-shrink-0" />
              Подключён бот @{botUsername}. Введите новый токен ниже, чтобы заменить его.
            </div>
          ) : (
            <div className="text-[13px] bg-slate-50 dark:bg-slate-800 text-slate-600 dark:text-slate-300 border border-slate-100 dark:border-slate-700 rounded-lg px-3 py-2">
              Бот ещё не настроен. Создайте его у <b>@BotFather</b> в Telegram (команда <code>/newbot</code>) и вставьте
              выданный токен сюда.
            </div>
          )}

          <div>
            <label className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">Токен бота</label>
            <div className="relative">
              <input
                type={showToken ? 'text' : 'password'}
                value={token}
                onChange={(e) => setToken(e.target.value)}
                autoFocus
                className="w-full px-3 py-2.5 pr-9 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-950 text-slate-900 dark:text-white text-sm font-mono focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                placeholder="123456789:AAxxXXxxXXxxXXxxXXxxXXxxXXxxXXxxXXx"
              />
              <button
                type="button"
                onClick={() => setShowToken((v) => !v)}
                tabIndex={-1}
                className="absolute right-2 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 dark:hover:text-slate-300"
              >
                {showToken ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </div>
          </div>

          {error && (
            <div className="flex items-start gap-2 text-xs text-amber-700 bg-amber-50 border border-amber-100 rounded-lg px-3 py-2">
              <AlertCircle className="h-3.5 w-3.5 flex-shrink-0 mt-0.5" />
              {error}
            </div>
          )}

          <button
            type="button"
            onClick={handleSave}
            disabled={saving || !token.trim()}
            className="w-full flex items-center justify-center gap-2 py-2.5 bg-slate-900 dark:bg-white text-white dark:text-slate-900 text-sm font-medium rounded-lg hover:bg-slate-800 dark:hover:bg-slate-100 disabled:opacity-50"
          >
            {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
            {saving ? 'Сохраняем…' : 'Сохранить'}
          </button>
        </div>
      </div>
    </>
  );
}
