import type { Metadata } from 'next';
import { ArrowRight, Eye, ChevronDown } from 'lucide-react';

export const metadata: Metadata = {
  title: 'Подключение 1С:Fresh — BuhgSaaS',
  description: 'Как выдать доступ к базе 1С:Fresh и подключить её в BuhgSaaS',
};

function StepList({ accent, steps }: { accent: 'onec' | 'app'; steps: { title: React.ReactNode; body?: React.ReactNode }[] }) {
  const idxClass = accent === 'onec' ? 'bg-orange-600' : 'bg-blue-600';
  return (
    <ol className="divide-y divide-slate-100 dark:divide-slate-800">
      {steps.map((s, i) => (
        <li key={i} className="flex gap-3.5 py-3.5 first:pt-0 last:pb-0">
          <span className={`h-6 w-6 rounded-full ${idxClass} text-white text-[12px] font-bold flex items-center justify-center flex-shrink-0 mt-0.5`}>
            {i + 1}
          </span>
          <div className="text-[14px] leading-relaxed text-slate-700 dark:text-slate-300 space-y-2 min-w-0 flex-1">
            <p>{s.title}</p>
            {s.body}
          </div>
        </li>
      ))}
    </ol>
  );
}

function Field({ k, v }: { k: string; v: string }) {
  return (
    <span className="inline-flex items-center gap-1.5 bg-slate-900 dark:bg-black text-[12px] rounded-md px-2.5 py-1 mr-1.5 mt-1">
      <span className="text-slate-400">{k}</span>
      <span className="text-emerald-300 font-mono">{v}</span>
    </span>
  );
}

/** Schematic (not a real screenshot) recreation of a UI moment, framed like a browser panel. */
function Mockup({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="rounded-xl border border-slate-200 dark:border-slate-700 overflow-hidden my-1">
      <div className="flex items-center gap-1.5 px-3 py-1.5 bg-slate-100 dark:bg-slate-800 border-b border-slate-200 dark:border-slate-700">
        <span className="h-2 w-2 rounded-full bg-red-300 dark:bg-red-800" />
        <span className="h-2 w-2 rounded-full bg-amber-300 dark:bg-amber-800" />
        <span className="h-2 w-2 rounded-full bg-emerald-300 dark:bg-emerald-800" />
        <span className="ml-2 text-[10.5px] text-slate-400 font-mono truncate">{label}</span>
      </div>
      <div className="bg-white dark:bg-slate-900 px-3.5 py-3">{children}</div>
    </div>
  );
}

/** A highlighted "you click here" chip used inside mockups. */
function Hit({ children, tone = 'orange' }: { children: React.ReactNode; tone?: 'orange' | 'blue' | 'emerald' }) {
  const cls = {
    orange:  'bg-orange-50 dark:bg-orange-950 text-orange-700 dark:text-orange-400 ring-orange-200 dark:ring-orange-900',
    blue:    'bg-blue-50 dark:bg-blue-950 text-blue-700 dark:text-blue-400 ring-blue-200 dark:ring-blue-900',
    emerald: 'bg-emerald-50 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-400 ring-emerald-200 dark:ring-emerald-900',
  }[tone];
  return (
    <span className={`inline-flex items-center font-semibold text-[12.5px] rounded-md px-2 py-1 ring-1 ${cls}`}>
      {children}
    </span>
  );
}

function MockArrow() {
  return <ArrowRight className="h-3.5 w-3.5 text-slate-300 dark:text-slate-600 flex-shrink-0" />;
}

export default function OnecConnectInfoPage() {
  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 px-4 py-10 sm:py-14">
      <div className="max-w-2xl mx-auto">

        <p className="text-[12px] font-semibold tracking-wide uppercase text-slate-400 mb-2">Инструкция · интеграция</p>
        <h1 className="text-2xl sm:text-3xl font-bold text-slate-900 dark:text-white mb-3">
          Подключение 1С:Fresh к BuhgSaaS
        </h1>
        <p className="text-[15px] text-slate-500 dark:text-slate-400 max-w-lg mb-6 leading-relaxed">
          Два шага: сначала в 1С выпускается отдельный технический пользователь для обмена данными,
          затем его логин, пароль и адрес базы вводятся в карточке клиента в приложении.
        </p>
        <div className="flex flex-wrap gap-4 mb-10 text-[13px] text-slate-500 dark:text-slate-400">
          <span className="flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-sm bg-orange-600" />Часть 1 — в 1С:Fresh</span>
          <span className="flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-sm bg-blue-600" />Часть 2 — в приложении</span>
        </div>

        <section className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-100 dark:border-slate-800 shadow-sm p-5 sm:p-6 mb-6">
          <div className="flex items-baseline gap-2.5 pb-3 mb-1 border-b border-slate-100 dark:border-slate-800">
            <span className="text-[11px] font-bold uppercase tracking-wide bg-orange-50 dark:bg-orange-950 text-orange-700 dark:text-orange-400 rounded px-2 py-0.5">1С</span>
            <h2 className="text-[17px] font-bold text-slate-900 dark:text-white">Выдать доступ к базе</h2>
            <span className="ml-auto text-[12px] text-slate-400">Администрирование</span>
          </div>

          <StepList
            accent="onec"
            steps={[
              {
                title: <>В левом меню откройте <b>Администрирование</b> → <b>Синхронизация данных</b>.</>,
                body: (
                  <Mockup label="msk1.1cfresh.com — Бухгалтерия предприятия">
                    <div className="flex items-center gap-2 flex-wrap text-[12.5px]">
                      <Hit tone="orange">⚙ Администрирование</Hit>
                      <MockArrow />
                      <Hit tone="orange">Синхронизация данных</Hit>
                    </div>
                  </Mockup>
                ),
              },
              {
                title: <>Внизу страницы найдите ссылку <b>«Настройки стандартного интерфейса OData»</b> и перейдите по ней.</>,
                body: (
                  <Mockup label="Синхронизация данных">
                    <div className="space-y-2 text-[12.5px] text-slate-400 dark:text-slate-500">
                      <p className="truncate">Настройки синхронизации данных</p>
                      <p className="truncate">Предупреждения при синхронизации данных</p>
                      <div className="flex items-center gap-1.5 pt-1">
                        <ChevronDown className="h-3.5 w-3.5 text-slate-300 dark:text-slate-600" />
                        <Hit tone="orange">Настройки стандартного интерфейса OData</Hit>
                      </div>
                    </div>
                  </Mockup>
                ),
              },
              {
                title: <>На вкладке <b>«Авторизация»</b> поставьте галку <b>«Создать для использования автоматического REST-сервиса отдельные имя пользователя и пароль»</b>.</>,
                body: (
                  <>
                    <Mockup label="Настройка автоматического REST-сервиса → Авторизация">
                      <div className="space-y-2.5">
                        <div className="flex items-center gap-2 text-[12.5px]">
                          <span className="h-3.5 w-3.5 rounded-sm bg-orange-600 flex items-center justify-center text-white text-[10px] leading-none flex-shrink-0">✓</span>
                          <span className="text-slate-700 dark:text-slate-300">Создать отдельные имя пользователя и пароль</span>
                        </div>
                        <div className="flex items-center gap-2 flex-wrap">
                          <Hit tone="orange">Имя пользователя: odata.user</Hit>
                          <Hit tone="orange">Пароль: ••••••••</Hit>
                        </div>
                      </div>
                    </Mockup>
                    <div className="text-[13px] bg-amber-50 dark:bg-amber-950 text-amber-800 dark:text-amber-400 border border-amber-100 dark:border-amber-900 rounded-lg px-3 py-2">
                      <b>Важно.</b> 1С сама предупреждает: не используйте для OData свой рабочий логин с правами на всю базу.
                      Заведите отдельного пользователя — он не сможет заходить в само приложение, только читать и писать данные через сервис.
                    </div>
                  </>
                ),
              },
              {
                title: <>Заполните имя пользователя и пароль. Их нужно будет один раз передать в приложение — сохраните на время настройки.</>,
                body: (
                  <div className="flex flex-wrap">
                    <Field k="Пользователь" v="odata.user" />
                    <Field k="Пароль" v="••••••••••••" />
                  </div>
                ),
              },
              { title: <>Нажмите <b>«Сохранить и закрыть»</b>.</> },
              {
                title: (
                  <>
                    Возьмите адрес OData-сервиса этой базы — понадобится в приложении. Проще всего собрать его
                    из адресной строки браузера: домен кластера (например <code className="text-[13px] bg-slate-100 dark:bg-slate-800 rounded px-1">msk1.1cfresh.com</code>)
                    и номер приложения, который виден в шапке базы рядом с номером абонента.
                  </>
                ),
                body: (
                  <div className="flex flex-wrap">
                    <Field k="Адрес" v="https://<кластер>.1cfresh.com/a/ea/<ID приложения>/odata/standard.odata" />
                  </div>
                ),
              },
            ]}
          />
        </section>

        <section className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-100 dark:border-slate-800 shadow-sm p-5 sm:p-6 mb-6">
          <div className="flex items-baseline gap-2.5 pb-3 mb-1 border-b border-slate-100 dark:border-slate-800">
            <span className="text-[11px] font-bold uppercase tracking-wide bg-blue-50 dark:bg-blue-950 text-blue-700 dark:text-blue-400 rounded px-2 py-0.5">Приложение</span>
            <h2 className="text-[17px] font-bold text-slate-900 dark:text-white">Подключить базу в BuhgSaaS</h2>
            <span className="ml-auto text-[12px] text-slate-400">Карточка клиента</span>
          </div>

          <StepList
            accent="app"
            steps={[
              {
                title: <>Откройте карточку нужного клиента и перейдите на вкладку <b>«Интеграции»</b>.</>,
                body: (
                  <Mockup label="buh.glavinstrument.com — карточка клиента">
                    <div className="flex items-center gap-3 text-[12.5px] text-slate-400 dark:text-slate-500 flex-wrap">
                      <span>Чат</span>
                      <span>Задачи</span>
                      <span>Документы</span>
                      <span>Расписания</span>
                      <Hit tone="blue">Интеграции</Hit>
                      <span>Портал</span>
                      <span>Оформление</span>
                    </div>
                  </Mockup>
                ),
              },
              {
                title: <>В строке <b>«1С:Предприятие»</b> нажмите <b>«Настроить»</b> (или «Подключить», если это первое подключение).</>,
                body: (
                  <Mockup label="Интеграции">
                    <div className="space-y-2 text-[12.5px]">
                      <div className="flex items-center justify-between text-slate-300 dark:text-slate-600">
                        <span>Telegram</span>
                        <span>Не подключён</span>
                      </div>
                      <div className="flex items-center justify-between text-slate-300 dark:text-slate-600">
                        <span>Внутренний чат</span>
                        <span>Не подключён</span>
                      </div>
                      <div className="flex items-center justify-between pt-1 border-t border-slate-100 dark:border-slate-800">
                        <span className="font-semibold text-slate-700 dark:text-slate-300">1С:Предприятие</span>
                        <div className="flex items-center gap-2">
                          <span className="flex items-center gap-1 text-emerald-600 dark:text-emerald-400">
                            <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />Подключён
                          </span>
                          <Hit tone="blue">Настроить</Hit>
                        </div>
                      </div>
                    </div>
                  </Mockup>
                ),
              },
              {
                title: <>В окне <b>«Подключение 1С:Фреш»</b> заполните три поля данными из части 1 и нажмите <b>«Подключить и проверить»</b>:</>,
                body: (
                  <Mockup label="Подключение 1С:Фреш">
                    <div className="space-y-2">
                      <div>
                        <p className="text-[10.5px] text-slate-400 mb-1">URL OData-сервиса <span className="text-slate-300">· из шага 6</span></p>
                        <div className="rounded-md border border-slate-200 dark:border-slate-700 px-2 py-1.5 text-[11.5px] font-mono text-slate-400 truncate">
                          https://msk1.1cfresh.com/a/ea/XXXXXXX/odata/st…
                        </div>
                      </div>
                      <div className="grid grid-cols-2 gap-2">
                        <div>
                          <p className="text-[10.5px] text-slate-400 mb-1">Пользователь <span className="text-slate-300">· из шага 4</span></p>
                          <div className="rounded-md border border-slate-200 dark:border-slate-700 px-2 py-1.5 text-[11.5px] font-mono text-slate-500">odata.user</div>
                        </div>
                        <div>
                          <p className="text-[10.5px] text-slate-400 mb-1">Пароль <span className="text-slate-300">· из шага 4</span></p>
                          <div className="relative rounded-md border border-slate-200 dark:border-slate-700 px-2 py-1.5 text-[11.5px] font-mono text-slate-500 flex items-center justify-between">
                            •••••••• <Eye className="h-3 w-3 text-slate-300 flex-shrink-0" />
                          </div>
                        </div>
                      </div>
                      <Hit tone="blue">🗄 Подключить и проверить</Hit>
                    </div>
                  </Mockup>
                ),
              },
              {
                title: <>Приложение сразу отправит тестовый запрос в 1С этими же учётными данными и покажет результат.</>,
              },
            ]}
          />
        </section>

        <section className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-100 dark:border-slate-800 shadow-sm p-5 sm:p-6">
          <h2 className="text-[15px] font-bold text-slate-900 dark:text-white mb-3">Как понять, что всё получилось</h2>
          <div className="space-y-2 text-[14px] text-slate-600 dark:text-slate-300">
            <div className="flex items-center gap-2.5"><span className="h-2 w-2 rounded-full bg-emerald-500 flex-shrink-0" />Статус строки «1С:Предприятие» меняется на <b>«Подключён»</b></div>
            <div className="flex items-center gap-2.5"><span className="h-2 w-2 rounded-full bg-emerald-500 flex-shrink-0" />Внизу списка появляется отметка синхронизации, например «1С · обновлено 18:12 · 3 клиентов · авто через 2 мин»</div>
          </div>
          <div className="mt-4 text-[13px] bg-emerald-50 dark:bg-emerald-950 text-emerald-800 dark:text-emerald-400 border border-emerald-100 dark:border-emerald-900 rounded-lg px-3 py-2">
            Дальше синхронизация идёт сама по расписанию — вручную нажимать «Синхронизировать» нужно, только если хотите
            подтянуть свежие документы прямо сейчас, не дожидаясь автообновления.
          </div>
        </section>

        <p className="text-[12.5px] text-slate-400 leading-relaxed mt-8 pt-5 border-t border-slate-200 dark:border-slate-800">
          Логин и пароль, выданные в шаге 4, дают доступ только к чтению и записи документов через OData — зайти под ними
          в само приложение 1С нельзя. Если понадобится отключить интеграцию, проще всего снять галку «Создать отдельные
          имя пользователя и пароль» в тех же настройках 1С — доступ у старых учётных данных пропадёт.
        </p>
      </div>
    </div>
  );
}
