import type { PropsWithChildren } from "react";

export function Table({ children }: PropsWithChildren) {
  return <div className="overflow-hidden rounded-md border border-slate-200 bg-white">{children}</div>;
}
