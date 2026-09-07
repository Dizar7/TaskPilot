import { getUserRoleLabel } from "../shared/constants/status";
import type { AuthUser } from "../shared/types/domain";

// 상단 로고, 로그인 사용자 정보와 로그아웃 메뉴
type DashboardPageProps = {
  user: AuthUser | null;
  onLogout: () => void;
};

export function DashboardPage({ user, onLogout }: DashboardPageProps) {
  return (
    <header className="border-b border-zinc-200 bg-white">
      <div className="relative mx-auto flex min-h-[72px] max-w-7xl items-center px-4 py-3 sm:px-6">
        <button
          aria-label="TaskPilot 새로고침"
          className="absolute left-1/2 flex -translate-x-1/2 items-center justify-center gap-3 rounded-sm focus:outline-none focus:ring-2 focus:ring-emerald-700/30"
          onClick={() => window.location.reload()}
          type="button"
        >
          <img alt="" className="h-9 w-9 shrink-0" src="/taskpilot-logo.svg" />
          <h1 className="whitespace-nowrap text-base font-semibold text-zinc-950">TaskPilot</h1>
        </button>
        {user && (
          <div className="ml-auto flex items-center gap-3 text-sm">
            <span className="hidden text-zinc-700 sm:inline">
              {user.name} · {getUserRoleLabel(user.role)}
            </span>
            <button className="text-xs font-medium text-zinc-600 underline hover:text-zinc-950" onClick={onLogout}>
              로그아웃
            </button>
          </div>
        )}
      </div>
    </header>
  );
}
