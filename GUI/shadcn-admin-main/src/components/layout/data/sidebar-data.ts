import {
  LayoutDashboard,
  Receipt,
  Sparkles,
  CalendarDays,
  Radio,
  ListTodo,
  Building2,
  Settings,
  HelpCircle,
  Wallet,
  Banknote,
  Landmark,
  Bug,
  FileX,
  Lock,
  ServerOff,
  Construction,
  UserX,
} from 'lucide-react'
import { type SidebarData } from '../types'

export const sidebarData: SidebarData = {
  user: {
    name: 'Demo User',
    email: 'demo@plati.ai',
    avatar: '/avatars/shadcn.jpg',
  },
  teams: [
    {
      name: 'Plăți AI',
      logo: Wallet,
      plan: 'Firma Test SRL',
    },
  ],
  navGroups: [
    {
      title: 'General',
      items: [
        {
          title: 'Dashboard',
          url: '/',
          icon: LayoutDashboard,
        },
        {
          title: 'Facturi',
          url: '/invoices',
          icon: Receipt,
        },
        {
          title: 'AI Copilot',
          url: '/ai-copilot',
          icon: Sparkles,
        },
        {
          title: 'Cashflow Calendar',
          url: '/cashflow-calendar',
          icon: CalendarDays,
        },
        {
          title: 'Task-uri',
          url: '/task-uri',
          icon: ListTodo,
        },
        {
          title: 'Management Firme',
          url: '/companies',
          icon: Building2,
        },
        {
          title: 'Registru de Casă',
          url: '/cash-ledger',
          icon: Banknote,
        },
        {
          title: 'Open Banking',
          url: '/open-banking',
          icon: Landmark,
        },
        {
          title: 'Debug',
          url: '/debug',
          icon: Radio,
        },
      ],
    },
    {
      title: 'Altele',
      items: [
        {
          title: 'Setări',
          icon: Settings,
          items: [
            {
              title: 'Profil',
              url: '/settings',
            },
            {
              title: 'Integrări',
              url: '/settings/integrations',
            },
            {
              title: 'Facturare',
              url: '/settings/billing',
            },
            {
              title: 'Aspect',
              url: '/settings/appearance',
            },
            {
              title: 'Notificări',
              url: '/settings/notifications',
            },
          ],
        },
        {
          title: 'Centru de Ajutor',
          url: '/help-center',
          icon: HelpCircle,
        },
        {
          title: 'Erori',
          icon: Bug,
          items: [
            {
              title: 'Neautorizat',
              url: '/errors/unauthorized',
              icon: Lock,
            },
            {
              title: 'Interzis',
              url: '/errors/forbidden',
              icon: UserX,
            },
            {
              title: 'Negăsit',
              url: '/errors/not-found',
              icon: FileX,
            },
            {
              title: 'Eroare Server',
              url: '/errors/internal-server-error',
              icon: ServerOff,
            },
            {
              title: 'Mentenanță',
              url: '/errors/maintenance-error',
              icon: Construction,
            },
          ],
        },
      ],
    },
  ],
}
