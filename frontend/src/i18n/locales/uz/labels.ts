import type { Locale } from '../../types'
import type { labels as en } from '../en/labels'

export const labels: Locale<typeof en> = {
  defaults: {
    stage: { leadIn: 'Yangi lid', qualified: 'Saralangan', discovery: 'Tanishuv / Demo', proposal: 'Taklif', negotiation: 'Muzokara', won: 'Yutildi', lost: 'Yoʻqotildi', new: 'Yangi', contacted: 'Bogʻlanildi', interested: 'Qiziqdi', opportunity: 'Potentsial', customer: 'Mijoz', repeat: 'Doimiy mijoz', notFit: 'Mos emas' },
    pipeline: { sales: 'Savdo voronkasi', clients: 'Mijozlar voronkasi' },
    role: { salesRep: 'Sotuvchi', teamLead: 'Jamoa rahbari', viewer: 'Kuzatuvchi' },
  },
  options: {
    source: { inbound: 'Kiruvchi murojaat', outbound: 'Faol sotuv', referral: 'Tavsiya', partner: 'Hamkor', event: 'Tadbir', website: 'Veb-sayt' },
    industry: {
      saas: 'SaaS', fintech: 'Fintex', logistics: 'Logistika', manufacturing: 'Ishlab chiqarish', healthcare: 'Tibbiyot', energy: 'Energetika',
      retail: 'Chakana savdo', telecom: 'Telekom', education: 'Taʼlim', aerospace: 'Aviakosmik', food: 'Oziq-ovqat va ichimliklar', mining: 'Konchilik',
      cybersecurity: 'Kiberxavfsizlik', other: 'Boshqa',
    },
  },
  examples: {
    companyName: 'Ipak Yoʻli MChJ', country: 'Oʻzbekiston', city: 'Toshkent', jobTitle: 'Xaridlar boʻlimi boshligʻi',
    dealName: 'Ipak Yoʻli — yillik litsenziya', personName: 'Aziz Karimov', email: 'siz@kompaniya.uz',
  },
  datePicker: { placeholder: 'Sanani tanlang', clear: 'Sanani tozalash', time: 'Vaqt', hour: 'Soat', minute: 'Daq' },
  misc: { autoCall: '{{direction}} qoʻngʻiroq · {{name}}', callBack: '{{phone}} ga qayta qoʻngʻiroq qilish', demo: 'Demo', close: 'Yopish' },
}
