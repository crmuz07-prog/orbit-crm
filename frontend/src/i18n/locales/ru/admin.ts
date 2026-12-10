import type { Locale } from '../../types'
import type { admin as en } from '../en/admin'

export const admin: Locale<typeof en> = {
  admin: {
    platform: 'Платформа', sectionDesc: { companies: 'Все компании платформы, их подписка и места.', users: 'Все логины во всех компаниях: доступ, пароли и участие.', payments: 'Платежи, внесённые по всем компаниям.', security: 'Последние попытки входа, сначала новые.' },
    companies: 'Компании', users: 'Пользователи', newCompany: 'Новая компания', newUser: 'Новый пользователь', search: 'Поиск по имени или email',
    companyName: 'Название компании', owner: 'Владелец', ownerName: 'Полное имя владельца',
    members_one: '{{count}} участник', members_few: '{{count}} участника', members_many: '{{count}} участников', members_other: '{{count}} участника',
    created: 'Создана', rename: 'Переименовать', renamed: 'Компания переименована', companyCreated: 'Компания создана',
    noCompany: 'Без компании (только платформа)', company: 'Компания', userCreated: 'Пользователь создан', active: 'Активен', inactive: 'Отключён',
    superadmin: 'Суперадмин', activate: 'Включить', deactivate: 'Отключить', makeSuperadmin: 'Сделать суперадмином', removeSuperadmin: 'Снять права суперадмина',
    updated: 'Пользователь обновлён', addToCompany: 'Добавить в компанию', removeFromCompany: 'Удалить из {{company}}', membershipAdded: 'Добавлен в компанию',
    membershipRemoved: 'Удалён из компании', emptyUsers: 'Пользователей пока нет', emptyCompanies: 'Компаний пока нет', actions: 'Действия', status: 'Статус',
    clear: {
      action: 'Очистить данные', title: 'Очистить данные компании {{name}}', done: 'Данные компании удалены',
      deletes: 'Будет удалено', keeps: 'Останется как есть', keepsList: 'сама компания, подписка и платежи, пользователи, пароли и участие, воронки и этапы, поля, причины проигрыша, роли, команды и интеграции',
      contacts: 'Контакты', companies: 'Компании-клиенты', deals: 'Сделки', activities: 'Задачи, звонки и заметки', leads: 'Лиды из Instagram', events: 'Записи истории',
      typeName: 'Введите название компании для подтверждения', nothing: 'В этой компании нет данных.',
    },
  },
  gate: {
    title: 'Задайте свой пароль', subtitle: 'Администратор выдал вам временный пароль. Чтобы продолжить, придумайте новый.',
    save: 'Сохранить и продолжить', done: 'Пароль сохранён — добро пожаловать!',
  },
  login: { askAdmin: 'Нет логина? Обратитесь к администратору.' },
}
