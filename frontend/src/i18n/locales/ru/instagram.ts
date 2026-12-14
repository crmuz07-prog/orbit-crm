import type { Locale } from '../../types'
import type { instagram as en } from '../en/instagram'

export const instagram: Locale<typeof en> = {
  instagram: {
    nav: 'Instagram', title: 'Лиды из Instagram', description: 'Переписки в Direct и лид-формы рекламы из вашего Instagram.',
    leads: 'Лиды', messages: 'Переписки в Direct', leadForms: 'Лид-формы', won: 'Выиграно', conversion: 'Конверсия',
    avgResponse: 'Среднее время первого ответа', unanswered: 'Ждут ответа', perDay: 'Лиды по дням', perDayDesc: 'Новые переписки и лид-формы',
    topAds: 'Лучшие объявления', topAdsDesc: 'Объявления, которые принесли больше всего лидов', ad: 'Объявление', noAds: 'За период лидов из рекламы нет',
    latest: 'Последние лиды', latestDesc: 'Новые сделки из Instagram', empty: 'Лидов из Instagram пока нет',
    emptyDesc: 'Подключите Instagram в настройках или отправьте тестовое сообщение, чтобы увидеть, как приходят лиды.', openSettings: 'Настройки Instagram',
    simulateMessage: 'Тестовое сообщение', simulateLead: 'Тестовая лид-форма', simulated: 'Тестовый лид получен',
    kind: { message: 'Direct', lead_form: 'Лид-форма' },
  },
  igSettings: {
    title: 'Instagram', description: 'Сообщения Direct и лид-формы рекламы автоматически попадают в CRM через Meta Graph API.',
    callbackUrl: 'Callback URL', verifyToken: 'Verify token', appSecret: 'App secret', accessToken: 'Токен доступа страницы',
    accountId: 'ID аккаунта Instagram', stage: 'Этап для новых лидов', owner: 'Ответственный за новые лиды', saved: 'Настройки Instagram сохранены',
    secretSet: 'Сохранено — введите новое значение, чтобы заменить', connected: 'Подключено', notConnected: 'Не подключено', lastEvent: 'Последнее событие {{time}}',
    steps: 'Как подключить', step1: 'Переведите Instagram в бизнес-аккаунт и привяжите его к странице Facebook.',
    step2: 'Создайте приложение на developers.facebook.com и добавьте продукты Webhooks и Instagram / Messenger.',
    step3: 'Вставьте callback URL и verify token в настройки вебхука; подпишитесь на messages и leadgen.',
    step4: 'Скопируйте сюда app secret и токен доступа страницы. Для своего аккаунта режим Development работает без App Review.',
    rotate: 'Обновить токены', rotated: 'Выданы новый callback URL и verify token',
    rotateConfirm: 'Выдать новый callback URL?', rotateDesc: 'Старый адрес перестанет работать; обновите его в приложении Meta.',
    botTitle: 'Telegram-бот (Convers)', botHint: 'Бот читает сообщения Convers в вашей Telegram-группе и отправляет лиды сюда. Укажите это в его .env как CRM_API_URL и CRM_API_TOKEN; при обновлении токенов выше этот тоже сменится.',
    botUrl: 'Адрес для бота (CRM_API_URL)', botToken: 'Токен бота (CRM_API_TOKEN)',
  },
  igConnect: {
    button: 'Подключить через Facebook', buttonHint: 'Войдите в аккаунт Facebook, который управляет вашей страницей, и выберите её.', redirecting: 'Открываем Facebook…',
    needTitle: 'Что нужно заранее', need1: 'Instagram — профессиональный (бизнес) аккаунт, привязанный к Facebook-странице компании.',
    need2: 'Вы входите в аккаунт Facebook, который является администратором этой страницы.',
    need3: 'В приложении Instagram: Настройки → Сообщения и ответы на истории → Подключенные инструменты → «Разрешить доступ к сообщениям» включено.',
    pickTitle: 'Какой аккаунт подключить?', pickDesc: 'Ваш аккаунт Facebook управляет несколькими страницами с Instagram. Выберите ту, чьи лиды должны приходить сюда.',
    viaPage: 'Через Facebook-страницу «{{page}}». Сообщения Direct и лид-формы приходят автоматически.',
    disconnect: 'Отключить', disconnected: 'Instagram отключён', disconnectConfirm: 'Отключить Instagram?',
    disconnectDesc: 'Новые сообщения и лид-формы перестанут приходить. Лиды в CRM останутся. Подключить снова можно в любой момент.',
    advanced: 'Дополнительно: подключить через своё приложение Meta',
    result: {
      done: 'Instagram подключён — новые сообщения и лид-формы будут приходить сюда', pick: 'Выберите аккаунт для подключения',
      no_pages: 'В этом аккаунте Facebook нет страницы с привязанным бизнес-аккаунтом Instagram',
      cancelled: 'Подключение отменено', failed: 'Facebook не завершил подключение. Попробуйте ещё раз',
      instagram_in_use: 'Этот аккаунт Instagram уже подключён к другой компании', invalid_token: 'Ссылка подключения устарела. Попробуйте ещё раз',
    },
  },
  igReply: {
    placeholder: 'Ответить в Instagram Direct…', send: 'Отправить', sent: 'Отправлено в Instagram',
    window: 'Ответить можно в течение 24 часов после последнего сообщения клиента.', you: 'Вы',
  },
}
