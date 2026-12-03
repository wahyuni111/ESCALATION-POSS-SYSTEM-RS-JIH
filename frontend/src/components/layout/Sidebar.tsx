import React from 'react';
import {
  LayoutDashboard,
  Search,
  FileCheck2,
  FlaskConical,
  Settings,
  LogOut,
  ChevronLeft,
  ChevronRight,
  BedDouble,
  ShieldAlert,
  Cpu
} from 'lucide-react';
import { HospitalLogo } from '../common/HospitalLogo';
import { useAuth } from '../../context/AuthContext';
import { useClinical } from '../../context/ClinicalContext';

export type PageId =
  | 'dashboard'
  | 'lab-input'
  | 'search'
  | 'risk-detail'
  | 'guideline'
  | 'model-manager'
  | 'settings';

interface SidebarProps {
  currentPage: PageId;
  onNavigate: (page: PageId) => void;
  collapsed: boolean;
  onToggleCollapse: () => void;
}

interface NavItem {
  id: PageId;
  label: string;
  sublabel: string;
  icon: React.ComponentType<{ className?: string }>;
  badge?: string;
  highlight?: boolean;
  isPrototype?: boolean;
}

export const Sidebar: React.FC<SidebarProps> = ({
  currentPage,
  onNavigate,
  collapsed,
  onToggleCollapse
}) => {
  const { currentUser, logout } = useAuth();
  const { rooms } = useClinical();

  const isLaboran = currentUser?.roleType === 'laboran';
  const roomBadge = rooms.length > 0 ? `${rooms.length} Ruang` : '0 Ruang';

  const laboranNavItems: NavItem[] = [
    {
      id: 'lab-input',
      label: 'Input Hasil Lab (LIS)',
      sublabel: 'Entri & Diseminasi Kritis',
      icon: FlaskConical,
      badge: 'Utama',
      highlight: true
    },
    {
      id: 'dashboard',
      label: 'Dashboard Bangsal',
      sublabel: 'Pantau Ruang & Pasien',
      icon: LayoutDashboard,
      badge: roomBadge
    },
    {
      id: 'model-manager',
      label: 'Evaluasi Model ML',
      sublabel: 'Performa & Validasi CV',
      icon: Cpu
    }
  ];

  const nurseNavItems: NavItem[] = [
    {
      id: 'dashboard',
      label: 'Dashboard Klinis',
      sublabel: 'Peta Ruang & Prioritas',
      icon: LayoutDashboard,
      badge: roomBadge
    },
    {
      id: 'search',
      label: 'Pencarian Skenario',
      sublabel: 'Ambang Lab & Protokol',
      icon: Search
    },
    {
      id: 'guideline',
      label: 'Panduan Tindak Lanjut',
      sublabel: 'Tindakan Mandiri & SBAR',
      icon: FileCheck2,
      highlight: true
    },
    {
      id: 'model-manager',
      label: 'Evaluasi Model ML',
      sublabel: 'Performa & Validasi CV',
      icon: Cpu
    },
    {
      id: 'settings',
      label: 'Pengaturan & Audit',
      sublabel: 'Tampilan & Jejak Baca',
      icon: Settings
    }
  ];

  const navItems = isLaboran ? laboranNavItems : nurseNavItems;

  return (
    <aside
      className={`bg-jih-navy text-slate-100 flex flex-col shrink-0 transition-all duration-300 relative border-r border-jih-navy-muted/40 z-30 ${
        collapsed ? 'w-20' : 'w-64'
      }`}
    >
      {/* Brand Header */}
      <div className="h-16 px-4 flex items-center justify-between border-b border-jih-navy-light/60 bg-jih-navy-dark">
        <HospitalLogo variant="dark" collapsed={collapsed} />
        
        <button
          onClick={onToggleCollapse}
          className="text-slate-400 hover:text-white p-1.5 rounded-md hover:bg-jih-navy-light transition-colors ml-auto"
          title={collapsed ? 'Buka Sidebar' : 'Ciutkan Sidebar'}
          aria-label={collapsed ? 'Buka Sidebar' : 'Ciutkan Sidebar'}
        >
          {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
        </button>
      </div>

      {/* Profil Perawat Aktif (Ringkas di Sidebar) */}
      {currentUser && (
        <div
          className={`px-4 py-3 border-b border-jih-navy-light/40 bg-jih-navy/60 ${
            collapsed ? 'text-center' : ''
          }`}
        >
          {!collapsed ? (
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-full bg-jih-blue-accent/30 border border-jih-blue-accent text-blue-200 flex items-center justify-center font-bold text-xs shrink-0">
                {currentUser.name
                  .split(' ')
                  .map((n) => n[0])
                  .filter((_, i) => i < 2)
                  .join('')}
              </div>
              <div className="min-w-0 flex-1">
                <p className="text-xs font-semibold text-white truncate">{currentUser.name}</p>
                <div className="flex items-center gap-1.5 text-[10px] text-blue-200/70 truncate">
                  {currentUser.roleType === 'laboran' ? (
                    <FlaskConical className="w-3 h-3 text-amber-300" />
                  ) : (
                    <BedDouble className="w-3 h-3 text-blue-300" />
                  )}
                  <span className="truncate">{currentUser.ward.split('(')[0]}</span>
                </div>
              </div>
            </div>
          ) : (
            <div
              className="w-8 h-8 mx-auto rounded-full bg-jih-blue-accent/30 border border-jih-blue-accent text-blue-200 flex items-center justify-center font-bold text-xs"
              title={`${currentUser.name} - ${currentUser.ward}`}
            >
              {currentUser.name[0]}
            </div>
          )}
        </div>
      )}

      {/* Navigation Items */}
      <nav className="flex-1 py-4 px-2 space-y-1.5 overflow-y-auto">
        <div className="px-3 pb-2 text-[11px] font-bold uppercase tracking-wider text-blue-200">
          {!collapsed
            ? currentUser?.roleType === 'laboran'
              ? 'Menu Petugas Laborat (LIS)'
              : 'Menu Utama Keperawatan'
            : 'MENU'}
        </div>

        {navItems.map((item) => {
          const isActive = currentPage === item.id;
          const Icon = item.icon;

          return (
            <button
              key={item.id}
              onClick={() => onNavigate(item.id)}
              className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-left transition-all group ${
                isActive
                  ? 'bg-jih-blue text-white shadow-sm font-semibold'
                  : 'text-slate-100 hover:bg-jih-navy-light hover:text-white font-medium'
              }`}
              title={collapsed ? `${item.label} (${item.sublabel})` : undefined}
            >
              <Icon
                className={`w-5 h-5 shrink-0 transition-colors ${
                  isActive ? 'text-white' : 'text-blue-200 group-hover:text-white'
                }`}
              />

              {!collapsed && (
                <div className="flex-1 min-w-0 flex items-center justify-between gap-2">
                  <div className="min-w-0">
                    <div className="text-[13px] leading-tight truncate flex items-center gap-1.5">
                      <span>{item.label}</span>
                    </div>
                    <div
                      className={`text-[11px] leading-tight mt-0.5 truncate ${
                        isActive ? 'text-blue-100' : 'text-slate-300 group-hover:text-slate-100'
                      }`}
                    >
                      {item.sublabel}
                    </div>
                  </div>

                  {item.badge && (
                    <span className="text-[11px] font-semibold bg-jih-navy-dark text-blue-100 px-2 py-0.5 rounded border border-blue-700/60 shrink-0">
                      {item.badge}
                    </span>
                  )}
                </div>
              )}
            </button>
          );
        })}
      </nav>

      {/* Footer Nav & Logout Demo */}
      <div className="p-3 border-t border-jih-navy-light/60 bg-jih-navy-dark/70 space-y-2">
        {!collapsed && (
          <div className="bg-jih-navy-light/40 border border-jih-blue-subtle/30 rounded-lg p-2.5 text-[11px] text-slate-200 leading-relaxed">
            <div className="flex items-center gap-1.5 font-semibold text-white mb-0.5">
              <ShieldAlert className="w-3.5 h-3.5 text-amber-300 shrink-0" />
              <span>Standar RS JIH</span>
            </div>
            <span>Eskalasi mandiri mengacu protokol Komite Medik.</span>
          </div>
        )}

        <button
          onClick={logout}
          className="w-full flex items-center gap-3 px-3 py-2 rounded-lg text-rose-200 hover:bg-rose-950/60 hover:text-white transition-colors text-xs font-semibold"
          title="Keluar atau ganti akun peran"
        >
          <LogOut className="w-4 h-4 shrink-0 text-rose-300" />
          {!collapsed && <span>Ganti Akun Peran</span>}
        </button>
      </div>
    </aside>
  );
};
