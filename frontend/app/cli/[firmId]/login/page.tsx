'use client';
import { useState, useEffect } from 'react';
import { useRouter, useParams } from 'next/navigation';
import { LogIn, Eye, EyeOff } from 'lucide-react';
import { Button }  from '@/components/ui/button';
import { Input }   from '@/components/ui/input';
import { Label }   from '@/components/ui/label';
import { usePortalAuthStore } from '@/store/usePortalAuthStore';
import { API } from '@/lib/api';
import { LogoIcon } from '@/components/icons/LogoIcon';
import { ThemeToggle } from '@/components/ThemeToggle';

export default function PortalLoginPage() {
  const router = useRouter();
  const { firmId: firmIdParam } = useParams<{ firmId: string }>();
  const { login, clientId, firmId, abonentNumber, _hasHydrated } = usePortalAuthStore();
  const [loginVal,     setLoginVal]     = useState('');
  const [password,     setPassword]     = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error,        setError]        = useState('');
  const [loading,      setLoading]      = useState(false);
  const [sessionExpired, setSessionExpired] = useState(false);

  useEffect(() => {
    if (_hasHydrated && clientId && String(firmId) === firmIdParam) {
      router.replace(`/cli/${firmIdParam}/${abonentNumber}/dashboard`);
    }
  }, [_hasHydrated, clientId, firmId, abonentNumber, firmIdParam, router]);

  useEffect(() => {
    setSessionExpired(new URLSearchParams(window.location.search).get('session_expired') === '1');
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const res = await fetch(API.portal.login(Number(firmIdParam)), {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify({ login: loginVal.trim(), password }),
      });
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        setError(data.detail ?? 'Неверный логин или пароль');
        return;
      }
      const data = await res.json();
      login({
        token:         data.access_token,
        clientId:      data.client_id,
        clientName:    data.client_name,
        firmId:        data.firm_id,
        abonentNumber: data.abonent_number,
      });
      router.push(`/cli/${data.firm_id}/${data.abonent_number}/dashboard`);
    } catch {
      setError('Ошибка соединения с сервером');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex-1 flex items-center justify-center p-4 relative">
      <ThemeToggle className="absolute top-4 right-4" />
      <div className="w-full max-w-sm">
        <div className="flex flex-col items-center mb-8">
          <LogoIcon className="h-12 w-auto mb-3" />
          <h1 className="text-xl font-bold text-slate-900 dark:text-white">Клиентский портал</h1>
          <p className="text-sm text-muted-foreground mt-1">Войдите для доступа к документам и чату</p>
        </div>
        <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-700 shadow-sm p-6">
          {sessionExpired && (
            <p className="text-xs text-amber-700 dark:text-amber-400 bg-amber-50 dark:bg-amber-950/40 border border-amber-100 dark:border-amber-900 rounded-lg px-3 py-2 mb-4">
              Сессия истекла, войдите заново
            </p>
          )}
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-1.5">
              <Label className="text-xs">Логин</Label>
              <Input value={loginVal} onChange={(e) => setLoginVal(e.target.value)}
                placeholder="Ваш логин" className="h-10" autoFocus autoComplete="username" />
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs">Пароль</Label>
              <div className="relative">
                <Input type={showPassword ? 'text' : 'password'} value={password} onChange={(e) => setPassword(e.target.value)}
                  placeholder="Пароль" className="h-10 pr-9" autoComplete="current-password" />
                <button
                  type="button"
                  onClick={() => setShowPassword((v) => !v)}
                  tabIndex={-1}
                  className="absolute right-2 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                >
                  {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </div>
            {error && <p className="text-xs text-red-600 text-center">{error}</p>}
            <Button type="submit" className="w-full h-10" disabled={!loginVal || !password || loading}>
              <LogIn className="mr-2 h-4 w-4" />
              {loading ? 'Вход…' : 'Войти'}
            </Button>
          </form>
        </div>
        <p className="text-center text-xs text-muted-foreground mt-4">
          Данные для входа предоставляет ваш бухгалтер
        </p>
      </div>
    </div>
  );
}
