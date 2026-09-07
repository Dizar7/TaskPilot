import { useQuery } from "@tanstack/react-query";
import { listAuditLogs } from "../features/audit-logs/api";
import type { Role } from "../shared/types/domain";

// 관리자 전용 시스템 작업 이력 조회 화면
type AuditLogsPageProps = {
  userRole?: Role;
};

export function AuditLogsPage({ userRole }: AuditLogsPageProps) {
  const enabled = userRole === "ADMIN";
  const logsQuery = useQuery({
    queryKey: ["audit-logs"],
    queryFn: listAuditLogs,
    enabled,
  });

  return (
    <section className="rounded-md border border-zinc-200 bg-white p-5">
      <h2 className="text-lg font-semibold text-zinc-950">감사 로그</h2>
      {!enabled && <p className="mt-3 text-sm text-amber-700">ADMIN 사용자만 조회할 수 있습니다.</p>}
      <div className="mt-4 grid grid-cols-3 gap-2 text-xs font-medium text-zinc-500">
        <span>action</span>
        <span>target</span>
        <span>createdAt</span>
      </div>
      {logsQuery.isError && <p className="mt-2 text-sm text-red-600">감사 로그 조회 실패</p>}
      <div className="mt-2 grid gap-1 text-sm text-zinc-700">
        {(logsQuery.data ?? []).slice(0, 12).map((log) => (
          <div className="grid grid-cols-3 gap-2 rounded-md bg-zinc-50 p-2" key={log.id}>
            <span>{log.action}</span>
            <span>
              {log.targetType} {log.targetId ?? ""}
            </span>
            <span className="text-xs text-zinc-500">{new Date(log.createdAt).toLocaleString()}</span>
          </div>
        ))}
      </div>
    </section>
  );
}
