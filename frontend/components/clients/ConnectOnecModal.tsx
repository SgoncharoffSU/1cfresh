'use client';

import { useState } from 'react';
import { X, Database, Loader2, AlertCircle } from 'lucide-react';
import { API, apiFetch } from '@/lib/api';
import { normalizeOnecOdataUrl } from '@/lib/utils';

interface Props {
  /** null → just create a plain client (no 1С at creation time — connect later from
   * the client's own "Интеграции" tab). */
  clientId:     string | null;
  initialName?: string;
  onClose:      () => void;
  onConnected:  (result: { client_id: string; connected: boolean; name: string; inn?: string }) => void;
  /** Called when creating a new client (always — 1С is never wired up at creation time). */
  onCreatePlain?: (name: string, inn?: string) => void;
}

export function ConnectOnecModal({ clientId, initialName, onClose, onConnected, onCreatePlain }: Props) {
  const [name,     setName]     = useState(initialName ?? '');
  const [inn,      setInn]      = useState('');
  const [odataUrl,      setOdataUrl]      = useState('');
  const [odataLogin,    setOdataLogin]    = useState('');
  const [odataPassword, setOdataPassword] = useState('');
  const [loading,  setLoading]  = useState(false);
  const [error,    setError]    = useState('');

  const isNewClient = !clientId;
  // 1С is only ever wired up here for an EXISTING client (opened from the "Интеграции"
  // tab) — new clients are always created plain, then connected afterward.
  const connectingOnec = !isNewClient;

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError('');

    if (isNewClient) {
      if (!name.trim()) { setError('Укажите название клиента'); return; }
      onCreatePlain?.(name.trim(), inn.trim() || undefined);
      onClose();
      return;
    }

    // Normalize here too, not just onBlur — submitting right after paste, without
    // ever leaving the field, would otherwise send the raw browser URL as-is.
    const normalizedUrl = normalizeOnecOdataUrl(odataUrl);
    setOdataUrl(normalizedUrl);

    setLoading(true);
    try {
      const res = await apiFetch(API.clients.onecConnect(), {
        method: 'POST',
        body: JSON.stringify({
          client_id:      clientId,
          name:           isNewClient ? name.trim() : undefined,
          inn:            isNewClient ? (inn.trim() || undefined) : undefined,
          odata_url:      normalizedUrl.trim(),
          odata_login:    odataLogin.trim(),
          odata_password: odataPassword,
        }),
      });
      const data = await res.json();
      if (!res.ok) { setError(data.detail ?? 'Ошибка подключения'); return; }
      if (!data.connected) {
        setError(`Клиент сохранён, но подключиться к 1С не удалось. ${data.error ?? 'Проверьте адрес и учётные данные.'}`);
      }
      onConnected({ client_id: data.client_id, connected: data.connected, name: name.trim(), inn: inn.trim() || undefined });
      if (data.connected) onClose();
    } catch {
      setError('Ошибка соединения с сервером');
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <div className="fixed inset-0 bg-black/30 z-[60]" onClick={onClose} />
      <div className="fixed left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 z-[70]
                      w-full max-w-md bg-white rounded-2xl shadow-2xl flex flex-col max-h-[90vh]">

        {/* Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-slate-100 flex-shrink-0">
          <div>
            <h3 className="text-sm font-bold text-slate-900">
              {isNewClient ? 'Новый клиент' : 'Подключение 1С:Фреш'}
            </h3>
            <p className="text-[11px] text-muted-foreground mt-0.5">
              {isNewClient
                ? '1С можно подключить позже во вкладке «Интеграции»'
                : 'У каждого клиента — своя база 1С:Фреш'}
            </p>
          </div>
          <button onClick={onClose} className="p-1.5 rounded-lg hover:bg-slate-100 transition-colors">
            <X className="h-4 w-4 text-slate-500" />
          </button>
        </div>

        {/* Body */}
        <form onSubmit={handleSubmit} className="p-5 space-y-4 overflow-y-auto flex-1">
          {isNewClient && (
            <>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">
                  Название клиента <span className="text-red-500">*</span>
                </label>
                <input
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  required
                  autoFocus
                  className="w-full px-3 py-2.5 rounded-lg border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                  placeholder="ООО «Ромашка»"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">ИНН</label>
                <input
                  type="text"
                  value={inn}
                  onChange={(e) => setInn(e.target.value)}
                  className="w-full px-3 py-2.5 rounded-lg border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                  placeholder="7700000000"
                />
              </div>
            </>
          )}

          {connectingOnec && (
            <>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">
                  URL OData-сервиса <span className="text-red-500">*</span>
                </label>
                <input
                  type="url"
                  value={odataUrl}
                  onChange={(e) => setOdataUrl(e.target.value)}
                  onBlur={(e) => setOdataUrl(normalizeOnecOdataUrl(e.target.value))}
                  required={connectingOnec}
                  autoComplete="off"
                  className="w-full px-3 py-2.5 rounded-lg border border-slate-200 text-sm font-mono focus:outline-none focus:ring-2 focus:ring-blue-500"
                  placeholder="https://msk1.1cfresh.com/a/ea/XXXXXXX/odata/standard.odata"
                />
                <p className="text-[11px] text-slate-400 mt-1">
                  Можно вставить прямо адрес из браузера, пока открыта база 1С — приложение само приведёт его к нужному виду ·{' '}
                  <a href="/info/1c-connect" target="_blank" rel="noopener noreferrer" className="text-blue-500 hover:text-blue-700 underline">
                    подробная инструкция
                  </a>
                </p>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Пользователь</label>
                  <input
                    type="text"
                    value={odataLogin}
                    onChange={(e) => setOdataLogin(e.target.value)}
                    required={connectingOnec}
                    autoComplete="off"
                    name={`onec-login-${clientId ?? 'new'}`}
                    className="w-full px-3 py-2.5 rounded-lg border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                    placeholder="odata.user"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Пароль</label>
                  <input
                    type="password"
                    value={odataPassword}
                    onChange={(e) => setOdataPassword(e.target.value)}
                    required={connectingOnec}
                    autoComplete="new-password"
                    name={`onec-password-${clientId ?? 'new'}`}
                    className="w-full px-3 py-2.5 rounded-lg border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                    placeholder="••••••••"
                  />
                </div>
              </div>
            </>
          )}

          {error && (
            <div className="flex items-start gap-2 text-xs text-amber-700 bg-amber-50 border border-amber-100 rounded-lg px-3 py-2">
              <AlertCircle className="h-3.5 w-3.5 flex-shrink-0 mt-0.5" />
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full flex items-center justify-center gap-2 py-2.5 bg-slate-900 text-white text-sm font-medium rounded-lg hover:bg-slate-800 disabled:opacity-50"
          >
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Database className="h-4 w-4" />}
            {loading ? 'Проверяем…' : connectingOnec ? 'Подключить и проверить' : 'Добавить клиента'}
          </button>
        </form>
      </div>
    </>
  );
}
